"""Nivel Acción: qué comandos lanza URB, cuáles solo deja escritos y cómo los lanza.

Es una ayuda para no meter la pata, no un aislamiento: lo que aceptas se ejecuta
con tu usuario. No hay shell de por medio: un comando es un programa y sus argumentos.
"""
import fcntl
import ipaddress
import os
import pty
import re
import select
import shlex
import shutil
import signal
import struct
import sys
import termios
import tty
from pathlib import Path

import odin

CAPTURE = 256 * 1024
ADMIN = {"sudo", "su", "doas", "pkexec", "run0"}
DELETE = {"rm", "rmdir", "unlink", "shred", "dd", "truncate", "wipefs", "fdisk", "parted", "mkswap"}
RUNNERS = {"sh", "bash", "zsh", "dash", "ksh", "fish", "csh", "tcsh", "perl", "ruby", "node", "lua", "php", "awk", "gawk", "mawk", "expect", "gdb",
           "env", "xargs", "nohup", "setsid", "timeout", "watch", "time", "nice", "stdbuf", "script", "parallel", "busybox", "eval", "exec", "ssh",
           "docker", "podman", "make", "at", "batch", "crontab", "tmux", "screen", "osascript", "chroot", "unshare", "strace", "ltrace"}
CHANGES = {"tee", "mv", "cp", "ln", "install", "chmod", "chown", "chgrp", "kill", "pkill", "killall", "systemctl", "service", "iptables", "nft", "ip",
           "apt", "apt-get", "dpkg", "pip", "pip3", "pipx", "npm", "useradd", "usermod", "passwd", "reboot", "shutdown", "poweroff", "sed", "git", "rsync", "scp"}
SHELL_ONLY = {"cd", "export", "source", ".", "alias", "unset", "set", "history", "jobs", "fg", "bg", "ulimit", "umask"}
URB_KEEP = {"odin", "odi", "god", "update", "config", "theme", "dashboard", "tui", "demo", "serve", "ws", "workspace", "backup", "uninstall", "palette"}
URB_DELETE = re.compile(r"^(?:borra|borrar|delete|remove|rm|kill|olvida|reset|restore|--kill|descarta|sensitive|link)$")
FILE_END = re.compile(r"\.(?:txt|json|jsonl|xml|log|csv|tsv|pcap|pcapng|cap|md|html?|py|sh|nmap|gnmap|conf|cfg|ya?ml|evtx|gz|zip|tar|php|js|lst|dic|sig|rule)$", re.I)
FREE_TEXT = ("urb mimir", "urb odin", "urb tasks", "urb logs", "urb scan", "urb serve")


def split(command):
    try:
        return shlex.split(command)
    except ValueError:
        return []


def exists(command):
    """'' si el comando existe; si no, el motivo."""
    words = split(command)
    if not words:
        return "no se entiende"
    if words[0] != "urb":
        return "" if shutil.which(words[0]) or words[0] in SHELL_ONLY else f"{words[0]} no está instalado"
    paths, route = odin.corpus(), odin.route(command)
    if route in paths:
        return ""
    parts = route.split()
    while len(parts) > 2:
        last = parts.pop()
        path = " ".join(parts)
        family = [p for p in paths if p.startswith(path + " ")]
        if path in paths and (path in FREE_TEXT or not family):
            return ""
        if family:
            return f"«{last}» no está en el manual de {path}"
    return "no está en el manual de URB"


def unquoted(command):
    return re.sub(r"'[^']*'|\"(?:\\.|[^\"\\$`])*\"|\\.", "", command)


def host_in(word):
    """La máquina que nombra un argumento, si nombra alguna."""
    url = re.match(r"[a-z][a-z0-9+.-]*://(?:[^/@]*@)?(\[[0-9a-f:]+\]|[^/:?#]+)", word, re.I)
    if url:
        return url[1].strip("[]").lower()
    word = word.split("@")[-1]
    try:
        return str(ipaddress.ip_network(word, strict=False)) if "/" in word else str(ipaddress.ip_address(word))
    except ValueError:
        pass
    match = re.fullmatch(r"(\d+\.[\d,*-]+\.[\d,*-]+\.[\d,*-]+|(?:[a-z0-9_-]+\.)+[a-z]{2,})(?::\d+)?(?:/.*)?", word, re.I)
    if not match or FILE_END.search(word) or Path(word).exists():
        return ""
    return match[1].lower()


def local(host):
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return host == "localhost"


def only_written(command, folder, target=""):
    """'' si URB puede lanzarlo tras tu confirmación; si no, por qué solo se escribe."""
    words = split(command)
    if not words:
        return "no se entiende bien"
    missing = exists(command)
    if missing:
        return missing
    if re.search(r"[;&|<>`$(){}\n!]", unquoted(command)) or re.search(r'"[^"]*[`$]', command):
        return "encadena órdenes, usa variables o escribe en un fichero"
    if re.search(r"[*?\[~#]", unquoted(command)):
        return "usa comodines, que resuelve tu shell"
    name = os.path.basename(words[0])
    if "/" in words[0] or "=" in words[0]:
        return "lanza un programa por su ruta"
    if name in ADMIN:
        return "pide permisos de administrador"
    if name in DELETE or name.startswith("mkfs"):
        return "borra datos"
    if name in RUNNERS or re.fullmatch(r"python[\d.]*|pypy\d*", name):
        return "lanza otro programa o un intérprete"
    if name in CHANGES:
        return "cambia ficheros o el sistema"
    if name in SHELL_ONLY:
        return "es cosa de tu shell"
    if name == "find" and re.search(r"(^|\s)-(exec|execdir|ok|okdir|delete|fprint\w*|fls)\b", command):
        return "borra o lanza otros programas"
    if name == "urb":
        if len(words) == 1 or words[1] in URB_KEEP or (len(words) == 2 and words[1] in ("red", "blue")):
            return "abre otra pantalla de URB o cambia su configuración"
        if any(URB_DELETE.match(w) for w in words[1:]):
            return "borra o cambia permisos"
    roots = [Path(folder).resolve(), Path("/usr/share")]
    for word in words[1:]:
        for part in {word, word.partition("=")[2], re.sub(r"^-[A-Za-z]", "", word)}:
            if not part:
                continue
            host = host_in(part)
            if host:
                if not local(host) and host != target.lower():
                    return f"apunta a {host}, que no es tu objetivo" if target else f"apunta a {host} y no hay objetivo elegido"
                continue
            if "://" in part or not (part.startswith(("/", "..")) or "/.." in part or ("/" in part and Path(folder, part).exists())):
                continue
            path = Path(folder, part).resolve()
            if not any(path.is_relative_to(r) for r in roots):
                return "sale de tu carpeta de trabajo"
    return ""


def run(command, folder):
    """Lanza el comando en una terminal propia: lo ves, puedes responder y se guarda la salida."""
    words = split(command)
    env = {k: v for k, v in os.environ.items() if k not in ("URB_PICK_OUT", "ANTHROPIC_API_KEY", "DEEPSEEK_API_KEY") and not k.startswith(("AI_", "ODIN_"))}
    pid, master = pty.fork()
    if pid == 0:
        try:
            os.chdir(folder)
            os.execvpe(words[0], words, env)
        except OSError as error:
            os.write(2, f"{words[0]}: {error.strerror}\n".encode())
        os._exit(127)
    seen, old = bytearray(), None
    keyboard = sys.stdin.fileno()

    def resize(*_):
        try:
            fcntl.ioctl(master, termios.TIOCSWINSZ, fcntl.ioctl(keyboard, termios.TIOCGWINSZ, struct.pack("HHHH", 0, 0, 0, 0)))
        except OSError:
            pass
    resize()
    before = signal.signal(signal.SIGWINCH, resize)
    try:
        if os.isatty(keyboard):
            old = termios.tcgetattr(keyboard)
            tty.setraw(keyboard)
        watched = [master, keyboard]
        while True:
            ready, _, _ = select.select(watched, [], [])
            if master in ready:
                try:
                    data = os.read(master, 65536)
                except OSError:   # en Linux, el final de una pty
                    data = b""
                if not data:
                    break
                os.write(1, data)
                seen += data
                if len(seen) > CAPTURE * 2:
                    del seen[:-CAPTURE]
            if keyboard in ready:
                data = os.read(keyboard, 4096)
                if data:
                    os.write(master, data)
                else:
                    watched.remove(keyboard)
    finally:
        if old is not None:
            termios.tcsetattr(keyboard, termios.TCSADRAIN, old)
        signal.signal(signal.SIGWINCH, before)
        os.close(master)
        _, status = os.waitpid(pid, 0)
    return os.waitstatus_to_exitcode(status), bytes(seen[-CAPTURE:]).decode("utf-8", "replace")
