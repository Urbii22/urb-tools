"""Aviso de que se está trabajando: qué hace y cuánto lleva. Sin porcentajes inventados.

Solo sale si hay una terminal delante y se tarda más de medio segundo; al
terminar desaparece. Se escribe en la salida de errores, para no ensuciar datos.
"""
import os
import shutil
import sys
import threading
import time

WAIT, STEP = 0.5, 0.12


class Busy:
    def __init__(self, text):
        self.text, self.stop, self.thread = text, threading.Event(), None

    def __enter__(self):
        if sys.stderr.isatty() and sys.stdout.isatty() and os.environ.get("TERM", "dumb") != "dumb":
            self.thread = threading.Thread(target=self.tick, daemon=True)
            self.thread.start()
        return self

    def tick(self):
        start, turn = time.monotonic(), 0
        utf = "utf" in (sys.stderr.encoding or "").lower()
        glyphs, dot = ("⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏", "·") if utf else ("|/-\\", "-")
        wait = WAIT
        while not self.stop.wait(wait):
            wait, turn = STEP, turn + 1
            line = f"  {glyphs[turn % len(glyphs)]} {self.text} {dot} {int(time.monotonic() - start)} s {dot} Ctrl+C cancela"
            sys.stderr.write("\r" + line[:shutil.get_terminal_size((80, 24)).columns - 1] + "\033[K")
            sys.stderr.flush()

    def __exit__(self, *_):
        self.stop.set()
        if self.thread:
            self.thread.join()
            sys.stderr.write("\r\033[K")
            sys.stderr.flush()
