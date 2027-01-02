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
           "docker", "podman", "make", "socat", "vim", "vi", "nvim", "view", "ex", "ed", "emacs", "msfconsole", "java", "go", "cargo", "npx", "yarn", "pnpm",
           "pwsh", "powershell", "nsenter", "flatpak", "snap", "gcc", "g++", "cc", "clang", "at", "batch", "crontab", "tmux", "screen", "osascript", "chroot", "unshare", "ssh-keygen", "strace", "ltrace"}
CHANGES = {"tee", "mv", "cp", "ln", "install", "chmod", "chown", "chgrp", "kill", "pkill", "killall", "systemctl", "service", "iptables", "nft", "ip",
           "apt", "apt-get", "dpkg", "pip", "pip3", "pipx", "npm", "useradd", "usermod", "passwd", "reboot", "shutdown", "poweroff", "sed", "git", "rsync", "scp"}
# Hablan con otra máquina: solo se lanzan si se ve que es tu objetivo
NETWORK = {"curl", "wget", "ping", "ping6", "nmap", "masscan", "nc", "ncat", "netcat", "telnet", "ftp", "tftp", "sftp", "hydra", "medusa", "gobuster", "ffuf",
           "feroxbuster", "dirb", "wfuzz", "nikto", "sqlmap", "whatweb", "wpscan", "traceroute", "tracepath", "smbclient", "enum4linux", "crackmapexec", "netexec", "rpcclient"}
# Entre estos, una palabra suelta es otra máquina: curl http://objetivo otroequipo
BARE = {"curl", "wget", "ping", "ping6", "nmap", "masscan", "nc", "ncat", "netcat", "telnet", "ftp", "tftp", "sftp", "traceroute", "tracepath", "whatweb"}
TAKES_VALUE = re.compile(r"-[pcmtuHXebWUD]|-o[NXGAS]?|-O|--(script|script-args|top-ports|max-time|header|user|user-agent|data|request|min-rate|max-rate|output|output-document|port|cookie)")
# Opciones con las que un programa inofensivo lanza otro. GNU acepta las largas abreviadas
LAUNCHES = {name: re.compile(rule) for name, rule in {
    "nc": r"-[a-zA-Z]*[ec].*|--.*exec", "ncat": r"-[a-zA-Z]*[ec].*|--.*exec", "netcat": r"-[a-zA-Z]*[ec].*|--.*exec",
    "tar": r"--(to-|checkpoint-|use-|rsh|info|new-v).*|-[a-zA-Z]*[IF].*", "sort": r"--co.*", "zip": r"-TT.*|--unzip.*", "man": r"-[PH].*|--(pager|html).*",
    "sqlite3": r"-cmd|\..*", "sqlmap": r"--(os-|eval).*", "tcpdump": r"-z.*", "wget": r"--use-askpass|-e.*|--execute", "ffuf": r"-input-(cmd|shell)"}.items()}
OUTPUT = re.compile(r"-o[NXGAS]?|-O|--ou[a-z-]*")
# -w, -c y -D solo escriben un fichero en estos
OUTPUT_ONLY = {"tcpdump": ("-w",), "tshark": ("-w",), "curl": ("-c", "-D", "--cookie-jar", "--dump-header")}
LISTS = {"nmap": r"-i[LR].*", "masscan": r"-iL.*|--includefile|-c|--conf", "wget": r"-[a-zA-Z]*i.*|--input.*|--config", "curl": r"-K.*|--config|--url-query", "hydra": r"-M.*", "nikto": r"-config"}
UPLOADS = {"curl": r"-T.*|--upload-file|(-[dF]|--(data|form)[a-z-]*=?)?[^@]*=?@.+", "wget": r"--(post|body)-file"}
SHELL_ONLY = {"cd", "export", "source", ".", "alias", "unset", "set", "history", "jobs", "fg", "bg", "ulimit", "umask"}
URB_KEEP = {"odin", "odi", "god", "update", "config", "theme", "dashboard", "tui", "demo", "serve", "ws", "workspace", "backup", "uninstall", "palette"}
URB_DELETE = re.compile(r"^(?:borra|borrar|delete|remove|rm|kill|olvida|reset|restore|--kill|descarta|sensitive|link)$")
FILE_END = re.compile(r"\.(?:txt|json|jsonl|xml|log|csv|tsv|pcap|pcapng|cap|md|html?|py|sh|nmap|gnmap|conf|cfg|ya?ml|evtx|gz|zip|tar|php|js|lst|dic|sig|rule)$", re.I)
FREE_TEXT = ("urb help", "urb mimir", "urb odin", "urb tasks", "urb logs", "urb scan", "urb serve")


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
    if any(p.startswith(route + " ") for p in paths):
        return ""   # urb tasks, urb red lab: sin nada detrás enseñan lo que hay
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
    options = [w.partition("=")[0] for w in words[1:] if w.startswith("-") or name == "sqlite3"]
    if name in LAUNCHES and any(LAUNCHES[name].fullmatch(o) for o in options):
        return "lanza otro programa o un intérprete"
    for option, value in zip(words[1:], words[2:] + [""]):
        long, _, inline = option.partition("=")
        glued = option[2:] if re.match(r"-[oO][^-]", option) and not OUTPUT.fullmatch(option) else ""
        value = glued or inline or value
        if (glued or OUTPUT.fullmatch(long) or long in OUTPUT_ONLY.get(name, ())) and value and Path(folder, value).exists():
            return f"escribiría encima de {value}"
    if name in LISTS and any(re.fullmatch(LISTS[name], o) for o in options):
        return "saca sus destinos de un fichero"
    if name in UPLOADS and any(re.fullmatch(UPLOADS[name], w) and not host_in(w) for w in words[1:]):
        return "envía un fichero tuyo"
    aimed = False
    roots = [Path(folder).resolve(), Path("/usr/share")]
    for word in words[1:]:
        for part in {word, word.partition("=")[2], re.sub(r"^-[A-Za-z]", "", word), word.lstrip("@")}:
            if not part:
                continue
            host = host_in(part)
            if host:
                if not local(host) and host != target.lower():
                    return f"apunta a {host}, que no es tu objetivo" if target else f"apunta a {host} y no hay objetivo elegido"
                aimed = True
                continue
            aimed = aimed or local(part)
            # Un enlace de tu carpeta puede apuntar fuera: se mira siempre que exista
            if "://" in part or not (part.startswith(("/", "..")) or "/.." in part or Path(folder, part).exists()):
                continue
            path = Path(folder, part).resolve()
            if not any(path.is_relative_to(r) for r in roots):
                return "sale de tu carpeta de trabajo"
    for before, word in zip(words, words[1:]) if name in BARE else ():
        if not (word.startswith("-") or TAKES_VALUE.fullmatch(before) or host_in(word) or local(word) or re.fullmatch(r"\d{1,5}(-\d{1,5})?", word)):
            return f"no se sabe si «{word}» es otra máquina"
    if name in NETWORK and not aimed:
        return "no se ve que vaya contra tu objetivo"
    return ""


# Órdenes de URB que solo enseñan lo guardado: ni escriben, ni envían nada a la red
SHOWS = re.compile(r"urb (?:help(?: [a-z]+)*|about|doctor lab|ariadna (?:--texto|--todo|caminos|rastro|[PSFW]-\d+)|vulcano --texto|tartaro (?:check|list)"
                   r"|jano (?:--texto(?: --todo)?|historial|H-\d+(?: --todo)?)"
                   r"|red (?:status|flags|target show|lab (?:list|path)|notes|services(?: list)?(?: --all)?|services show \d{1,5}(?:/(?:tcp|udp))?"
                   r"|scans(?: list)?|scans show (?:latest|S-\d+)|scans diff S-\d+ S-\d+|findings(?: list)?|findings show F-\d+|report preview(?: --map)?)"
                   r"|blue (?:status|sources|detect rules|events(?: --limit \d+)?|events show E-\d+|iocs(?: list)?|link(?: list)?"
                   r"|alerts(?: list)?|alerts show A-\d+|cases(?: list)?|cases show C-\d+))")
LOOKS = {"ls", "pwd", "whoami", "id", "uname", "cat", "head", "tail", "wc", "grep", "stat"}


def only_reads(command):
    """¿Solo mira? Se pregunta después de only_written, que ya descarta lo demás."""
    words = split(command)
    return bool(words) and (words[0] in LOOKS or bool(SHOWS.fullmatch(" ".join(words))))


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
