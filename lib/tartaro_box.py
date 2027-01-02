"""El contenedor de TÁRTARO: requisitos, límites, filtro de red y comprobaciones.

Todo se hace con Podman sin root. El filtro se pone desde fuera, en la red propia
del contenedor: ni toca el firewall de Kali ni se puede cambiar desde dentro.
"""
import ipaddress
import json
import os
import pwd
import re
import shutil
import socket
import subprocess
import threading
from pathlib import Path

HOME = Path(os.environ.get("URB_HOME") or Path(__file__).resolve().parent.parent)
DATA = Path(os.environ.get("XDG_DATA_HOME") or "~/.local/share").expanduser() / "urb-tools/tartaro"
RECIPE = HOME / "config/tartaro"
SECCOMP = Path("/usr/share/containers/seccomp.json")
LABEL = "urb.tartaro"
DNS = "169.254.1.1"          # donde pasta atiende el DNS
HOST_ALIAS = "169.254.1.2"   # por donde pasta deja llegar a Kali
KEEPER, USER = "999:999", "1000:1000"
GRACE = 300                  # margen para leer la pantalla previa
PROFILES = {
    "closed": ("Cerrado", "nada"),
    "model": ("Modelo", "solo el intermediario del modelo"),
    "lab": ("Laboratorio", "solo los destinos autorizados"),
    "internet": ("Internet", "internet, sin Kali ni redes privadas"),
}
ALIASES = {"cerrado": "closed", "modelo": "model", "laboratorio": "lab"}
# clave: (valor de fábrica, mínimo, máximo)
LIMITS = {"MEMORY_MB": (512, 128, 16384), "CPUS": (1, 1, 32), "PROCS": (128, 16, 4096), "MINUTES": (15, 1, 480),
          "TMP_MB": (256, 16, 8192), "OUT_MB": (100, 1, 4096), "MODEL_REQUESTS": (20, 1, 500)}
PRIVATE4 = ("0.0.0.0/8", "10.0.0.0/8", "100.64.0.0/10", "127.0.0.0/8", "169.254.0.0/16", "172.16.0.0/12", "192.0.0.0/24",
            "192.168.0.0/16", "198.18.0.0/15", "224.0.0.0/3")
PRIVATE6 = ("::/127", "::ffff:0:0/96", "64:ff9b::/96", "64:ff9b:1::/48", "2002::/16", "fc00::/7", "fe80::/10", "ff00::/8")


class BoxError(Exception):
    """Fallo que se puede explicar. hint: qué hacer."""
    def __init__(self, text, hint=""):
        super().__init__(text)
        self.hint = hint


def limits():
    values = {}
    for key, (default, low, high) in LIMITS.items():
        raw = os.environ.get("TARTARO_" + key, "") or str(default)
        if not re.fullmatch(r"\d{1,6}", raw) or not low <= int(raw) <= high:
            raise BoxError(f"TARTARO_{key} no vale: {raw[:20]!r}", f"De {low} a {high}: urb config set TARTARO_{key} {default}")
        values[key] = int(raw)
    # /tmp y /salida están en memoria y cuentan para el mismo límite
    if values["TMP_MB"] + values["OUT_MB"] + 64 > values["MEMORY_MB"]:
        raise BoxError("los espacios temporales no caben en la memoria de la sesión",
                       f"TARTARO_MEMORY_MB debe ser al menos {values['TMP_MB'] + values['OUT_MB'] + 64}")
    return values


# --- Podman --------------------------------------------------------------------------
def tool(name):
    return shutil.which(name, path=os.environ.get("PATH", "") + ":/usr/sbin:/sbin")


def environment():
    """Lo justo para Podman: ni claves ni la configuración de contenedores del usuario."""
    keep = ("USER", "LOGNAME", "LANG", "LC_ALL", "TERM", "XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS")
    env = {k: os.environ[k] for k in keep if k in os.environ}
    # La imagen está en tu carpeta personal, también desde la demo, que usa otro HOME
    env["HOME"] = pwd.getpwuid(os.getuid()).pw_dir
    return {**env, "PATH": os.environ.get("PATH", "/usr/bin") + ":/usr/sbin:/sbin", "CONTAINERS_CONF": str(RECIPE / "containers.conf")}


def podman(*args, stdin=None, timeout=60, check=True):
    exe = tool("podman")
    if not exe:
        raise BoxError("falta Podman", "sudo apt install podman")
    try:
        done = subprocess.run([exe, *args], input=stdin, capture_output=True, timeout=timeout, env=environment(),
                              **({} if stdin is not None else {"stdin": subprocess.DEVNULL}))
    except subprocess.TimeoutExpired:
        raise BoxError(f"Podman no ha contestado en {timeout} s (podman {args[0]})", "Mira qué queda con: urb tartaro list") from None
    if check and done.returncode:
        raise BoxError(f"podman {args[0]} ha fallado: {last(done.stderr)}", "Comprueba los requisitos con: urb tartaro check")
    return done


def started(pid):
    """Momento de arranque de un proceso: su número puede repetirse, los dos juntos no."""
    try:
        return Path(f"/proc/{pid}/stat").read_text().rpartition(")")[2].split()[19]
    except (OSError, IndexError):
        return ""


def owner_alive(owner):
    pid, _, start = owner.partition(":")
    return pid.isdigit() and bool(start) and started(pid) == start


def containers():
    """[(nombre, sesión, dueño)] de los contenedores de TÁRTARO. Los ajenos no llevan la etiqueta."""
    raw = podman("ps", "--all", "--filter", f"label={LABEL}=1", "--format", "json").stdout
    return [(c["Names"][0], c["Labels"].get(f"{LABEL}.session", ""), c["Labels"].get(f"{LABEL}.owner", "")) for c in json.loads(raw or b"[]") or []]


def last(raw):
    lines = [l for l in visible(raw.decode("utf-8", "replace")).splitlines() if l.strip()]
    return lines[-1][:300] if lines else "sin explicación"


def visible(text):
    """Texto de fuera, sin controles de terminal ni marcas que cambian el orden."""
    return "".join(c if c == "\n" or c.isprintable() else "�" for c in text)


# --- Requisitos ----------------------------------------------------------------------
def recipe_hash():
    import hashlib
    digest = hashlib.sha256()
    for name in ("Containerfile", "modelo"):
        digest.update((RECIPE / name).read_bytes())
    return digest.hexdigest()


def image():
    """Identificador de la imagen construida, comprobado. BoxError si falta o no es la de esta versión."""
    hint = "Constrúyela con: urb tartaro image"
    found = podman("image", "ls", "--no-trunc", "--filter", f"label={LABEL}.recipe={recipe_hash()}", "--format", "{{.ID}}")
    ids = re.findall(r"\b[0-9a-f]{64}\b", found.stdout.decode())
    if ids:
        return ids[0]
    other = podman("image", "ls", "--filter", f"label={LABEL}.recipe", "--format", "{{.ID}}").stdout.strip()
    raise BoxError("la imagen es de otra versión de URB" if other else "falta la imagen base", hint)


def build():
    """Descarga la base y construye la imagen. Solo cuando lo pide la persona."""
    exe = tool("podman")
    if not exe:
        raise BoxError("falta Podman", "sudo apt install podman")
    before = set(podman("image", "ls", "--no-trunc", "--filter", f"label={LABEL}.recipe", "--format", "{{.ID}}").stdout.decode().split())
    code = subprocess.run([exe, "build", "--label", f"{LABEL}.recipe={recipe_hash()}", "--tag", "localhost/urb-tartaro:latest",
                           "--file", str(RECIPE / "Containerfile"), str(RECIPE)], env=environment(), stdin=subprocess.DEVNULL).returncode
    if code:
        raise BoxError("no se ha podido construir la imagen", "Mira el error de arriba. Hace falta internet")
    now = image()
    for old in before:
        if now not in old:
            podman("image", "rm", old, check=False)
    return now


def requirements():
    """[(nombre, bien, explicación, cómo se arregla)] de lo que comparten todos los perfiles."""
    rows = []
    def add(name, good, text, fix=""):
        rows.append((name, good, text, "" if good else fix))
    found = bool(tool("podman"))
    add("Podman", found, "instalado" if found else "no está instalado", "sudo apt install podman")
    status = Path("/proc/self/status").read_text()
    free = not re.search(r"^NoNewPrivs:\s*1", status, re.M)
    add("Terminal", free and os.getuid() != 0, "con tu usuario, sin root" if free and os.getuid() else
        "eres root: TÁRTARO funciona sin root" if free else "esta terminal la ha abierto un programa que bloquea a Podman (no_new_privs)",
        "Sal de root" if free else "Abre una QTerminal normal y repite la orden")
    if not (found and free and os.getuid()):
        return rows
    # «podman info» diría lo mismo, pero tarda más de dos segundos
    try:
        ids = podman("unshare", "cat", "/proc/self/uid_map").stdout.split()
        mapped = len(ids) >= 6 and ids[1].decode() == str(os.getuid())
    except BoxError as error:
        add("Sin root", False, str(error), f"sudo apt install uidmap && sudo usermod --add-subuids 100000-165535 --add-subgids 100000-165535 {pwd.getpwuid(os.getuid()).pw_name}")
        return rows
    add("Sin root", mapped, "sí" if mapped else "tu usuario no tiene identificadores para contenedores",
        f"sudo usermod --add-subuids 100000-165535 --add-subgids 100000-165535 {pwd.getpwuid(os.getuid()).pw_name}")
    unified = Path("/sys/fs/cgroup/cgroup.controllers")
    own = Path(f"/sys/fs/cgroup/user.slice/user-{os.getuid()}.slice/user@{os.getuid()}.service/cgroup.controllers")
    have = set(own.read_text().split()) if own.is_file() else set()
    missing = [c for c in ("memory", "cpu", "pids") if c not in have]
    add("Límites", unified.is_file() and not missing, "cgroup v2 con memoria, CPU y procesos" if not missing else "no se pueden limitar: " + ", ".join(missing),
        "Hace falta cgroup v2 y una sesión de systemd de tu usuario")
    add("Seccomp", SECCOMP.is_file(), "perfil de Podman" if SECCOMP.is_file() else f"falta {SECCOMP}", "sudo apt install --reinstall golang-github-containers-common")
    try:
        add("Imagen", True, image()[:12])
    except BoxError as error:
        add("Imagen", False, str(error), error.hint.partition(": ")[2])
    return rows


def network_requirements():
    missing = [(n, p) for n, p in (("pasta", "passt"), ("nft", "nftables"), ("nsenter", "util-linux"), ("ip", "iproute2")) if not tool(n)]
    return ("faltan " + ", ".join(n for n, _ in missing), "sudo apt install " + " ".join(p for _, p in missing)) if missing else ("", "")


# --- Red -----------------------------------------------------------------------------
def host_addresses():
    raw = subprocess.run([tool("ip") or "ip", "-j", "addr"], capture_output=True, timeout=10).stdout
    try:
        return sorted({ipaddress.ip_address(a["local"]) for link in json.loads(raw) for a in link.get("addr_info", []) if a.get("local")}, key=str)
    except (ValueError, KeyError, TypeError):
        raise BoxError("no se pueden leer las direcciones de este equipo", "Comprueba: ip -j addr") from None


def gateways():
    found = set()
    for family in ("-4", "-6"):
        raw = subprocess.run([tool("ip") or "ip", family, "-j", "route"], capture_output=True, timeout=10).stdout
        found |= {ipaddress.ip_address(r["gateway"]) for r in json.loads(raw or b"[]") if r.get("gateway")}
    return found


def parse_allow(text):
    """IP:80 · IP:80,443 · IP:1-1000 · [IPv6]:80 → (dirección, [(desde, hasta)])"""
    match = re.fullmatch(r"(?:\[([0-9A-Fa-f:.]+)\]|([0-9.]+)):([0-9,\-]+)", text.strip())
    bad = BoxError(f"destino no válido: {visible(text)[:60]}", "Es IP:PUERTO, sin nombres: 10.10.10.5:80, 10.10.10.5:80,443, 10.10.10.5:1-1000 o [fd00::5]:80")
    if not match:
        raise bad
    try:
        address = ipaddress.ip_address(match[1] or match[2])
    except ValueError:
        raise bad from None
    ports = []
    for part in match[3].split(","):
        ends = re.fullmatch(r"(\d{1,5})(?:-(\d{1,5}))?", part)
        if not ends:
            raise bad
        low, high = int(ends[1]), int(ends[2] or ends[1])
        if not 1 <= low <= high <= 65535:
            raise bad
        ports.append((low, high))
    if getattr(address, "ipv4_mapped", None) or getattr(address, "scope_id", None):
        raise bad
    if address.is_loopback or address.is_multicast or address.is_unspecified or address.is_link_local or address == ipaddress.ip_address("255.255.255.255"):
        raise BoxError(f"{address} no puede ser un destino de laboratorio")
    if address in host_addresses():
        raise BoxError(f"{address} es este equipo", "TÁRTARO nunca deja llegar a Kali desde la sesión")
    if address in gateways():
        raise BoxError(f"{address} es tu puerta de enlace", "TÁRTARO no deja llegar al router ni al anfitrión desde la sesión")
    return address, ports


def show_allow(allow):
    def ports(rows):
        return ",".join(str(a) if a == b else f"{a}-{b}" for a, b in rows)
    return [(f"[{a}]" if a.version == 6 else str(a)) + ":" + ports(p) for a, p in allow]


def ruleset(profile, allow, own):
    """Reglas de la red de la sesión. Lo que no se nombra, se rechaza."""
    lines = ["oif lo accept", "ct state established,related accept",
             "icmpv6 type { nd-neighbor-solicit, nd-neighbor-advert, nd-router-solicit } accept"]
    if profile == "lab":
        for address, ports in allow:
            kind = "ip" if address.version == 4 else "ip6"
            lines.append(f"{kind} daddr {address} tcp dport {{ {', '.join(f'{a}-{b}' if a != b else str(a) for a, b in ports)} }} accept")
    elif profile == "internet":
        lines += [f"ip daddr {DNS} udp dport 53 accept", f"ip daddr {DNS} tcp dport 53 accept"]
        for kind, nets, version in (("ip", PRIVATE4, 4), ("ip6", PRIVATE6, 6)):
            blocked = [ipaddress.ip_network(n) for n in nets] + [ipaddress.ip_network(a) for a in own if a.version == version]
            blocked = ", ".join(str(n) for n in ipaddress.collapse_addresses(blocked))
            lines.append(f"{kind} daddr {{ {blocked} }} counter reject with icmpx admin-prohibited")
        lines += ["meta l4proto { tcp, udp } accept"]
    else:
        raise BoxError(f"el perfil {profile} no lleva red")
    lines.append("counter reject with icmpx admin-prohibited")
    return ("table inet urb_tartaro {\n  chain salida {\n    type filter hook output priority 0; policy drop;\n    "
            + "\n    ".join(lines) + "\n  }\n  chain entrada {\n    type filter hook input priority 0; policy drop;\n"
            "    iif lo accept\n    ct state established,related accept\n"
            "    icmpv6 type { nd-neighbor-solicit, nd-neighbor-advert, nd-router-advert } accept\n  }\n}\n")


def in_netns(pid, *command, stdin=b""):
    return podman("unshare", tool("nsenter") or "nsenter", "-t", str(pid), "-n", *command, stdin=stdin)


# --- Contenedor ------------------------------------------------------------------------
NAMESPACES = 0x7E020000   # CLONE_NEW*: crear espacios propios abre más kernel del necesario


def seccomp(path):
    """El perfil de Podman, sin lo que permite crear espacios de nombres ni montar."""
    try:
        data = json.loads(SECCOMP.read_text())
        assert data["defaultAction"] == "SCMP_ACT_ERRNO"
        rules = data["syscalls"]
        drop = {"clone", "clone3", "unshare", "setns", "mount", "umount", "umount2", "pivot_root", "fsopen", "fsconfig", "fsmount", "fspick",
                "move_mount", "open_tree", "mount_setattr", "bpf", "perf_event_open", "userfaultfd", "io_uring_setup", "io_uring_enter",
                "io_uring_register", "keyctl", "add_key", "request_key"}
        for rule in rules:
            if rule["action"] == "SCMP_ACT_ALLOW":
                rule["names"] = [n for n in rule["names"] if n not in drop]
        data["syscalls"] = [r for r in rules if r["names"]] + [
            {"names": ["clone"], "action": "SCMP_ACT_ALLOW", "args": [{"index": 0, "value": NAMESPACES, "valueTwo": 0, "op": "SCMP_CMP_MASKED_EQ"}]}]
    except (OSError, ValueError, KeyError, TypeError, AssertionError):
        raise BoxError(f"no se puede usar el perfil {SECCOMP}", "sudo apt install --reinstall golang-github-containers-common") from None
    path.write_text(json.dumps(data))


class Box:
    """Un contenedor ya limitado y filtrado. La tarea se lanza después, con argv()."""
    def __init__(self, ident, folder, profile, limit, allow=(), model=False):
        self.ident, self.folder, self.profile, self.limit, self.allow = ident, Path(folder), profile, limit, list(allow)
        self.name = "urb-tartaro-" + ident
        self.model, self.pid, self.cgroup = model, 0, None

    def start(self):
        picture, n = image(), self.limit
        seccomp(self.folder / "seccomp.json")
        args = ["run", "--detach", "--rm", "--name", self.name, "--label", LABEL + "=1", "--label", f"{LABEL}.session={self.ident}",
                "--label", f"{LABEL}.owner={os.getpid()}:{started(os.getpid())}",
                "--pull=never", "--init", "--read-only", "--read-only-tmpfs=false", "--cap-drop=all",
                "--security-opt", "no-new-privileges", "--security-opt", f"seccomp={self.folder / 'seccomp.json'}",
                "--user", KEEPER, "--passwd=false", "--hostname", "tartaro", "--no-hosts", "--http-proxy=false", "--log-driver", "none",
                "--ipc", "private", "--memory", f"{n['MEMORY_MB']}m", "--memory-swap", f"{n['MEMORY_MB']}m", "--cpus", str(n["CPUS"]),
                "--pids-limit", str(n["PROCS"]), "--timeout", str(n["MINUTES"] * 60 + GRACE), "--shm-size", "1m",
                "--tmpfs", f"/tmp:rw,size={n['TMP_MB']}m,mode=1777,nosuid,nodev", "--tmpfs", f"/salida:rw,size={n['OUT_MB']}m,mode=1777,nosuid,nodev",
                "--volume", f"{self.folder / 'entrada'}:/entrada:ro,nosuid,nodev"]
        if self.model:
            args += ["--volume", f"{self.folder / 'modelo'}:/modelo:ro,nosuid,nodev,noexec"]
        if self.profile in ("closed", "model"):
            args += ["--network", "none"]
        else:
            args += ["--network", "pasta"] + (["--dns", DNS, "--dns-search", "."] if self.profile == "internet" else ["--dns", "none"])
        podman(*args, picture, "sleep", "infinity", timeout=90)
        data = json.loads(podman("inspect", self.name).stdout)[0]
        self.pid = int(data["State"]["Pid"])
        self.cgroup = Path("/sys/fs/cgroup") / str(data["State"].get("CgroupPath", "")).lstrip("/")
        self.verify(data)
        if self.profile in ("lab", "internet"):
            self.filter()

    def verify(self, data):
        """Lo que Podman dice haber aplicado, no lo que se le pidió."""
        host, n = data["HostConfig"], self.limit
        mounts = {m["Destination"]: m for m in data["Mounts"]}
        wanted = {"/entrada": "entrada", **({"/modelo": "modelo"} if self.model else {})}
        good = {
            "las carpetas que ve": set(mounts) == set(wanted) and all(Path(mounts[d]["Source"]) == (self.folder / s).resolve() and not mounts[d]["RW"] for d, s in wanted.items()),
            "el modo sin privilegios": not host["Privileged"] and not host["CapAdd"] and not data["EffectiveCaps"] and not data["BoundingCaps"] and not host["Devices"],
            "el sistema de solo lectura": host["ReadonlyRootfs"],
            "los espacios temporales": set(host["Tmpfs"]) == {"/tmp", "/salida"},
            "la memoria": host["Memory"] == host["MemorySwap"] == n["MEMORY_MB"] * 1024 * 1024,
            "el número de procesos": host["PidsLimit"] == n["PROCS"],
            "el tiempo": data["Config"].get("Timeout") == n["MINUTES"] * 60 + GRACE,
            "la red": host["NetworkMode"] == ("none" if self.profile in ("closed", "model") else "pasta"),
        }
        bad = [name for name, ok in good.items() if not ok]
        if bad:
            raise BoxError("Podman no ha aplicado " + ", ".join(bad), "La sesión no se abre. Comprueba la versión: podman --version")

    def filter(self):
        in_netns(self.pid, tool("nft") or "nft", "-f", "-", stdin=ruleset(self.profile, self.allow, host_addresses()).encode())
        table = json.loads(in_netns(self.pid, tool("nft") or "nft", "-j", "list", "table", "inet", "urb_tartaro").stdout)["nftables"]
        chains = {c["chain"]["hook"]: c["chain"]["policy"] for c in table if "chain" in c}
        if chains != {"output": "drop", "input": "drop"}:
            raise BoxError("el filtro de red no ha quedado puesto")

    def argv(self, command, tty=False, env=()):
        extra = [x for pair in env for x in ("--env", pair)]
        return [tool("podman") or "podman", "exec", *(["--interactive", "--tty"] if tty else []), "--user", USER, "--workdir", "/tmp",
                "--env", "HOME=/tmp", "--env", "LANG=C.UTF-8", *extra, self.name, *command]

    def probe(self):
        """Comprobaciones dentro del propio contenedor, antes de lanzar la tarea: [(bien, imprescindible, texto)]"""
        networked = self.profile in ("lab", "internet")
        plan = {"home": pwd.getpwuid(os.getuid()).pw_dir, "blocked": [], "reach": [], "dns": DNS if self.profile == "lab" else "", "limit": self.limit, "net": networked}
        door = Door() if networked else None
        try:
            if door:
                plan["blocked"] = [[str(a), door.port] for a in (*host_addresses(), HOST_ALIAS) if not ipaddress.ip_address(str(a)).is_loopback]
                plan["control"] = []
                if self.profile == "lab":
                    used = {str(a) for a, _ in self.allow}
                    plan["control"] = [[next(a for a in ("1.1.1.1", "9.9.9.9", "8.8.8.8") if a not in used), 443]]
                    address, ports = self.allow[0]
                    spare = next((p for p in (81, 444, 8081, 65000) if not any(a <= p <= b for a, b in ports)), 0)
                    plan["control"] += [[str(address), spare]] if spare else []
                    plan["reach"] = [[str(a), p[0][0]] for a, p in self.allow[:8]]
                else:
                    plan["reach"] = [["1.1.1.1", 443]]
            done = podman("exec", "--interactive", "--user", USER, self.name, "/usr/bin/python3", "-I", "-", stdin=(f"PLAN = {plan!r}\n" + PROBE).encode(), timeout=40)
            try:
                got = json.loads(done.stdout)
            except ValueError:
                raise BoxError("la comprobación del contenedor no ha terminado") from None
            knocks = door.close() if door else 0
        finally:
            if door:
                door.close()
        rows = [(got["files"], True, "no ve tus archivos"), (got["caps"], True, "sin privilegios ni forma de ganarlos"),
                (got["limits"], True, "límites aplicados")]
        if not networked:
            rows.append((got["alone"], True, "sin red"))
        else:
            if self.profile == "lab":
                rows += [(not got["control"], True, "no llega a otros destinos"), (not got["dns"], True, "sin DNS")]
            rows.append((not got["blocked"] and not knocks, True, "no llega a Kali ni a sus redes" if self.profile == "internet" else "no llega a Kali"))
            for address, port in plan["reach"]:
                rows.append(([address, port] in got["reach"], False, f"llega a {address}:{port}" if self.profile == "lab" else "sale a internet"))
        return rows

    def event(self, name, key):
        """Veces que se ha alcanzado un límite, según el kernel."""
        try:
            return int(dict(l.split() for l in (self.cgroup / name).read_text().splitlines()).get(key, 0))
        except (OSError, ValueError, TypeError):
            return 0

    def alive(self):
        return podman("container", "exists", self.name, check=False).returncode == 0

    def stop(self):
        """Detiene todos los procesos y borra el contenedor. False si queda algo."""
        # Con muchos procesos, Podman puede estar borrándolo todavía: se insiste antes de darlo por pendiente
        for wait in (0, 1, 2, 4):
            threading.Event().wait(wait)
            try:
                podman("rm", "--force", "--time", "0", "--ignore", self.name, check=False, timeout=30)
                if not self.alive():
                    return True
            except BoxError:
                continue
        return False


class Door:
    """Un puerto abierto en Kali a propósito: si la sesión llega a él, el filtro no sirve."""
    def __init__(self):
        self.sockets, self.knocks, self.done = [], 0, False
        first = socket.create_server(("0.0.0.0", 0))
        self.port = first.getsockname()[1]
        self.sockets.append(first)
        try:
            self.sockets.append(socket.create_server(("::", self.port), family=socket.AF_INET6))
        except OSError:
            pass
        for s in self.sockets:
            s.settimeout(0.2)
            threading.Thread(target=self.wait, args=(s,), daemon=True).start()
        # Sin esta llamada propia, «no ha llegado» podría ser solo una puerta que no abre
        socket.create_connection(("127.0.0.1", self.port), 2).close()
        for _ in range(30):
            if self.knocks:
                break
            threading.Event().wait(0.1)
        if not self.knocks:
            raise BoxError("no se puede comprobar si la sesión llega a Kali")

    def wait(self, server):
        while not self.done:
            try:
                server.accept()[0].close()
                self.knocks += 1
            except TimeoutError:
                continue
            except OSError:
                return

    def close(self):
        if not self.done:
            threading.Event().wait(0.3)
            self.done = True
            for s in self.sockets:
                s.close()
        return self.knocks - 1


# Se ejecuta dentro del contenedor, con el mismo usuario que la tarea
PROBE = r'''
import ctypes, json, os, re, socket, struct, threading
def read(path):
    try:
        with open(path) as f: return f.read()
    except OSError: return ""
def writable(path):
    try:
        with open(path + "/.urb-prueba", "x"): pass
        os.unlink(path + "/.urb-prueba"); return True
    except OSError: return False
def size(path):
    s = os.statvfs(path); return s.f_frsize * s.f_blocks // 1048576
def connect(address, port):
    try:
        socket.create_connection((address, port), 3).close(); return True
    except ConnectionRefusedError: return None
    except OSError: return False
def group(targets, refused):
    found, lock = [], threading.Lock()
    def one(a, p):
        r = connect(a, p)
        if r or (r is None and refused):
            with lock: found.append([a, p])
    threads = [threading.Thread(target=one, args=t) for t in targets]
    [t.start() for t in threads]; [t.join() for t in threads]
    return found
def dns(address):
    if not address: return False
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(2)
    try:
        s.sendto(struct.pack(">6H", 7, 256, 1, 0, 0, 0) + b"\x07example\x03com\x00\x00\x01\x00\x01", (address, 53)); return bool(s.recv(512))
    except OSError: return False
status, limit, cg = read("/proc/self/status"), PLAN["limit"], "/sys/fs/cgroup/"
caps = re.findall(r"^Cap(?:Inh|Prm|Eff|Bnd|Amb):\s*([0-9a-f]+)", status, re.M)
quota = read(cg + "cpu.max").split()
out = {
    "files": not os.path.exists(PLAN["home"]) and not any(writable(p) for p in ("/", "/etc", "/usr", "/var", "/dev", "/dev/shm", "/entrada")) and writable("/tmp") and writable("/salida"),
    "caps": os.getuid() == 1000 and len(caps) == 5 and not any(int(c, 16) for c in caps) and "NoNewPrivs:\t1" in status and "Seccomp:\t2" in status
            and ctypes.CDLL(None).unshare(0x10000000) != 0,
    "limits": read(cg + "memory.max").strip() == str(limit["MEMORY_MB"] * 1048576) and read(cg + "memory.swap.max").strip() == "0"
              and read(cg + "pids.max").strip() == str(limit["PROCS"]) and len(quota) == 2 and quota[0].isdigit() and int(quota[0]) == limit["CPUS"] * int(quota[1])
              and size("/tmp") == limit["TMP_MB"] and size("/salida") == limit["OUT_MB"],
    "alone": [l.split(":")[0].strip() for l in read("/proc/net/dev").splitlines()[2:]] == ["lo"],
}
if PLAN["net"]:
    out.update(blocked=group(PLAN["blocked"], False), control=group(PLAN["control"], True), reach=group(PLAN["reach"], True), dns=dns(PLAN["dns"]))
print(json.dumps(out))
'''
