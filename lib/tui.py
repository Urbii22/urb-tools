#!/usr/bin/env python3
"""Lo común de las pantallas de URB BLUE, con curses de la biblioteca estándar.

curses deja el terminal como estaba al salir, también con Ctrl+C o si algo
falla. Todo el texto llega limpio de controles y se corta por su ancho real.
"""
import curses
import os
import re
import signal
import unicodedata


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


class Canvas:
    """Una pantalla: colores del tema, texto, preguntas y páginas largas."""
    NAME = "URB"
    SIGNS = {"JANO": ("◐◑", "IANVS"), "VULCANO": ("▟▙", "VVLCANVS")}    # sus dos caras y el yunque

    def __init__(self, window):
        self.window, self.note = window, ""
        self.utf8 = os.environ.get("URB_ASCII", "0") != "1" and "UTF" in (os.environ.get("LC_ALL") or os.environ.get("LC_CTYPE") or os.environ.get("LANG") or "").upper()
        self.marker = os.environ.get("URB_MARKER", "▸")[:1] or "▸"
        self.band = {"greek": "╔╗╚╝", "roman": "╥╥╥╥", "norse": "╱╲╱╲"}.get(os.environ.get("URB_ORNAMENT", "none"), "") if self.utf8 else ""
        sign, self.ancient = self.SIGNS.get(self.NAME, ("", "")) if self.band else ("", "")
        self.label = f"{sign} {self.NAME}" if sign else self.NAME
        self.paint()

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
            text = "".join(c if ord(c) < 128 else {"·": "-", "↳": ">", "▸": ">", "▶": ">", "❯": ">", "➤": ">", "●": "*", "◆": "*", "…": "~", "–": "-", "→": "->", "↑": "^", "↓": "v", "─": "-", "✔": "+", "✗": "x", "◄": "<", "►": ">", "≥": ">=", "≤": "<=", "«": '"', "»": '"'}.get(
                c, unicodedata.normalize("NFD", c)[0] if ord(unicodedata.normalize("NFD", c)[0]) < 128 else "?") for c in text)
        try:
            # La última celda de la pantalla no se escribe: curses fallaría
            self.window.addstr(y, x, cut(text, wide - x - (y == height - 1)), self.color[color] | extra)
        except curses.error:
            pass

    def head(self, title, right, color="dim"):
        """La cabecera: herramienta, título, el adorno del entorno si cabe y el estado."""
        wide, left = self.window.getmaxyx()[1], len(self.label) + 1
        title = " · " + cut(title, wide - left - 7 - len(right))
        self.put(0, 0, " " + self.label, "title")
        self.put(0, left, title)
        start = left + sum(map(width, title)) + 1
        name = f" {self.ancient}" if self.ancient else ""
        gap = wide - len(right) - 2 - start - len(name)
        if self.band and gap >= 4:
            self.put(0, start, self.band * (gap // 4) + name, "label")
        self.put(0, wide - len(right) - 1, right, color)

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
            self.put(0, 0, f" {self.label}", "title")
            self.put(0, len(self.label) + 1, " · " + title)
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


def start(run):
    """Abre la pantalla y la cierra bien aunque llegue una señal."""
    def leave(*_):
        raise SystemExit(143)
    for number in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(number, leave)
    os.environ.setdefault("ESCDELAY", "25")       # Esc responde al momento
    curses.wrapper(run)
