"""Qué puede leer ODÍN: dónde estás, el manual, tus datos y la última salida.

URB recoge cada trozo con sus propios comandos, comprueba el permiso, lo recorta
y tapa lo que parece una clave. El modelo nunca lee nada por su cuenta.
"""
import os
import re
import secrets
import subprocess
import unicodedata
from pathlib import Path

import blue_links
import odin
from nmap_services import parse_scan
from odin_store import DATA

HOME = Path(os.environ.get("URB_HOME") or Path(__file__).resolve().parent.parent)
PIECE, TOTAL = 7000, 24000
NEEDS = {"salida": "salida", "hallazgos": "datos", "servicios": "datos", "escaneos": "datos", "mapa": "datos", "notas": "datos",
         "casos": "datos", "alertas": "datos", "hechos": "datos", "historial": "historial"}


class Denied(Exception):
    """El dato existe o podría existir, pero no se puede usar aquí."""


class Scope:
    def __init__(self, kind, name, path=None):
        self.kind, self.name, self.path = kind, name, Path(path) if path else None
        self.key = f"{kind}:{path}" if path else kind

    def sensitive(self):
        return bool(self.path) and sensitive([self.kind, str(self.path)])


class Piece:
    """Un trozo de contexto con su procedencia."""
    def __init__(self, kind, title, text, origin=None):
        self.kind, self.title, self.origin = kind, title, origin
        self.text, self.hidden = redact(clean(text))

    def cut(self, limit):
        if len(self.text) > limit:
            # Lo último de una salida suele ser lo que importa
            self.text = "[…recortado…]\n" + self.text[-limit:] if self.kind == "salida" else self.text[:limit] + "\n[…recortado…]"
        return self


def clean(text):
    """Sin secuencias de terminal, controles ni marcas que alteren el orden."""
    text = re.sub(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)?|[@-Z\\-_])", "", text).replace("\r\n", "\n")
    return "".join(c if c in "\n\t" or unicodedata.category(c) not in ("Cc", "Cf", "Cs", "Zl", "Zp") else "?" for c in text)


SECRETS = (
    (r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)", re.S, "[clave privada oculta]"),
    (r"\b(?:gh[pousr]_|github_pat_|glpat-|xox[abprs]-|sk-|sk_live_|AKIA|AIza)[A-Za-z0-9_-]{10,}|\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_.-]+", 0, "[token oculto]"),
    (r"((?:authorization|cookie|set-cookie|x-api-key)\s*:\s*)[^\n]+", re.I, r"\1[oculto]"),
    (r"((?:password|passwd|passphrase|contraseña|secret|token|api[_-]?key|access[_-]?key)[a-z0-9_-]*[\"']?\s*[=:]\s*)(?!\s)[^\s,;]+", re.I, r"\1[oculto]"),
    (r"([a-z][a-z0-9+.-]*://[^\s:@/]+:)[^\s@/]+(@)", re.I, r"\1[oculto]\2"),
)


def redact(text):
    hidden = 0
    for pattern, flags, mark in SECRETS:
        text, count = re.subn(pattern, mark, text, flags=flags)
        hidden += count
    return text, hidden


# --- Dónde estás --------------------------------------------------------------------------
def current_lab():
    """(ruta, de la carpeta) del laboratorio en uso, con la misma regla que URB RED."""
    here = Path.cwd()
    for folder in (here, *here.parents):
        if blue_links.lab_meta(folder):
            return folder, True
    try:
        path = Path((DATA / "state/active-lab").read_text("utf-8").splitlines()[0])
    except (OSError, IndexError):
        return None, False
    return (path, False) if path.is_absolute() and blue_links.lab_meta(path) else (None, False)


def current_workspace():
    import blue_cli
    try:
        return blue_cli.active()
    except (ValueError, OSError):
        return None


def where():
    profile, (lab, inside) = os.environ.get("URB_PROFILE", ""), current_lab()
    if profile == "blue" and current_workspace():
        path = current_workspace()
        return Scope("blue", path.name, path)
    if lab and (inside or profile == "red"):
        return Scope("red", blue_links.lab_name(lab), lab)
    return Scope("general", "general")


def sensitive(origin):
    kind, path = origin
    return blue_links.lab_sensitive(path) if kind == "red" else blue_links.workspace_sensitive(Path(path))


def compatible(a, b):
    """¿Pueden ir juntos en una conversación? RED y BLUE, solo con vínculo."""
    if list(a) == list(b):
        return True
    if a[0] == b[0]:
        return False
    lab, space = (a[1], b[1]) if a[0] == "red" else (b[1], a[1])
    try:
        return blue_links.may_read(Path(space), lab)
    except (ValueError, OSError):
        return False


class Reader:
    """Reúne trozos para una conversación, sin mezclar lo que no está vinculado."""
    def __init__(self, scope, external, origins=(), piped=""):
        self.scope, self.external, self.piped = scope, external, piped
        self.origins = [list(o) for o in origins]
        if scope.path and [scope.kind, str(scope.path)] not in self.origins:
            self.origins.append([scope.kind, str(scope.path)])

    def check(self, origin):
        name = Path(origin[1]).name
        if self.external and sensitive(origin):
            raise Denied(f"{name} está marcado como sensible: sus datos no salen a un servicio de fuera")
        for other in self.origins:
            if not compatible(origin, other):
                if origin[0] == other[0]:
                    raise Denied(f"esta conversación ya lleva datos de {Path(other[1]).name}. Para hablar de {name}: odin nuevo")
                lab, space = (origin[1], other[1]) if origin[0] == "red" else (other[1], origin[1])
                raise Denied(f"el espacio {Path(space).name} no está vinculado al laboratorio {Path(lab).name}. Para permitirlo: urb blue link add {Path(lab).name}")
        if origin not in self.origins:
            self.origins.append(origin)
        return origin

    def permitted(self, origin):
        """Lo ya hablado vale mientras siga permitido."""
        try:
            there = bool(blue_links.lab_meta(origin[1])) if origin[0] == "red" else (Path(origin[1]) / ".urb-blue").is_file()
            return there and not (self.external and sensitive(origin)) and (not self.scope.path or compatible(origin, [self.scope.kind, str(self.scope.path)]))
        except (OSError, ValueError, IndexError, TypeError):
            return False

    def lab(self):
        if self.scope.kind == "red":
            return self.scope.path
        lab, _ = current_lab()
        if self.scope.kind == "blue":
            # Desde BLUE manda el vínculo, no el laboratorio que tengas elegido en RED
            linked = [Path(l["lab"]) for l in blue_links.allowed(self.scope.path)]
            if not linked:
                raise Denied(f"{self.scope.name} no está vinculado a ningún laboratorio de RED: urb blue link add <laboratorio>")
            lab = lab if lab in linked else linked[0] if len(linked) == 1 else None
            if lab is None:
                raise Denied("hay varios laboratorios vinculados: elige uno con urb red lab use <nombre>")
        if lab is None:
            raise Denied("no hay ningún laboratorio elegido: urb red lab use <nombre>")
        return lab

    def space(self):
        space = self.scope.path if self.scope.kind == "blue" else current_workspace()
        if space is None:
            raise Denied("no hay ningún espacio de BLUE elegido: urb blue workspace use <nombre>")
        return space

    def urb(self, *args, kind):
        path = self.lab() if kind == "red" else self.space()
        origin = self.check([kind, str(path)])
        done = subprocess.run([str(HOME / "bin/urb"), "--no-color", *args], cwd=path if kind == "red" else None, capture_output=True, text=True,
                              errors="replace", timeout=30, stdin=subprocess.DEVNULL, env={**os.environ, "URB_PICK_OUT": "", "COLUMNS": "160"})
        if done.returncode:
            raise Denied(clean(done.stderr or done.stdout).strip().splitlines()[-1][:200] if (done.stderr or done.stdout).strip() else "no hay datos")
        return done.stdout, origin

    def need(self, name, question=""):
        """Un trozo por su nombre o identificador; None si eso no existe."""
        name = name.strip()
        match = re.fullmatch(r"([FSEAC])-?(\d{1,6})", name.upper())
        if match:
            return self.record(match[1], f"{match[1]}-{int(match[2]):03d}")
        name = odin.fold(name)
        if name == "salida":
            text, command = (self.piped, "") if self.piped else last_output()
            if not text:
                raise Denied("no veo la salida del último comando. Solo se puede dentro de URB (urb god, red o blue), o con: comando | odin - <pregunta>")
            code = os.environ.get("URB_LAST_RC", "")
            title = "salida de la tubería" if self.piped else f"salida de «{command}»" + (f" (código {code})" if code.isdigit() else "")
            return Piece("salida", title, text)
        simple = {"hallazgos": ("red", "red", "findings", "list"), "servicios": ("red", "red", "services", "list"), "escaneos": ("red", "red", "scans", "list"),
                  "mapa": ("red", "ariadna", "--texto"), "notas": ("red", "red", "notes"), "casos": ("blue", "blue", "cases", "list"),
                  "alertas": ("blue", "blue", "alerts", "list"), "hechos": ("blue", "jano", "--texto")}
        if name in simple:
            kind, *args = simple[name]
            text, origin = self.urb(*args, kind=kind)
            if name == "escaneos":
                # Con la lista sola no se sabe qué ha cambiado: va también la comparación de los dos últimos
                last = sorted(set(re.findall(r"^\s*(S-\d+)\b", text, re.M)), key=lambda s: int(s[2:]))[-2:]
                text += self.compare(last) if len(last) == 2 else ""
            if name == "casos":
                # La lista solo trae títulos: lo que has averiguado está en las notas de los abiertos
                for ident in re.findall(r"^(C-\d+) \| (?!closed)", text, re.M)[-3:]:
                    text += "\n" + self.urb("blue", "cases", "show", ident, kind="blue")[0]
            return Piece("datos", f"{name} de {Path(origin[1]).name}", text, origin)
        if name.startswith("manual:"):
            return manual_for(name[7:])
        if name == "historial":
            return history(question)
        return None

    def compare(self, pair):
        try:
            return f"\nCambios de {pair[0]} a {pair[1]}:\n" + self.urb("red", "scans", "diff", *pair, kind="red")[0]
        except Denied as why:
            return f"\nNo se han podido comparar {pair[0]} y {pair[1]}: {why}\n"

    def record(self, kind, ident):
        if kind == "F":
            lab = self.lab() if self.scope.kind != "blue" else None
            if lab is None:
                try:
                    lab, ident, fields = blue_links.finding(self.scope.path, ident)
                except ValueError as error:
                    raise Denied(str(error)) from None
            else:
                try:
                    fields = blue_links.read_finding(lab, ident)
                except (OSError, ValueError):
                    raise Denied(f"{ident} no existe en {blue_links.lab_name(lab)}") from None
            return Piece("datos", ident, blue_links.finding_text(lab, ident, fields), self.check(["red", str(lab)]))
        args = {"S": ("red", "red", "scans", "show"), "E": ("blue", "blue", "events", "show"), "A": ("blue", "blue", "alerts", "show"), "C": ("blue", "blue", "cases", "show")}[kind]
        text, origin = self.urb(*args[1:], ident, kind=args[0])
        if kind == "S" and ".gnmap " not in text:
            # Sin ese fichero, la orden no enseña los puertos; el XML también los tiene
            base = re.search(r"scans/([A-Za-z0-9][A-Za-z0-9._:,+-]*\.xml) ", text)
            ports = parse_scan(self.lab() / "scans" / base[1])[1] if base else []
            text += "".join(f"\n{p['host']} {p['port']}/{p['proto']} {p['state']} {p['service']} {p['product']} {p['version']}".rstrip() for p in ports)
        if kind == "C":
            try:   # Un caso se entiende por sus hechos, nunca por sus paquetes
                text += "\nHechos de JANO:\n" + self.urb("jano", "--caso", ident, "--texto", kind="blue")[0]
            except Denied:
                pass
        return Piece("datos", ident, text, origin)

    def state(self):
        """Dos líneas: dónde estás y cuánto hay. Sale siempre de URB, no de la charla."""
        lines = [f"Entorno: {os.environ.get('URB_PROFILE', '').upper() or 'terminal normal'}. Carpeta: {clean(str(Path.cwd()))}"]
        if self.scope.kind == "red":
            meta = blue_links.lab_meta(self.scope.path)
            count = lambda folder, pattern: sum(1 for _ in (self.scope.path / folder).glob(pattern))
            lines.append(f"Laboratorio {self.scope.name}, objetivo {clean(meta.get('target', '')) or 'sin elegir'}, {count('findings', 'F-*.finding')} hallazgos, {count('scans', '*.xml')} escaneos con XML")
        elif self.scope.kind == "blue":
            linked = ", ".join(l["name"] for l in blue_links.allowed(self.scope.path)) or "ninguno"
            hud = (self.scope.path / ".hud").read_text("ascii", "replace").split() if (self.scope.path / ".hud").is_file() else []
            lines.append(f"Espacio {self.scope.name}" + (f", {hud[0]} alertas y {hud[1]} casos abiertos" if len(hud) == 2 else "") + f". Laboratorios vinculados: {linked}")
        else:
            lab, space = current_lab()[0], current_workspace()
            lines.append(f"Laboratorio elegido: {blue_links.lab_name(lab) if lab else 'ninguno'}. Espacio de BLUE: {space.name if space else 'ninguno'}")
        return "\n".join(lines)


def history(question):
    import mimir
    words = [w for w in re.findall(r"[\w.-]{3,}", question) if odin.tokens(w) and not re.fullmatch(r"(otra|ultima|vez|lance|use|aquel|comando|orden|hice)", odin.fold(w))]
    rows = {}
    for word in words[:6]:
        for row in mimir.search(word, False)[0][:8]:
            rows[row["ref"]] = row
    if not rows:
        raise Denied("MÍMIR no recuerda nada de eso")
    return Piece("historial", "historial de MÍMIR", "\n".join(f"{r['kind']} | {r['state']} | {r['text']} | {r['place']}" for r in list(rows.values())[:20]))


# --- La última salida de la terminal -------------------------------------------------------
HEAD = re.compile(r"^[^\w\[]{0,3}\[[^\w\]]{0,4}(?:GOD|RED|BLUE)\]")
TYPED = re.compile(r"^[^\w]{1,6}\s(.*)$")
MYSELF = re.compile(r"^\s*(?:noglob\s+)?(?:urb\s+(?:-\S+\s+)*(?:god\s+)?)?(?:odi[a-z]*|od[íi]n|ask)\b", re.I)


def blocks(screen):
    """[(comando, salida)] de una pantalla con el prompt de URB."""
    lines, found, i = screen.split("\n"), [], 0
    while i < len(lines):
        if HEAD.match(lines[i]) and i + 1 < len(lines):
            typed = TYPED.match(lines[i + 1])
            found.append([typed[1].strip() if typed else "", []])
            i += 2
            continue
        if found:
            found[-1][1].append(lines[i].rstrip())
        i += 1
    # El aviso «✘ 1» de la derecha es del prompt, no del comando
    return [(re.sub(r"\s{2,}(?:✘ \d+)?(?:\s*⚙ \d+)?$", "", c), "\n".join(o).strip("\n")) for c, o in found]


def last_output():
    pane = os.environ.get("TMUX_PANE", "")
    if not re.fullmatch(r"%\d+", pane) or not os.environ.get("TMUX"):
        return "", ""
    try:
        done = subprocess.run(["tmux", "capture-pane", "-p", "-J", "-S", "-3000", "-t", pane], capture_output=True, text=True, errors="replace", timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        return "", ""
    for command, text in reversed(blocks(done.stdout)):
        if command and not MYSELF.match(command):
            return text or "(sin salida)", clean(command)[:200]
    return "", ""


# --- Manual ----------------------------------------------------------------------------------
def manual_index():
    """Cada comando con sus argumentos y para qué sirve: con el nombre solo, el modelo no acierta."""
    return "\n".join(f"{syntax} — {text}" for syntax, text in odin.index().values())


def manual_for(question, limit=8):
    return Piece("pregunta", "manual", "\n".join(f"{command} — {text[:300]}" for command, text, _ in odin.search(question, limit)) or "(nada claro en el manual)")


OUTPUT = re.compile(r"\b(salida|output|resultado|comando anterior|ultimo comando|anterior|acabo de|esto|este error|esta pantalla|ha fallado|falla|error|arriba)\b")
STUCK = re.compile(r"\b(atasca\w*|siguiente paso|por donde (?:sigo|continuo|tiro|empiezo)|como sigo|que hago ahora|continuar|seguir)\b")
PAST = re.compile(r"\b(la otra vez|ultima vez|aquel comando|ya hice|como (?:lance|hice|use))\b")


def guess(question, scope):
    """Lo que conviene mandar ya con la pregunta, para no gastar otra vuelta."""
    text, wanted = odin.fold(question), []
    wanted += [f"{k}-{int(n):03d}" for k, n in re.findall(r"\b([FSEAC])-(\d{1,6})\b", question.upper())]
    if OUTPUT.search(text):
        wanted.append("salida")
    if re.search(r"\b(hallazgos?|findings?)\b", text):
        wanted.append("hallazgos")
    if re.search(r"\b(servicios?|puertos? abiertos?)\b", text) and scope.kind == "red":
        wanted.append("servicios")
    if scope.kind == "red" and re.search(r"\b(ha|han) cambiado\b|\b(puertos?|servicios?) nuevos?\b|\bnuevos? (puertos?|servicios?)\b", text):
        wanted.append("escaneos")
    if STUCK.search(text):
        wanted += ["mapa", "hallazgos"] if scope.kind == "red" else ["alertas", "casos"] if scope.kind == "blue" else []
    if scope.kind == "blue" and re.search(r"\b(casos?|ataques?|atacantes?|atacad[oa]s?|atacaron|intrus\w+|incidentes?|inyecci\w+)\b", text):
        wanted.append("casos")
    if PAST.search(text):
        wanted.append("historial")
    return list(dict.fromkeys(wanted))


def fence(pieces, limit=TOTAL):
    """Los datos van entre marcas al azar: un registro no puede cerrarlas."""
    mark, out, room = secrets.token_hex(4), [], limit
    for piece in pieces:
        piece.cut(min(PIECE, max(500, room)))
        room -= len(piece.text)
        out.append(f"<datos-{mark} origen=\"{re.sub(chr(34), '', piece.title)}\">\n{piece.text}\n</datos-{mark}>")
    return "\n\n".join(out)
