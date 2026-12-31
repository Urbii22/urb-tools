#!/usr/bin/env python3
"""La pantalla de VULCANO: la lista de reglas y la fragua de cada una.

Los aciertos y las falsas alarmas se recalculan al cambiar un número. Nada se
guarda ni crea alertas hasta que la persona lo pide.
"""
import curses
import os
import shlex
import sqlite3
from dataclasses import replace
from pathlib import Path

import blue_cli
import vulcano as v
import vulcano_sigma
from blue_store import clean
from tui import Canvas, cut, start, wrap
from vulcano_rules import GROUPS, Rule, check, matches, save

HELP = """En la lista:
Enter         abrir la regla            n   crear una desde cero
/             filtrar por palabras      q   salir

En una regla:
↑ ↓           elegir número o muestra
◄ ►           cambiar el número elegido y ver el efecto
Enter         en un número, escribirlo; en una muestra, qué la hizo saltar
b             cambiar lo que busca: campo=valor, separados por espacios
o             cambiar por qué campo agrupa
i             título y técnica MITRE
g             guardar (si algo cambia, sube la versión)
p             guardar la prueba de esta versión
a             activarla o desactivarla en este workspace
f             elegir una fuente entera como tráfico normal
s             exportar en Sigma
q o Esc       volver

Las muestras salen de JANO: m marca un hecho del incidente (malo) y n confirma
que es actividad normal. Probar no crea alertas.

Estados:
borrador      no ha detectado aún un caso malo, o no se ha visto con tráfico normal
probada       ha detectado al menos un caso malo y ha pasado por tráfico normal
activa        crea alertas con: urb blue detect run

Que funcione con tus datos no garantiza que funcione en otra red."""


class Forge(Canvas):
    NAME = "VULCANO"

    def __init__(self, window, db, path):
        super().__init__(window)
        self.db, self.path, self.words, self.pick, self.top = db, path, "", 0, 0
        self.load()

    # --- La lista ---
    def load(self, keep=""):
        rules, self.problems = v.read_all()
        running = v.active(self.db)
        terms = self.words.lower().split()
        self.rules = [(r, v.state(self.db, r, running), next((a.version for a in running if a.name == r.name and a.version != r.version), 0))
                      for r in rules.values() if all(t in f"{r.name} {r.title}".lower() for t in terms)]
        if keep:
            self.pick = next((i for i, row in enumerate(self.rules) if row[0].name == keep), self.pick)
        self.pick = max(0, min(self.pick, len(self.rules) - 1))

    def small(self):
        height, wide = self.window.getmaxyx()
        self.window.erase()
        if height >= 20 and wide >= 60:
            return False
        self.put(0, 0, "Agranda la terminal (mínimo 60×20)")
        self.window.refresh()
        return True

    def message(self, default=""):
        """El aviso, en una o dos líneas encima de las teclas."""
        height, wide = self.window.getmaxyx()
        text = (self.note or default).replace(str(Path.home()) + os.sep, "~/")
        lines = wrap(text, wide - 2)[:2] if text else []
        for y, line in enumerate(lines, height - 2 - len(lines)):
            self.put(y, 1, line.ljust(wide - 2), "key" if self.note else "dim")

    def draw(self):
        if self.small():
            return
        height, wide = self.window.getmaxyx()
        self.put(0, 0, " VULCANO", "title")
        self.put(0, 8, f" · {self.path.name}")
        count = f"{len(self.rules)} reglas"
        self.put(0, wide - len(count) - 1, count, "dim")
        room = (height - 7) // 2
        self.top = max(min(self.top, self.pick), self.pick - room + 1)
        if not self.rules:
            self.put(3, 2, "Ninguna regla con esas palabras. / para cambiar el filtro.")
        for y, index in enumerate(range(self.top, min(len(self.rules), self.top + room))):
            rule, state, old = self.rules[index]
            chosen = index == self.pick
            self.put(2 + y * 2, 1, "▸" if chosen else " ", "key")
            self.put(2 + y * 2, 3, f"{rule.name} v{rule.version}", "plain", curses.A_BOLD if chosen else 0)
            status = state + (f" (sigue la v{old})" if old else "")
            self.put(2 + y * 2, wide - len(status) - 2, status, "key" if state == "activa" else "warn" if state == "borrador" else "label")
            about = f"{'una vez basta' if rule.kind == 'una' else v.when(rule)} · {rule.title or 'sin título'}"
            self.put(3 + y * 2, 3, about if len(about) <= wide - 6 else cut(about, wide - 7) + "…", "dim")
        self.message(self.problems[0] if self.problems else "Probar una regla no crea alertas")
        self.keys(height - 1, (("Enter", "abrir"), ("n", "nueva"), ("/", "filtrar"), ("?", "ayuda"), ("q", "salir")))
        self.window.refresh()

    def loop(self):
        while True:
            self.draw()
            key = self.window.get_wch()
            if key == curses.KEY_RESIZE:
                continue
            self.note = ""
            last = len(self.rules) - 1
            step = {curses.KEY_DOWN: 1, "j": 1, curses.KEY_UP: -1, "k": -1, curses.KEY_NPAGE: 6, curses.KEY_PPAGE: -6, curses.KEY_HOME: -last - 1, curses.KEY_END: last + 1}.get(key)
            try:
                if key in ("q", "Q", "\x1b"):
                    return
                if step:
                    self.pick = max(0, min(last, self.pick + step))
                elif key == "?":
                    self.page("Ayuda", HELP.splitlines())
                elif key == "/":
                    words = self.ask("Filtrar:")
                    if words is not None:
                        self.words = words
                        self.load()
                elif key == "n":
                    self.create()
                elif key in ("\n", "\r", curses.KEY_ENTER, curses.KEY_RIGHT) and self.rules:
                    self.open(self.rules[self.pick][0])
            except (ValueError, OSError, sqlite3.Error) as error:
                self.note = clean(error)

    def create(self):
        name = self.ask("Nombre (minúsculas y guiones, Esc: no):")
        if not name:
            return
        if name in v.read_all()[0]:
            raise ValueError(f"ya hay una regla {name}")
        looks = self.ask("Busca (fuente=web codigo=404):")
        if not looks:
            return
        self.open(save(check(Rule(name, match={k: x for k, x in v.words(shlex.split(looks)).items() if x is not None}))))

    def open(self, rule):
        Bench(self, rule).loop()
        self.load(rule.name)


class Bench:
    """Una regla sobre el yunque: números, muestras y efecto."""

    def __init__(self, forge, rule):
        self.forge, self.db, self.saved, self.rule = forge, forge.db, rule, rule
        self.pick, self.top, self.found = 0, 0, None
        self.marks = v.samples(self.db)
        self.measure()

    def measure(self, again=True):
        """Con otro número basta contar otra vez; lo que busca se relee solo si cambia."""
        if again or self.found is None:
            self.found, self.unusable = matches(self.db, self.rule)
        self.result = v.evaluate(self.rule, self.found, self.marks, self.unusable)
        self.table = v.others(self.rule, self.found, self.marks) if self.marks else []
        self.numbers = ["segundos"] if self.rule.kind == "una" else ["veces", "segundos"]
        self.pick = min(self.pick, len(self.numbers) + len(self.result.samples) - 1)

    @property
    def dirty(self):
        return not self.rule.same(self.saved)

    def draw(self):
        f = self.forge
        if f.small():
            return
        height, wide = f.window.getmaxyx()
        state = "sin guardar" if self.dirty else v.state(self.db, self.rule)
        f.put(0, 0, " VULCANO", "title")
        f.put(0, 8, " · " + cut(f"{self.rule.name} v{self.rule.version}", wide - 14 - len(state)))
        f.put(0, wide - len(state) - 1, state, "key" if state == "activa" else "warn")
        f.put(1, 1, cut(" · ".join(filter(None, (self.rule.title, self.rule.mitre))), wide - 2), "dim")
        looks, group, _ = v.describe(self.rule)
        y = 3
        for number, line in enumerate(wrap(looks, wide - 14)[:3]):
            f.put(y, 1, "Busca" if not number else "", "label")
            f.put(y, 11, line)
            y += 1
        f.put(y, 1, "Agrupa", "label")
        f.put(y, 11, group)
        y += 1
        for index, name in enumerate(self.numbers):
            chosen = index == self.pick
            f.put(y, 1, "Salta" if name == "veces" else "En" if self.rule.kind == "muchas" else "Junta", "label")
            text = f"≥ {self.rule.count} veces" if name == "veces" else f"{self.rule.seconds} s"
            f.put(y, 9, "▸" if chosen else " ", "key")
            f.put(y, 11, text, "plain", curses.A_BOLD if chosen else 0)
            if chosen:
                f.put(y, 13 + len(text) + 2, "◄ ► cambiar", "dim")
            y += 1
        y += 1
        # A la derecha, qué pasaría con otro número
        side = 46 if self.table and wide >= 76 else wide
        f.put(y, 1, "PRUEBAS", "label")
        if side < wide:
            f.put(y, side, "¿Y CON OTRO NÚMERO?", "label")
            for line, (number, other) in enumerate(self.table, y + 1):
                false = f"{other.false} {'falsa' if other.false == 1 else 'falsas'}" if other.normal else "no evaluado"
                now = number == self.rule.count
                f.put(line, side, f"{'▸' if now else ' '} ≥ {number:<5}{other.hits}/{other.bad} malos  {false}", "plain" if now else "dim", curses.A_BOLD if now else 0)
        y += 1
        rows, room = self.result.samples, height - y - 5
        chosen = self.pick - len(self.numbers)
        self.top = max(0, min(self.top, chosen), chosen - room + 1) if chosen >= 0 else 0
        if not rows:
            for line, text in enumerate(wrap("Aún no hay muestras. En JANO, m marca lo que es del incidente y n lo que es normal.", min(side, wide) - 4)):
                f.put(y + line, 1, text, "dim")
        for line, index in enumerate(range(self.top, min(len(rows), self.top + room))):
            sample = rows[index]
            good = bool(sample.alerts) == (sample.kind == "malo")
            f.put(y + line, 1, "▸" if index == chosen else " ", "key")
            f.put(y + line, 3, cut(f"{sample.kind:<7}{sample.name:<8} {v.sample_line(sample)}", side - 5), "plain" if good else "warn", curses.A_BOLD if index == chosen else 0)
        f.put(height - 5, 1, cut(v.summary(self.result), wide - 2))
        extra = [v.loose_text(self.result)] if self.result.loose else []
        extra += [f"{self.unusable} eventos sin hora fiable o sin {self.rule.group}"] if self.unusable else []
        f.message(" · ".join(extra) or ("" if self.result.hits and self.result.normal else v.missing(self.result).replace(" o con urb vulcano normal SRC-001", " o con f")))
        f.keys(height - 2, (("Enter", "ver o escribir"), ("b", "busca"), ("o", "agrupa"), ("i", "título"), ("f", "fuente normal")))
        f.keys(height - 1, (("g", "guardar"), ("p", "probar"), ("a", "activar"), ("s", "Sigma"), ("?", "ayuda"), ("q", "volver")))
        f.window.refresh()

    # --- Acciones ---
    def change(self, **what):
        self.rule = check(replace(self.rule, **what))
        self.measure("match" in what or "group" in what)

    def number(self, way):
        if self.pick < len(self.numbers):
            veces = self.numbers[self.pick] == "veces"
            options, current = (v.COUNTS, self.rule.count) if veces else (v.SECONDS, self.rule.seconds)
            self.change(**{"count" if veces else "seconds": v.step(options, current, way)})

    def enter(self):
        f = self.forge
        if self.pick >= len(self.numbers):
            sample = self.result.samples[self.pick - len(self.numbers)]
            f.page(f"{self.rule.name} · {sample.kind} {sample.name}", [sample.title, ""] + v.alert_lines(self.db, sample))
            return
        name = self.numbers[self.pick]
        value = f.ask(f"{name}:")
        if value:
            if not value.isdigit():
                raise ValueError("escribe un número")
            self.change(**{"count" if name == "veces" else "seconds": int(value)})

    def store(self):
        """Guarda lo cambiado; sin cambios no toca nada."""
        if self.dirty:
            self.saved = self.rule = save(self.rule)
        return self.rule

    def act(self, key):
        f = self.forge
        if key == "b":
            looks = f.ask(f"Busca ({v.as_words(self.rule.match)}):")
            if looks:
                match = {**self.rule.match, **v.words(shlex.split(looks))}
                self.change(match={k: x for k, x in match.items() if x is not None})
                f.note = "Cambiado. Para quitar un campo déjalo vacío: codigo="
        elif key == "o":
            self.change(group=GROUPS[(GROUPS.index(self.rule.group) + 1) % len(GROUPS)])
        elif key == "i":
            title = f.ask("Título (vacío: igual):")
            mitre = f.ask("Técnica MITRE, como T1110 (vacío: igual):") if title is not None else None
            if mitre is not None:
                self.change(title=clean(title) or self.rule.title, mitre=mitre.upper() or self.rule.mitre)
        elif key == "g":
            f.note = f"Guardada como v{self.store().version}" if self.dirty else "No hay nada que guardar"
        elif key == "p":
            self.store()
            v.record(self.db, self.rule, self.result)
            state = v.state(self.db, self.rule)
            f.note = f"Prueba anotada: {state}. " + (v.missing(self.result) if state == "borrador" else "No se ha creado ninguna alerta")
        elif key == "a":
            if self.dirty:
                raise ValueError("tiene cambios sin guardar: pulsa p para guardarla y probarla")
            if v.state(self.db, self.rule) == "activa":
                v.deactivate(self.db, self.rule.name)
                f.note = "Ya no está activa. Sus alertas siguen ahí"
            else:
                v.activate(self.db, self.rule)
                f.note = "Activa en este workspace. Crea alertas con: urb blue detect run"
        elif key == "f":
            rows = self.db.execute("SELECT id,filename,normal FROM sources ORDER BY id").fetchall()
            if not rows:
                raise ValueError("todavía no has importado nada en este workspace")
            shown = ", ".join(f"{r['id']} {r['filename']}{' (normal)' if r['normal'] else ''}" for r in rows[:4])
            answer = f.ask(f"Número de la fuente que es todo tráfico normal ({cut(shown, 60)}):")
            if answer:
                f.note = v.toggle_normal(self.db, blue_cli.ref(self.db, "sources", answer if "-" in answer else f"SRC-{answer}", "SRC"))
                self.marks = v.samples(self.db)
                self.measure()
        elif key == "s":
            body, notes = vulcano_sigma.export(self.rule)
            name = f"{self.rule.name}-v{self.rule.version}{'-borrador' if self.dirty else ''}.yml"
            vulcano_sigma.write(name, body)
            f.note = f"Guardada en {Path(name).absolute()}" + (f". {notes[-1][0].upper()}{notes[-1][1:]}" if notes else "")

    def loop(self):
        f = self.forge
        while True:
            self.draw()
            key = f.window.get_wch()
            if key == curses.KEY_RESIZE:
                continue
            f.note = ""
            last = len(self.numbers) + len(self.result.samples) - 1
            try:
                if key in ("q", "Q", "\x1b"):
                    if not self.dirty or (f.ask("Hay cambios sin guardar. ¿Salir sin guardarlos? s/n:") or "").lower() in ("s", "si", "sí"):
                        return
                elif key in (curses.KEY_DOWN, "j"):
                    self.pick = min(last, self.pick + 1)
                elif key in (curses.KEY_UP, "k"):
                    self.pick = max(0, self.pick - 1)
                elif key in (curses.KEY_LEFT, curses.KEY_RIGHT):
                    self.number(1 if key == curses.KEY_RIGHT else -1)
                elif key in ("\n", "\r", curses.KEY_ENTER):
                    self.enter()
                elif key == "?":
                    f.page("Ayuda", HELP.splitlines())
                elif isinstance(key, str):
                    self.act(key.lower())
            except (ValueError, OSError, sqlite3.Error) as error:
                f.note = clean(error)


def run(db, path, rule=None):
    def begin(window):
        forge = Forge(window, db, path)
        if rule:
            forge.open(rule)
        forge.loop()
    start(begin)


def open_from_jano(window, db, path, rule):
    """La regla recién creada, sobre la pantalla que ya está abierta."""
    Bench(Forge(window, db, path), rule).loop()
