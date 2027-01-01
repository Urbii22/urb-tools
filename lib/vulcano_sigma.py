#!/usr/bin/env python3
"""Lleva una regla de VULCANO a Sigma, el formato común de los SIEM.

Las de «una vez basta» son una regla Sigma normal. Las de «muchas veces» añaden
una correlación, que no todos los conversores admiten: se avisa.
"""
import datetime as dt
import fnmatch
import json
import os
import uuid

from vulcano_rules import NUMBERS

# fuente → (logsource, {campo de URB: campo de Sigma})
SOURCES = {
    "windows": ({"product": "windows", "service": "security"},
                {"evento": "EventID", "usuario": "TargetUserName", "ip": "IpAddress", "equipo": "Computer"}),
    "web": ({"category": "webserver"},
            {"ip": "c-ip", "usuario": "cs-username", "metodo": "cs-method", "ruta": "cs-uri-stem", "codigo": "sc-status", "bytes_entrada": "sc-bytes",
             "agente": "cs-user-agent", "equipo": "cs-host"}),
    "dns": ({"category": "dns"}, {"ip": "src_ip", "dominio": "query", "destino": "dst_ip", "puerto": "dst_port"}),
    "conn": ({"category": "firewall"}, {"ip": "src_ip", "destino": "dst_ip", "puerto": "dst_port"}),
    "http": ({"category": "proxy"}, {"ip": "c-ip", "dominio": "cs-host", "metodo": "cs-method", "ruta": "c-uri", "codigo": "sc-status",
                                     "agente": "c-useragent", "destino": "dst_ip", "puerto": "dst_port"}),
    "linux": ({"product": "linux", "service": "sshd"}, {}),
}
SSH = {"failure": "Failed password", "success": "Accepted "}


def source(rule):
    kind, event = rule.match.get("fuente"), rule.match.get("evento")
    if isinstance(kind, list):
        raise ValueError("Sigma describe una sola fuente por regla: haz una regla para cada una")
    if kind == "pcap":
        if event not in ("conn", "dns", "http"):
            raise ValueError("para exportarla, di qué se mira en la captura: evento=conn, evento=dns o evento=http")
        return event
    if kind:
        return kind
    events = event if isinstance(event, list) else [event]
    if event and all(str(e).isdigit() for e in events):
        return "windows"
    if event in ("ssh_auth", "auth"):
        return "linux"
    raise ValueError("para exportarla, la regla tiene que decir de qué fuente es: fuente=web, windows, linux o pcap")


def scalar(value):
    return str(value) if type(value) is int else json.dumps(value, ensure_ascii=False)      # un texto JSON también es YAML


def export(rule):
    """(texto YAML, avisos)"""
    kind, notes = source(rule), []
    log, names = SOURCES[kind]
    detection, keywords = [], []
    for name, value in rule.match.items():
        if name == "fuente" or name == "evento" and kind != "windows":
            continue
        values = value if isinstance(value, list) else [value]
        if kind == "linux":
            # El registro de Linux es texto libre: Sigma busca palabras
            if name not in ("resultado", "usuario", "ip", "mensaje"):
                raise ValueError(f"Sigma no tiene un campo para «{name}» en los registros de Linux")
            forms = {"resultado": lambda v: SSH[v], "usuario": lambda v: f" {v} from ", "ip": lambda v: f"from {v} ", "mensaje": lambda v: v.strip("*")}
            keywords.append([forms[name](str(v)) for v in values])
            continue
        if name == "resultado" and kind == "windows":
            continue        # lo dice el EventID, más abajo
        if name not in names:
            raise ValueError(f"Sigma no tiene un campo para «{name}» en esa fuente")
        for sign, suffix in ((">=", "|gte"), ("<=", "|lte"), ("", "")):
            chosen = [v for v in values if (str(v)[:2] == sign if sign else str(v)[:2] not in (">=", "<="))] if name in NUMBERS else values if not sign else []
            if chosen and len(chosen) != len(values):
                raise ValueError(f"Sigma no mezcla valores y límites en «{name}»")
            if chosen:
                detection.append((names[name] + suffix, [int(v[2:]) if sign else int(v) if name == "evento" and str(v).isdigit() else v for v in chosen]))
    if kind == "windows" and "resultado" in rule.match:
        # En Windows el resultado sale del EventID (blue_ingest): solo lo tienen estos dos
        wanted, events = rule.match["resultado"], rule.match.get("evento", "*")
        wanted, events = (v if isinstance(v, list) else [v] for v in (wanted, events))
        ids = [number for word, number in (("failure", 4625), ("success", 4624))
               if any(fnmatch.fnmatchcase(word, str(w)) for w in wanted) and any(fnmatch.fnmatchcase(str(number), str(e)) for e in events)]
        if not ids:
            raise ValueError("ese evento nunca tiene ese resultado en Windows: la regla no puede saltar")
        detection = [d for d in detection if d[0] != "EventID"] + [("EventID", ids)]
    if not detection and not keywords:
        raise ValueError("para exportarla, la regla tiene que buscar algo más que la fuente")

    ident = lambda part: str(uuid.uuid5(uuid.NAMESPACE_URL, f"urb-tools/{rule.name}/{rule.version}/{part}"))
    many, today = rule.kind == "muchas", dt.date.today().isoformat()
    lines = [f"title: {scalar(rule.title or rule.name)}", f"id: {ident('base')}"] + ([f"name: {rule.name.replace('-', '_')}"] if many else [])
    lines += ["status: experimental", f"description: {scalar(f'Regla {rule.name}, versión {rule.version}, exportada de URB-Tools.')}", f"date: {today}"]
    tags = [f"tags:\n    - attack.{rule.mitre.lower()}"] if rule.mitre else []
    lines += tags + ["logsource:"] + [f"    {k}: {v}" for k, v in log.items()] + ["detection:"]
    if keywords:
        for number, options in enumerate(keywords, 1):
            lines += [f"    palabras{number}:"] + [f"        - {scalar(v)}" for v in options]
        lines.append("    condition: " + " and ".join(f"palabras{n}" for n in range(1, len(keywords) + 1)))
    else:
        lines.append("    selection:")
        for name, values in detection:
            lines += [f"        {name}: {scalar(values[0])}"] if len(values) == 1 else [f"        {name}:"] + [f"            - {scalar(v)}" for v in values]
        lines.append("    condition: selection")
    lines += [f"level: {'low' if many else 'medium'}"]
    if many:
        group = names.get(rule.group)
        if not group:
            group = {"ip": "src_ip", "usuario": "user", "equipo": "host"}.get(rule.group)
            if kind != "linux" or not group:
                raise ValueError(f"Sigma no tiene un campo para agrupar por «{rule.group}» en esa fuente")
            notes.append(f"el registro de Linux es texto: tu SIEM tiene que sacar el campo {group} para poder agrupar")
        unit = next((f"{rule.seconds // size}{letter}" for size, letter in ((86400, "d"), (3600, "h"), (60, "m")) if rule.seconds % size == 0), f"{rule.seconds}s")
        lines += ["---", f"title: {scalar((rule.title or rule.name) + ' (repetido)')}", f"id: {ident('muchas')}", "status: experimental", f"date: {today}"] + tags
        lines += ["correlation:", "    type: event_count", "    rules:", f"        - {rule.name.replace('-', '_')}", "    group-by:", f"        - {group}",
                  f"    timespan: {unit}", "    condition:", f"        gte: {rule.count}", "level: medium"]
        notes.append("las reglas de «muchas veces» usan correlaciones de Sigma, y no todos los conversores las admiten")
    return "\n".join(lines) + "\n", notes


def write(path, body):
    """Archivo nuevo: nunca pisa otro."""
    try:
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as out:
            out.write(body)
    except FileExistsError:
        raise ValueError(f"ya existe {path}: elige otro nombre") from None
