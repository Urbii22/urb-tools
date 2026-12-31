#!/usr/bin/env python3
"""La pantalla de JANO, con curses de la biblioteca estándar.

curses deja el terminal como estaba al salir, también con Ctrl+C o si algo
falla. Todo el texto llega limpio de controles y se corta por su ancho real.
"""
import curses
import json
import os
import sqlite3
from pathlib import Path

import blue_cli
import jano
import jano_case
from blue_store import clean, visible
from tui import Canvas, cut, fold, start, wrap

HELP = """↑ ↓ (o j k)   moverse          PgUp PgDn, Inicio Fin   más deprisa
Enter         por qué llama la atención y las líneas o paquetes originales
w             abrir la captura en Wireshark, en ese punto
m             marcar: entra en la historia del caso (otra vez, sale)
n             es actividad normal confirmada (otra vez, lo quita)
v             crear una regla de VULCANO con lo que tiene en común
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
n  actividad normal confirmada
«Podría ser» es una sugerencia: cuenta indicios y da otra explicación normal.
Que algo no salga no significa que no pasara.

Relojes, nombres y listas se cambian con órdenes: urb jano --help"""


class Screen(Canvas):
    NAME = "JANO"

    def __init__(self, window, db, path, zone, case, everything=False, words=""):
        super().__init__(window)
        self.db, self.path, self.zone, self.case = db, path, zone, case
        self.all, self.words = everything, words
        self.pick, self.top, self.rows = 0, 0, []
        self.load()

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
                line += [(0, "▸" if chosen else " ", "key"), (1, "*" if row["marked"] else "n" if row["quiet"] else " ", "key"), (2, time, "label"), (12, flag, "warn"), (room - len(labels), labels, "dim")]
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
        size = f"{jano.count(self.records, 'registro', 'registros')} → {jano.count(len(self.rows), 'hecho', 'hechos')}"
        self.put(0, 0, " JANO", "title")
        self.put(0, 5, " · " + cut(self.title, wide - 12 - len(size)))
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
        self.keys(height - 2, (("Enter", "ver"), ("w", "Wireshark"), ("m", "marcar"), ("v", "regla"), ("a", "aceptar"), ("x", "descartar")))
        self.keys(height - 1, (("e", "evidencia"), ("s", "exportar"), ("/", "filtrar"), ("t", "todo"), ("c", "cubre"), ("?", "ayuda"), ("q", "salir")))
        self.window.refresh()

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
        elif key == "n" and self.need_case():
            done = jano_case.normal(self.db, self.case, row)
            self.note = f"{ident} {'es actividad normal en' if done else 'deja de ser normal en'} {visible('C', self.case)}"
        elif key == "v":
            name = self.ask("Nombre de la regla (vacío: uno automático, Esc: no):")
            if name is None:
                return
            import vulcano
            import vulcano_tui
            vulcano_tui.open_from_jano(self.window, self.db, self.path, vulcano.from_fact(self.db, row, name))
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
    start(lambda window: Screen(window, db, path, zone, case, everything, words).loop())
