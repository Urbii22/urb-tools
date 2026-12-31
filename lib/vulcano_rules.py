#!/usr/bin/env python3
"""Reglas de VULCANO: el formato, dónde se guardan y cómo se buscan.

Una regla es un archivo TOML con datos, nunca con código. Aquí se lee, se
comprueba y se aplica a los eventos. Nada de esto crea alertas: eso es de
blue_detect.
"""
import datetime as dt
import itertools
import json
import os
import re
import tempfile
from dataclasses import dataclass, field, replace
from pathlib import Path

from blue_store import KINDS, clean

FACTORY = Path(__file__).resolve().parent.parent / "config" / "rules"
OWN = Path(os.environ.get("XDG_CONFIG_HOME", "~/.config")).expanduser() / "urb-tools" / "rules"

# Campo de la regla → columna del evento. Los numéricos admiten «>= 500».
FIELDS = {"fuente": "s.kind", "evento": "e.event_type", "equipo": "e.host", "usuario": "e.username", "ip": "e.ip",
          "resultado": "e.result", "destino": "e.dst_ip", "puerto": "e.dst_port", "dominio": "e.name", "metodo": "e.method",
          "ruta": "e.path", "codigo": "e.status", "bytes_salida": "e.bytes_out", "bytes_entrada": "e.bytes_in",
          "agente": "CASE WHEN json_valid(e.detail) THEN json_extract(e.detail,'$.agente') END", "mensaje": "e.message"}
NUMBERS = {"puerto", "codigo", "bytes_salida", "bytes_entrada"}
GROUPS = ("ip", "equipo", "usuario", "destino", "dominio")
KINDS_OF_RULE = ("una", "muchas")
KEYS = ("nombre", "titulo", "version", "mitre", "tipo", "agrupa", "veces", "segundos", "busca")
MAX_COUNT, MAX_SECONDS = 100000, 604800


@dataclass
class Rule:
    name: str
    title: str = ""
    version: int = 1
    mitre: str = ""
    kind: str = "muchas"
    group: str = "ip"
    count: int = 5
    seconds: int = 600
    match: dict = field(default_factory=dict)
    path: Path = None

    @property
    def factory(self):
        return self.path is not None and self.path.parent == FACTORY

    def same(self, other):
        """Buscan lo mismo y se llaman igual, sin mirar la versión."""
        return replace(self, version=0, path=None) == replace(other, version=0, path=None)


# --- Comprobar --------------------------------------------------------------------
def check(rule):
    def bad(text):
        raise ValueError(f"regla {clean(rule.name)[:60]}: {text}")
    if not isinstance(rule.name, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,59}", rule.name):
        bad("el nombre lleva de 2 a 60 minúsculas, números, - o _")
    if not isinstance(rule.title, str) or len(rule.title) > 200 or clean(rule.title) != rule.title:
        bad("el título es un texto de hasta 200 caracteres")
    for value, label, low, high in ((rule.version, "version", 1, 10**6), (rule.count, "veces", 1, MAX_COUNT), (rule.seconds, "segundos", 1, MAX_SECONDS)):
        if type(value) is not int or not low <= value <= high:
            bad(f"{label} es un número entre {low} y {high}")
    if not isinstance(rule.mitre, str) or rule.mitre and not re.fullmatch(r"T\d{4}(\.\d{3})?", rule.mitre):
        bad("la técnica MITRE se escribe como T1110 o T1595.003")
    if rule.kind not in KINDS_OF_RULE:
        bad("tipo es «una» (una vez basta) o «muchas» (muchas veces en poco tiempo)")
    if rule.kind == "una" and rule.count != 1 or rule.kind == "muchas" and rule.count < 2:
        bad("«muchas» necesita veces = 2 o más; «una» no lleva veces")
    if rule.group not in GROUPS:
        bad(f"agrupa es uno de: {', '.join(GROUPS)}")
    if not isinstance(rule.match, dict) or not rule.match:
        bad("falta qué buscar: al menos un campo en [busca]")
    for name, value in rule.match.items():
        if name not in FIELDS:
            bad(f"no existe el campo {clean(name)[:40]}. Hay: {', '.join(FIELDS)}")
        values = value if isinstance(value, list) else [value]
        if not 1 <= len(values) <= 200:
            bad(f"{name} lleva entre 1 y 200 valores")
        for item in values:
            if type(item) not in (int, str) or isinstance(item, str) and (not item or len(item) > 300 or clean(item) != item):
                bad(f"{name}: un texto o un número en cada valor")
            if name in NUMBERS and type(item) is not int and not re.fullmatch(r"[<>]= ?\d{1,15}", str(item)):
                bad(f'{name} es un número, o un límite como ">= 500"')
            if type(item) is int and not 0 <= item < 10**15:
                bad(f"{name}: número fuera de rango")
            if name == "fuente" and item not in KINDS:
                bad(f"fuente es una de: {', '.join(KINDS)}")
    return rule


# --- Leer y guardar ---------------------------------------------------------------
def parse(text, path=None):
    try:
        import tomllib
    except ImportError:
        raise ValueError("las reglas necesitan Python 3.11 o posterior") from None
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise ValueError(f"{path.name if path else 'regla'}: {clean(error)}") from None
    unknown = [key for key in data if key not in KEYS]
    if unknown or "nombre" not in data:
        raise ValueError(f"{path.name if path else 'regla'}: " + (f"no existe la clave {clean(unknown[0])[:40]}" if unknown else "falta el nombre"))
    kind = data.get("tipo", "muchas")
    return check(Rule(data["nombre"], data.get("titulo", ""), data.get("version", 1), data.get("mitre", ""), kind, data.get("agrupa", "ip"),
                      data.get("veces", 1 if kind == "una" else 5), data.get("segundos", 3600 if kind == "una" else 600), data.get("busca", {}), path))


def text(rule):
    """La regla en TOML. Leer lo escrito da la misma regla."""
    quote = lambda value: str(value) if type(value) is int else json.dumps(value, ensure_ascii=False)
    lines = [f"nombre = {quote(rule.name)}", f"titulo = {quote(rule.title)}", f"version = {rule.version}", f"mitre = {quote(rule.mitre)}",
             f"tipo = {quote(rule.kind)}", f"agrupa = {quote(rule.group)}"]
    lines += [f"veces = {rule.count}"] if rule.kind == "muchas" else []
    lines += [f"segundos = {rule.seconds}", "", "[busca]"]
    lines += [f"{name} = " + (f"[{', '.join(map(quote, value))}]" if isinstance(value, list) else quote(value)) for name, value in rule.match.items()]
    return "\n".join(lines) + "\n"


def read_all():
    """({nombre: regla}, [avisos]). Una tuya sustituye a la de fábrica con su nombre."""
    rules, problems = {}, []
    for folder in (FACTORY, OWN):
        for path in sorted(folder.glob("*.toml")) if folder.is_dir() else ():
            try:
                if path.is_symlink() and folder is OWN or not path.is_file() or path.stat().st_size > 65536:
                    raise ValueError(f"{clean(path.name)}: no es un archivo normal o es demasiado grande")
                rule = parse(path.read_text("utf-8"), path)
                if rule.name != path.stem:
                    raise ValueError(f"{clean(path.name)}: el archivo y la regla ({rule.name}) deben llamarse igual")
                rules[rule.name] = rule
            except (ValueError, OSError) as error:
                problems.append(clean(error))
    return dict(sorted(rules.items())), problems


def save(rule):
    """Guarda en tu carpeta. Si cambia lo que había, sube la versión."""
    before = read_all()[0].get(rule.name)
    if before and before.same(rule):
        return before
    rule = check(replace(rule, version=before.version + 1 if before else 1, path=OWN / f"{rule.name}.toml"))
    OWN.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".regla-", dir=OWN)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            out.write(text(rule))
        os.replace(temp, rule.path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
    return rule


# --- Buscar -----------------------------------------------------------------------
def condition(rule):
    """Lo que busca la regla en SQL, siempre con los valores aparte."""
    parts, values = [], []
    for name, value in rule.match.items():
        column, options = FIELDS[name], []
        for item in value if isinstance(value, list) else [value]:
            if name in NUMBERS and type(item) is str:
                options.append(f"{column}{item[:2]}?")
                values.append(int(item[2:]))
            elif name in NUMBERS:
                options.append(f"{column}=?")
                values.append(item)
            else:      # sin distinguir mayúsculas; * es cualquier texto
                options.append(f"{column} LIKE ? ESCAPE '\\'")
                values.append(re.sub(r"([\\%_])", r"\\\1", str(item)).replace("*", "%"))
        parts.append(f"({' OR '.join(options)})")
    return " AND ".join(parts), values


def matches(db, rule):
    """[(id, grupo, hora, segundos)] por grupo y hora, y cuántos no se pueden usar."""
    where, values = condition(rule)
    group = FIELDS[rule.group]
    base = f"FROM events e JOIN sources s ON s.id=e.source_id WHERE {where}"
    rows = db.execute(f"SELECT e.id,{group},e.timestamp_utc {base} AND {group}<>'' AND e.timestamp_utc IS NOT NULL ORDER BY 2,3,1", values)
    found = [(r[0], r[1], r[2], dt.datetime.fromisoformat(r[2]).timestamp()) for r in rows]
    return found, db.execute(f"SELECT count(*) {base}", values).fetchone()[0] - len(found)


def groups(found):
    return [list(items) for _, items in itertools.groupby(found, key=lambda row: row[1])]


def bursts(events, count, seconds):
    """Tramos en los que salta: [(primero, último, el que la hace saltar)].

    Las ventanas que comparten eventos se juntan en un solo tramo.
    """
    spans, left = [], 0
    for right, event in enumerate(events):
        while event[3] - events[left][3] > seconds:
            left += 1
        if right - left + 1 >= count:
            if spans and left <= spans[-1][1]:
                spans[-1] = (spans[-1][0], right, spans[-1][2])
            else:
                spans.append((left, right, right))
    return spans


def describe(rule):
    """Las tres líneas de siempre: qué busca, cómo agrupa y cuándo salta."""
    show = lambda value: " o ".join(map(str, value)) if isinstance(value, list) else str(value)
    looks = "   y   ".join(f"{name} {'' if str(value)[:2] in ('>=', '<=') else '= '}{show(value)}" for name, value in rule.match.items())
    return looks, f"por {rule.group}", when(rule)


def when(rule):
    return f"con una vez basta (junta las de {rule.seconds} s)" if rule.kind == "una" else f"≥ {rule.count} veces en {rule.seconds} s"
