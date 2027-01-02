"""La terminal de una sesión de TÁRTARO: teclas hacia dentro y salida filtrada.

Un programa puede escribir en la pantalla órdenes para la propia terminal (copiar
al portapapeles, cambiar el título, leerlo). Colores y cursor pasan; eso, no.
"""
import fcntl
import os
import pty
import select
import signal
import struct
import subprocess
import sys
import termios
import threading
import time
import tty

from tartaro_box import environment

RESET = b"\x1b[0m\x1b[?25h\x1b[?1000l\x1b[?1002l\x1b[?1003l\x1b[?1004l\x1b[?1006l\x1b[?2004l\x1b[?1049l\x1b[?1l\x1b>"


class Filter:
    """plain: solo texto. Si no, deja los colores y el cursor de un programa de pantalla."""
    def __init__(self, plain=False):
        self.plain, self.state, self.held = plain, "", b""

    def feed(self, data):
        out = bytearray()
        for byte in data:
            if self.state == "text":                      # OSC, DCS, APC, PM y SOS: hasta BEL o ESC \
                if byte == 7 or byte in (0x18, 0x1a):
                    self.state = ""
                elif byte == 0x1b:
                    self.state = "end"
            elif self.state == "end":
                self.state = "" if byte == 0x5c else "text"
            elif self.state == "esc":
                if byte in b"]PX^_":
                    self.state, self.held = "text", b""
                elif byte == 0x5b:
                    self.state, self.held = "csi", b"\x1b["
                elif 0x20 <= byte <= 0x2f:
                    self.held += bytes([byte])
                else:
                    self.put(out, self.held + bytes([byte]))
                    self.state = ""
            elif self.state == "csi":
                if byte == 0x1b:
                    self.state, self.held = "esc", b"\x1b"
                    continue
                self.held += bytes([byte])
                if 0x40 <= byte <= 0x7e or len(self.held) > 256:
                    if byte != 0x74 and len(self.held) <= 256:   # t: mover la ventana o leer su título
                        self.put(out, self.held)
                    self.state = ""
            elif self.state == "c2":                      # C1 en UTF-8: lo mismo que ESC y una letra
                self.state = ""
                if 0x80 <= byte <= 0x9f:
                    self.state = "text" if byte in (0x90, 0x98, 0x9d, 0x9e, 0x9f) else ""
                else:
                    out += bytes([0xc2, byte])
            elif byte == 0x1b:
                self.state, self.held = "esc", b"\x1b"
            elif byte == 0xc2:
                self.state = "c2"
            elif self.plain and (byte < 0x20 and byte not in (9, 10) or byte == 0x7f):
                continue
            else:
                out.append(byte)
        return bytes(out)

    def put(self, out, sequence):
        if not self.plain:
            out += sequence


def write(fd, data):
    while data:
        data = data[os.write(fd, data):]


def interact(argv, deadline):
    """Terminal interactiva. Devuelve (código, "" o "tiempo")."""
    pid, master = pty.fork()
    if pid == 0:
        try:
            os.execve(argv[0], argv, environment())
        finally:
            os._exit(127)
    saved, clean = termios.tcgetattr(0), Filter()
    def resize(*_):
        try:
            fcntl.ioctl(master, termios.TIOCSWINSZ, fcntl.ioctl(1, termios.TIOCGWINSZ, struct.pack("4H", 0, 0, 0, 0)))
            os.kill(pid, signal.SIGWINCH)
        except OSError:
            pass
    before = signal.signal(signal.SIGWINCH, resize)
    resize()
    reason, source = "", [0, master]
    try:
        tty.setraw(0)
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                reason = "tiempo"
                break
            ready, _, _ = select.select(source, [], [], min(left, 5))
            if 0 in ready:
                keys = os.read(0, 4096)
                if keys:
                    write(master, keys)
                else:
                    source.remove(0)
                    write(master, b"\x04")
            if master in ready:
                try:
                    data = os.read(master, 65536)
                except OSError:
                    data = b""
                if not data:
                    break
                write(1, clean.feed(data))
    finally:
        signal.signal(signal.SIGWINCH, before)
        termios.tcsetattr(0, termios.TCSADRAIN, saved)
        try:
            write(1, RESET)
        except OSError:
            pass
        os.close(master)     # podman exec recibe SIGHUP
        code = reap(pid)
    return code, reason


def reap(pid):
    for _ in range(50):
        done, status = os.waitpid(pid, os.WNOHANG)
        if done:
            return os.waitstatus_to_exitcode(status)
        time.sleep(0.1)
    os.kill(pid, signal.SIGKILL)
    return os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])


def batch(argv, deadline):
    """Orden sin terminal. En pantalla sale solo texto; a un fichero, los bytes tal cual."""
    process = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=environment())
    def pump(pipe, target):
        clean = Filter(plain=True) if target.isatty() else None
        while data := os.read(pipe.fileno(), 65536):
            try:
                write(target.fileno(), clean.feed(data) if clean else data)
            except OSError:
                break
    threads = [threading.Thread(target=pump, args=pair, daemon=True) for pair in ((process.stdout, sys.stdout), (process.stderr, sys.stderr))]
    for thread in threads:
        thread.start()
    try:
        code, reason = process.wait(max(0.1, deadline - time.monotonic())), ""
    except subprocess.TimeoutExpired:
        code, reason = 124, "tiempo"
    finally:
        if process.poll() is None:
            process.terminate()
    for thread in threads:
        thread.join(3)
    return code, reason
