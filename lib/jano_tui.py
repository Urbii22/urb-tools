#!/usr/bin/env python3
"""La pantalla de JANO, con curses de la biblioteca estándar.

curses deja el terminal como estaba al salir, también con Ctrl+C o si algo
falla. Todo el texto llega limpio de controles y se corta por su ancho real.
"""
import curses
import json
import os
import re
import signal
import sqlite3
import unicodedata
from pathlib import Path

import blue_cli
import jano
import jano_case
from blue_store import clean, visible

HELP = """↑ ↓ (o j k)   moverse          PgUp PgDn, Inicio Fin   más deprisa
Enter         por qué llama la atención y las líneas o paquetes originales
w             abrir la captura en Wireshark, en ese punto
m             marcar: entra en la historia del caso (otra vez, sale)
a             aceptar la sugerencia como hipótesis (otra vez, la deja sin decidir)
x             descartar la sugerencia, con su motivo
e             guardar el hecho y sus originales como evidencia del caso
s             exportar la historia del caso en Markdown
/             filtrar por palabras (vacío: todos)
t             mostrar también el ruido: accesos de servicio, conexiones normales…
r             corregir el reloj de un servidor, si JANO propone un ajuste
c             qué cubren los datos: tramos, huecos y lo que no se ha podido leer
q o Esc       salir

!  llama la atención, siempre con su motivo        *  marcado en este caso
«Podría ser» es una sugerencia: cuenta indicios y da otra explicación normal.
Que algo no salga no significa que no pasara.

Relojes, nombres y listas se cambian con órdenes: urb jano --help"""


# --- Texto ---------------------------------------------------------------------------
def width(char):
    if unicodedata.combining(char) or unicodedata.category(char) in ("Cf", "Mn", "Me"):
        return 0
    return 2 if unicodedata.east_asian_width(char) in "WF" else 1


def cut(text, room):
    used, out = 0, []
    for char in text:
        used += width(char)
        if used > room:
            return "".join(out)
        out.append(char)
    return "".join(out)


def wrap(text, room):
    """Parte por palabras; una palabra más larga que la línea se corta."""
    lines, line = [], ""
    for word in text.split(" "):
        joined = f"{line} {word}" if line else word
        if sum(map(width, joined)) <= room:
            line = joined
            continue
        if line:
            lines.append(line)
        while sum(map(width, word)) > room:
            head = cut(word, room) or word[0]
            lines.append(head)
            word = word[len(head):]
        line = word
    return lines + [line]


def fold(line, room):
    """Como wrap, pero conserva la sangría y alinea las columnas de la ayuda."""
    head = re.match(r" *(?:\S.*?\S? {3,})?", line)[0]
    if len(head) > room // 2:
        head = ""
    hang = len(head) + (2 if not head.strip() else 0)
    first, *rest = wrap(line[len(head):], max(10, room - hang))
    return [head + first] + [" " * hang + part for part in rest]


class Screen:
    def __init__(self, window, db, path, zone, case, everything=False, words=""):
        self.window, self.db, self.path, self.zone, self.case = window, db, path, zone, case
        self.all, self.words, self.note = everything, words, ""
        self.pick, self.top, self.rows = 0, 0, []
        self.utf8 = os.environ.get("URB_ASCII", "0") != "1" and "UTF" in (os.environ.get("LC_ALL") or os.environ.get("LC_CTYPE") or os.environ.get("LANG") or "").upper()
        self.paint()
        self.load()

    # --- Colores del tema activo ---
    def paint(self):
        self.color = {}
        curses.curs_set(0)
        self.window.keypad(True)
        enabled = os.environ.get("URB_JANO_COLOR", "1") == "1" and curses.has_colors()
        if enabled:
            curses.start_color()
            curses.use_default_colors()
        wanted = {"title": ("URB_C_PRIMARY", 39, curses.COLOR_CYAN), "key": ("URB_C_ELECTRIC", 45, curses.COLOR_CYAN), "label": ("URB_C_LABEL", 75, curses.COLOR_BLUE),
                  "warn": ("URB_C_WARN", 220, curses.COLOR_YELLOW), "dim": ("URB_C_DIM", 244, curses.COLOR_WHITE)}
        for number, (name, (variable, default, basic)) in enumerate(wanted.items(), 1):
            if not enabled:
                self.color[name] = curses.A_BOLD if name in ("title", "warn") else 0
                continue
            value = os.environ.get(variable, "")
            index = int(value) if value.isdigit() and int(value) < 256 else default
            curses.init_pair(number, index if curses.COLORS >= 256 else basic, -1)
            self.color[name] = curses.color_pair(number) | (curses.A_BOLD if name in ("title", "warn") else 0)
        self.color["plain"] = 0

    def put(self, y, x, text, color="plain", extra=0):
        height, wide = self.window.getmaxyx()
        if not 0 <= y < height or x >= wide:
            return
        if not self.utf8:
            text = "".join(c if ord(c) < 128 else {"·": "-", "↳": ">", "▸": ">", "▶": ">", "❯": ">", "➤": ">", "●": "*", "◆": "*", "…": "~", "–": "-", "→": "->", "↑": "^", "↓": "v", "─": "-", "«": '"', "»": '"'}.get(
                c, unicodedata.normalize("NFD", c)[0] if ord(unicodedata.normalize("NFD", c)[0]) < 128 else "?") for c in text)
        try:
            # La última celda de la pantalla no se escribe: curses fallaría
            self.window.addstr(y, x, cut(text, wide - x - (y == height - 1)), self.color[color] | extra)
        except curses.error:
            pass

    # --- Datos ---
    def load(self, keep=None):
        keep = keep or (self.rows[self.pick]["id"] if self.rows else None)
        self.rows = jano.listed(self.db, self.all, self.words, self.case)
        self.pick = next((i for i, r in enumerate(self.rows) if r["id"] == keep), min(self.pick, max(0, len(self.rows) - 1)))
        self.records = self.db.execute("SELECT count(*) FROM events").fetchone()[0]
        self.hidden = self.db.execute("SELECT count(*) FROM facts").fetchone()[0] - len(self.rows)
        self.cover = jano.coverage(self.db, self.zone)
        self.offer = next(iter(sorted(jano.proposals(self.db).items())), None)
        self.alert = ""
        if self.offer:
            shift = self.offer[1][0]
            self.alert = f"{visible('SRC', self.offer[0])} va {abs(shift)} s {'atrasado' if shift > 0 else 'adelantado'} respecto a la captura · r lo corrige"
        # Cuánto pasa en cada momento, para la línea de actividad
        self.times = [jano.epoch(r[0], r[1]) for r in self.db.execute(
            "SELECT e.timestamp_utc,s.clock_offset FROM events e JOIN sources s ON s.id=e.source_id WHERE e.timestamp_utc IS NOT NULL")]
        title = self.db.execute("SELECT title FROM cases WHERE id=?", (self.case,)).fetchone() if self.case else None
        self.title = f"{visible('C', self.case)} · {title[0]}" if title else self.path.name

    # --- Dibujo ---
    def block(self, row, chosen, room):
        """Líneas que ocupa un hecho: [(x, texto, color)]."""
        start = jano.epoch(row["start_utc"])
        time = jano.moment(start, self.zone, False)
        labels, flag = row["labels"], "!" if row["why"] != "[]" else " "
        space = room - 15 - max(5, len(labels) + 1)
        lines = []
        for number, text in enumerate(wrap(row["text"] + (" (ya no sale)" if row["stale"] else ""), space)):
            line = [(15, text, "plain")]
            if number == 0:
                line += [(0, os.environ.get("URB_MARKER", "▸")[:1] if chosen else " ", "key"), (1, "*" if row["marked"] else " ", "key"), (2, time, "label"), (12, flag, "warn"), (room - len(labels), labels, "dim")]
            lines.append(line)
        if row["suggestion"] and row["decision"] != "discarded":
            clues = jano.count(len(json.loads(row["clues"])), "indicio", "indicios") if row["decision"] != "accepted" else "aceptada"
            lines.append([(15, f"↳ podría ser: {row['suggestion']}", "warn"), (room - len(clues), clues, "dim")])
            if chosen:
                lines += [[(15 if not n else 17, t, "dim")] for n, t in enumerate(wrap(f"↳ o también: {row['other']}", room - 18))]
        elif row["decision"] == "discarded" and chosen:
            lines += [[(15, t, "dim")] for t in wrap(f"↳ descartada: {row['reason']}", room - 18)]
        return lines

    def activity(self, y, wide):
        """Registros por tramo de tiempo; se resalta dónde está lo elegido."""
        if not self.times or wide < 40:
            return
        first, last = min(self.times), max(self.times)
        same = jano.moment(first, self.zone)[:5] == jano.moment(last, self.zone)[:5]
        left, right = (jano.moment(t, self.zone, not same)[:11 if not same else 5] for t in (first, last))
        room = wide - len(left) - len(right) - 4
        counts = [0] * room
        place = lambda t: min(room - 1, max(0, int((t - first) / ((last - first) or 1) * room)))
        for t in self.times:
            counts[place(t)] += 1
        marks, most = "▁▂▃▄▅▆▇" if self.utf8 else ".:-=+*#", max(counts)
        self.put(y, 1, left, "dim")
        # Escala por raíz: una ráfaga enorme no aplana el resto
        bar = "".join(" " if not n else marks[min(6, int((n / most) ** 0.5 * 6.99))] for n in counts)
        self.put(y, 2 + len(left), bar, "label")
        if self.rows:
            row = self.rows[self.pick]
            a, b = place(jano.epoch(row["start_utc"])), place(jano.epoch(row["end_utc"]))
            self.put(y, 2 + len(left) + a, "".join(c if c != " " else ("─" if self.utf8 else "_") for c in bar[a:b + 1]), "warn", curses.A_REVERSE if a == b else 0)
        self.put(y, 3 + len(left) + room, right, "dim")

    def draw(self):
        self.window.erase()
        height, wide = self.window.getmaxyx()
        if height < 14 or wide < 50:
            self.put(0, 0, "Agranda la terminal (mínimo 50×14)")
            self.window.refresh()
            return
        band = {"greek": "╔╗╚╝", "roman": "╥╥╥╥", "norse": "╱╲╱╲"}.get(os.environ.get("URB_ORNAMENT", "roman"), "") if self.utf8 else ""
        size = f"{jano.count(self.records, 'registro', 'registros')} → {jano.count(len(self.rows), 'hecho', 'hechos')}"
        self.put(0, 0, " JANO", "title")
        title = " · " + cut(self.title, wide - 12 - len(size))
        self.put(0, 5, title)
        # El adorno del entorno llena el hueco de la cabecera; IANVS, si cabe
        gap = wide - len(size) - len(title) - 9
        if band and gap >= 16:
            self.put(0, len(title) + 6, (band * (gap // 4))[:gap - 7] + (" IANVS" if band[0] == "╥" else ""), "label")
        self.put(0, wide - len(size) - 1, size, "dim")
        self.activity(1, wide)
        room, space = height - 7, wide - 2
        blocks = [self.block(r, i == self.pick, space) for i, r in enumerate(self.rows)]
        self.top = min(self.top, self.pick)
        while self.top < self.pick and sum(map(len, blocks[self.top:self.pick + 1])) > room:
            self.top += 1
        y = 3
        if not self.rows:
            text = "Ningún hecho con esas palabras. / para cambiar el filtro." if self.words else \
                "Todavía no hay nada que mirar. Importa algo con: urb blue ingest pcap|web|linux|windows <fichero>" if not self.records else \
                "No hay hechos que enseñar. t muestra también el ruido."
            for line in wrap(text, space - 2):
                self.put(y, 2, line)
                y += 1
        for index in range(self.top, len(blocks)):
            for number, line in enumerate(blocks[index]):
                if y >= 3 + room:
                    break
                for x, text, color in line:
                    self.put(y, 1 + x, text, color, curses.A_BOLD if index == self.pick and x == 15 and number == 0 else 0)
                y += 1
        below = len(blocks) - self.top - sum(1 for i in range(self.top, len(blocks)) if sum(map(len, blocks[self.top:i + 1])) <= room)
        state = [f"{self.pick + 1}/{len(self.rows)}"] if self.rows else []
        state += [f"{below} más abajo"] if below > 0 else []
        state += [f"filtro: {self.words}"] if self.words else []
        state += ["con ruido"] if self.all else [f"{self.hidden} escondidos (t)"] if self.hidden and not self.words else []
        self.put(height - 4, 1, " · ".join(state), "dim")
        note = (self.note or self.alert).replace(str(Path.home()) + os.sep, "~/")
        if note:
            # Si no cabe, usa también la línea de arriba
            lines = wrap(note, wide - 2)[:2]
            for y, line in enumerate(lines, height - 2 - len(lines)):
                self.put(y, 1, line.ljust(wide - 2), "key" if self.note else "warn")
        else:
            more = f" · y {len(self.cover) - 1} más (c)" if len(self.cover) > 1 else ""
            first = "Cubre: " + (self.cover[0] if self.cover else "nada")
            room = wide - 2 - len(more)
            self.put(height - 3, 1, (first if len(first) <= room else cut(first, room - 1) + "…") + more, "dim")
        self.keys(height - 2, (("Enter", "ver"), ("w", "Wireshark"), ("m", "marcar"), ("a", "aceptar"), ("x", "descartar")))
        self.keys(height - 1, (("e", "evidencia"), ("s", "exportar"), ("/", "filtrar"), ("t", "todo"), ("c", "cubre"), ("?", "ayuda"), ("q", "salir")))
        self.window.refresh()

    def keys(self, y, pairs):
        x = 1
        for key, text in pairs:
            self.put(y, x, key, "key", curses.A_BOLD)
            self.put(y, x + len(key) + 1, text, "dim")
            x += len(key) + len(text) + 3

    # --- Preguntas y textos largos ---
    def ask(self, label):
        """Una línea abajo. None si se cancela con Esc."""
        text = ""
        curses.curs_set(1)
        try:
            while True:
                height, wide = self.window.getmaxyx()
                room = max(5, wide - len(label) - 4)
                self.put(height - 3, 0, " " * (wide - 1))
                self.put(height - 3, 1, label + " ", "key")
                self.put(height - 3, 2 + len(label), text[-room:])
                self.window.move(height - 3, min(wide - 1, 2 + len(label) + sum(map(width, text[-room:]))))
                key = self.window.get_wch()
                if key in ("\n", "\r", curses.KEY_ENTER):
                    return text.strip()
                if key == "\x1b":
                    return None
                if key in (curses.KEY_BACKSPACE, "\x7f", "\b"):
                    text = text[:-1]
                elif key == "\x15":
                    text = ""
                elif isinstance(key, str) and key.isprintable() and len(text) < 300:
                    text += key
        finally:
            curses.curs_set(0)

    def page(self, title, lines):
        """Texto largo con desplazamiento; q, Esc o Enter vuelven."""
        top = 0
        while True:
            self.window.erase()
            height, wide = self.window.getmaxyx()
            shown = [part for line in lines for part in fold(line, wide - 3)]
            room = height - 4
            top = max(0, min(top, len(shown) - room))
            self.put(0, 0, " JANO", "title")
            self.put(0, 5, " · " + title)
            for number, line in enumerate(shown[top:top + room]):
                self.put(2 + number, 1, line, "label" if line.endswith(":") else "plain")
            more = f"{top + 1}–{min(len(shown), top + room)} de {len(shown)} · ↑ ↓ mover · " if len(shown) > room else ""
            self.put(height - 1, 1, more + "q volver", "dim")
            self.window.refresh()
            key = self.window.get_wch()
            if key in ("q", "Q", "\x1b", "\n", "\r", curses.KEY_LEFT, curses.KEY_ENTER):
                return
            top += {curses.KEY_DOWN: 1, "j": 1, curses.KEY_UP: -1, "k": -1, curses.KEY_NPAGE: room, " ": room, curses.KEY_PPAGE: -room,
                    curses.KEY_HOME: -len(shown), curses.KEY_END: len(shown)}.get(key, 0)

    def wait(self, text):
        self.note = text
        self.draw()
        self.note = ""

    # --- Acciones ---
    def need_case(self):
        """El caso con el que se trabaja; si no hay, se crea aquí mismo."""
        if self.case:
            return True
        title = self.ask("No hay ningún caso abierto. Título para crear uno (Esc: no):")
        if not title:
            self.note = "Sin caso no se guarda nada"
            return False
        with self.db:
            self.case = self.db.execute("INSERT INTO cases(title,created) VALUES(?,?)", (clean(title)[:200], jano.now())).lastrowid
            blue_cli.history(self.db, "case", self.case, "created")
        blue_cli.update_hud(self.db, self.path)
        return True

    def act(self, key):
        row = self.rows[self.pick]
        ident = visible("H", row["id"])
        if key in ("\n", "\r", curses.KEY_ENTER, curses.KEY_RIGHT):
            self.wait("Buscando los originales…")
            lines = jano.detail(self.db, row, self.zone, events=False)
            try:
                lines += ["", "Originales:"] + jano_case.originals(self.db, self.path, row)
            except (ValueError, OSError) as error:
                lines.append(clean(error))
            self.page(ident, lines)
        elif key == "w":
            self.note = jano_case.wireshark(self.db, self.path, row)
        elif key == "m" and self.need_case():
            done = jano_case.mark(self.db, self.case, row)
            self.note = f"{ident} {'marcado en' if done else 'deja de estar marcado en'} {visible('C', self.case)}"
        elif key == "a":
            if not row["suggestion"] or self.need_case():
                undo = row["decision"] == "accepted"
                jano_case.decide(self.db, self.case, row, "" if undo else "accepted")
                self.note = f"{ident}: vuelve a estar sin decidir" if undo else f"{ident}: aceptada. En el informe saldrá como hipótesis si marcas el hecho (m)"
        elif key == "x":
            if not row["suggestion"]:
                jano_case.decide(self.db, self.case, row, "discarded")      # explica que no hay sugerencia
            if self.need_case():
                reason = self.ask("Por qué la descartas (Esc: cancelar):")
                if reason:
                    jano_case.decide(self.db, self.case, row, "discarded", reason)
                    self.note = f"{ident}: sugerencia descartada. El hecho sigue aquí"
                else:
                    self.note = "No se ha descartado: hace falta un motivo"
        elif key == "e" and self.need_case():
            self.wait("Guardando el hecho y sus originales…")
            saved = jano_case.evidence(self.db, self.path, self.case, row, jano.detail(self.db, row, self.zone))
            self.note = f"Guardado en {visible('C', self.case)}: {', '.join(saved)}"
        else:
            return
        self.load(row["id"])

    def fix_clock(self):
        if not self.offer:
            self.note = "Los relojes cuadran, o no hay bastante para compararlos"
            return
        ident, (shift, same, total) = self.offer
        if (self.ask(f"Coinciden {same} de {total} peticiones. ¿Mover {visible('SRC', ident)} {shift:+} s? s/n:") or "").lower() in ("s", "si", "sí"):
            current = self.db.execute("SELECT clock_offset FROM sources WHERE id=?", (ident,)).fetchone()[0]
            self.wait("Recalculando los hechos…")
            self.note = jano.set_clock(self.db, ident, current + shift)
            self.load()
        else:
            self.note = "El reloj no se ha tocado"

    def export(self):
        if self.need_case():
            text = jano_case.story(self.db, self.case, self.zone, jano.zone_name(self.zone), self.cover)
            self.note = f"Historia guardada en {jano_case.export(self.db, self.path, self.case, text)}"

    def loop(self):
        while True:
            self.draw()
            key = self.window.get_wch()
            if key == curses.KEY_RESIZE:
                continue
            self.note = ""
            last = len(self.rows) - 1
            step = {curses.KEY_DOWN: 1, "j": 1, curses.KEY_UP: -1, "k": -1, curses.KEY_NPAGE: 8, curses.KEY_PPAGE: -8, curses.KEY_HOME: -last - 1, curses.KEY_END: last + 1}.get(key)
            try:
                if key in ("q", "Q", "\x1b"):
                    return
                if step:
                    self.pick = max(0, min(last, self.pick + step))
                elif key == "?":
                    self.page("Ayuda", HELP.splitlines())
                elif key == "c":
                    self.page("Qué cubren los datos", self.cover + ["", "Que algo no salga no significa que no pasara."])
                elif key == "t":
                    self.all = not self.all
                    self.load()
                elif key == "/":
                    words = self.ask("Filtrar:")
                    if words is not None:
                        self.words = words
                        self.load()
                elif key == "s":
                    self.export()
                elif key == "r":
                    self.fix_clock()
                elif self.rows:
                    self.act(key.lower() if isinstance(key, str) else key)
            except (ValueError, OSError, sqlite3.Error) as error:
                self.note = clean(error)


def run(db, path, zone, case, everything, words):
    def leave(*_):
        raise SystemExit(143)
    for number in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(number, leave)
    os.environ.setdefault("ESCDELAY", "25")       # Esc responde al momento
    curses.wrapper(lambda window: Screen(window, db, path, zone, case, everything, words).loop())
