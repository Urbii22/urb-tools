#!/usr/bin/env python3
"""ARIADNA: mapa de una auditoría.

El mapa se deduce cada vez de lo que ya guarda el laboratorio (nmap, recon web
y hallazgos). En <lab>/ariadna/campaign.json solo se escribe lo que añade la
persona: alcance, pasos, resultados y caminos descartados. No usa la red.
"""
import argparse
import datetime
import fcntl
import ipaddress
import json
import os
import re
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

VERSION = 1
FOLD = 10          # una rama con más hijos se pliega
RESULTS = {"funciona": "ok", "falla": "no", "pendiente": "open"}
WORDS = {"ok": "funcionó", "no": "no funcionó", "open": "sin probar"}
FINDING = {"confirmed": "ok", "discarded": "no", "checked": "no", "completed": "no", "done": "no"}
OPEN_STATES = ("open", "open|filtered")


class Problem(Exception):
    """Error que se enseña tal cual a la persona."""


def clean(value, limit=300):
    """Una línea sin controles de terminal ni marcas que cambien el orden del texto."""
    text = "".join(c if c.isprintable() else " " for c in str(value))
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[:limit - 1] + "…"


def when(epoch):
    return time.strftime("%d/%m/%Y %H:%M", time.localtime(epoch)) if epoch else "sin fecha"


# --- Alcance ----------------------------------------------------------------------
def valid_rule(rule):
    try:
        ipaddress.ip_network(rule, strict=False)
        return True
    except ValueError:
        pass
    if re.fullmatch(r"(?:\d{1,3}(?:-\d{1,3})?\.){3}\d{1,3}(?:-\d{1,3})?", rule):
        return all(int(n) <= 255 for n in re.findall(r"\d+", rule))
    return len(rule) <= 253 and re.search(r"[a-z]", rule) is not None and re.fullmatch(
        r"(?:\*\.)?[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)*", rule) is not None


def rule_matches(rule, host):
    host, rule = host.lower().rstrip("."), rule.lower()
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return host.endswith(rule[1:]) if rule.startswith("*.") else host == rule
    try:
        return address in ipaddress.ip_network(rule, strict=False)
    except ValueError:
        pass
    parts = rule.split(".")
    if address.version != 4 or len(parts) != 4 or not re.fullmatch(r"[\d.-]+", rule):
        return False
    for octet, part in zip(str(address).split("."), parts):
        low, _, high = part.partition("-")
        if not low or not int(low) <= int(octet) <= int(high or low):
            return False
    return True


def in_scope(scope, *names):
    return any(rule_matches(rule, name) for rule in scope["allow"] for name in names if name)


def covers(scope, target):
    """¿Está entero dentro del alcance? Vale una IP, una red, un rango o un dominio."""
    ends = [target]
    if re.fullmatch(r"[\d.-]+", target) and "-" in target:
        parts = [part.partition("-") for part in target.split(".")]
        ends = [".".join(low for low, _, _ in parts), ".".join(high or low for low, _, high in parts)]
    elif "/" in target:
        try:
            network = ipaddress.ip_network(target, strict=False)
            ends = [str(network[0]), str(network[-1])]
        except ValueError:
            pass
    return any(all(rule_matches(rule, end) for end in ends) for rule in scope["allow"])


def expired(scope):
    return bool(scope["until"]) and scope["until"] < datetime.date.today().isoformat()


def metadata(lab):
    found = {}
    for line in (lab / ".urb-lab").read_text("utf-8", errors="replace").splitlines():
        key, separator, value = line.partition("=")
        if separator:
            found.setdefault(key, value.strip())
    return found


# --- Lo que escribe la persona --------------------------------------------------------
class Campaign:
    def __init__(self, lab):
        self.lab = lab
        self.path = lab / "ariadna" / "campaign.json"
        self.exists = self.path.is_file()
        self.data = {"version": VERSION, "scope": None, "next": 1, "steps": [], "marks": {}, "seen": []}
        if self.exists:
            try:
                data = json.loads(self.path.read_text("utf-8"))
                valid = isinstance(data, dict) and all(
                    isinstance(data.get(k), t) for k, t in (("steps", list), ("marks", dict), ("seen", list), ("next", int)))
            except (OSError, ValueError):
                valid = False
            if not valid:
                raise Problem(f"El mapa está dañado y no se ha tocado: {self.path}")
            if data.get("version") != VERSION:
                raise Problem("El mapa es de otra versión de URB-Tools. Actualiza antes de abrirlo.")
            self.data = data
        self.target = metadata(lab).get("target", "")

    @property
    def scope(self):
        # Sin apuntar nada, lo único permitido es el objetivo del laboratorio
        return self.data["scope"] or {"allow": [self.target] if self.target else [], "by": "", "until": ""}

    def save(self):
        fd, temporary = tempfile.mkstemp(prefix=".campaign-", dir=self.path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as output:
                json.dump(self.data, output, ensure_ascii=False, indent=1)
                output.flush()
                os.fsync(output.fileno())
            os.replace(temporary, self.path)
        except BaseException:
            os.unlink(temporary)
            raise

    def log(self, node, result, text, access=""):
        mark = self.data["marks"].setdefault(node, {})
        order = 1 + sum(len(m.get("log", [])) for m in self.data["marks"].values())
        mark.setdefault("log", []).append(
            {"order": order, "at": int(time.time()), "result": result, "text": clean(text, 1000), "access": clean(access, 80)})
        mark.pop("discard", None)


class locked:
    """Bloquea el mapa mientras se lee, cambia y escribe."""

    def __init__(self, lab):
        self.lab = lab

    def __enter__(self):
        folder = self.lab / "ariadna"
        folder.mkdir(mode=0o700, exist_ok=True)
        self.handle = open(folder / ".lock", "w")
        fcntl.flock(self.handle, fcntl.LOCK_EX)
        return Campaign(self.lab)

    def __exit__(self, *_):
        self.handle.close()


# --- Fuentes --------------------------------------------------------------------------
def coverage(path):
    """Puertos que nmap dijo que iba a mirar: {protocolo: [(desde, hasta)]}."""
    found = {}
    try:
        for _, element in ET.iterparse(path, events=("start",)):
            if element.tag == "scaninfo":
                spans = found.setdefault(element.get("protocol", ""), [])
                for part in element.get("services", "").split(","):
                    low, _, high = part.partition("-")
                    if low.isdigit() and (high or low).isdigit():
                        spans.append((int(low), int(high or low)))
            elif element.tag in ("host", "runstats"):
                break
    except (ET.ParseError, OSError):
        pass
    return found


def all_up(path):
    """Con --open, nmap omite un equipo sin puertos abiertos, pero lo cuenta."""
    try:
        with open(path, "rb") as source:
            source.seek(max(0, path.stat().st_size - 4096))
            tail = source.read()
    except OSError:
        return False
    return re.search(rb'<hosts up="([1-9]\d*)" down="0" total="\1"', tail) is not None


def read_nmap(lab):
    scans, hosts, services = {}, {}, []
    index = lab / "scans" / ".index"
    if index.is_file():
        for line in index.read_text("utf-8", errors="replace").splitlines():
            match = re.fullmatch(r"(S-\d{1,6})\|([A-Za-z0-9][A-Za-z0-9._:,+-]{0,200})\|(\d{1,12})", line)
            if match:
                scans[match[1]] = {"base": match[2], "epoch": int(match[3]), "quality": "", "hosts": set()}
    cache = lab / "scans" / ".services"
    if cache.is_file():
        for line in cache.read_text("utf-8", errors="replace").splitlines():
            field = line.split("\t")
            if field[0] == "#scan" and len(field) >= 3 and field[1] in scans:
                scans[field[1]]["quality"] = field[2]
            elif field[0] == "#host" and len(field) >= 3 and field[1] in scans:
                scans[field[1]]["hosts"].add(field[2])
                hosts.setdefault(field[2], field[1])
            elif field[0] == "svc" and len(field) >= 16:
                services.append(dict(zip(("host", "proto", "port", "state", "service", "product", "version", "extra",
                                          "hostname", "last", "last_epoch", "quality", "first", "first_epoch",
                                          "history"), field[1:])))
    return scans, hosts, services


def read_web(lab):
    runs = []
    for path in sorted((lab / "scans" / "web").glob("W-*.json")):
        try:
            run = json.loads(path.read_text("utf-8"))
            if run["version"] != 1 or not re.fullmatch(r"W-\d{3,6}", run["id"]):
                continue
            int(run["port"]), int(run["started"]), run["host"] + run["status"]
            for page in run["pages"]:
                page["path"] + "".join(page["params"])
        except (OSError, ValueError, KeyError, TypeError):
            continue
        runs.append(run)
    return sorted(runs, key=lambda r: (r["started"], r["id"]))


def read_findings(lab):
    found = []
    for path in sorted((lab / "findings").glob("F-*.finding")):
        fields = {}
        try:
            for line in path.read_text("utf-8", errors="replace").splitlines():
                key, separator, value = line.partition("=")
                if separator:
                    fields.setdefault(key, []).append(value)
        except OSError:
            continue
        if re.fullmatch(r"F-\d{1,6}", path.stem):
            found.append((path.stem, fields))
    return found


# --- Mapa -----------------------------------------------------------------------------
class Node:
    def __init__(self, ident, parent, kind, label, note="", origin="", state="open", opened=0, host="", why=""):
        self.id, self.parent, self.kind, self.label, self.note = ident, parent, kind, label, note
        self.origin, self.state, self.opened, self.host, self.why = origin, state, opened, host, why
        self.children, self.details = [], []
        self.gone = self.out = self.new = False
        self.discard = ""
        self.log = []


def page_id(port_id, page):
    return port_id + page["path"] + ("?" + "&".join(page["params"]) if page["params"] else "")


def build(lab, campaign=None):
    campaign = campaign or Campaign(lab)
    scope, marks = campaign.scope, campaign.data["marks"]
    scans, seen_hosts, services = read_nmap(lab)
    nodes, roots = {}, []

    def add(node):
        nodes[node.id] = node
        parent = nodes.get(node.parent)
        (parent.children if parent else roots).append(node)
        return node

    def host_node(host, origin, hostname=""):
        if host not in nodes:
            node = add(Node(host, "", "host", clean(host, 80), origin=origin, state="ok", host=host))
            node.out = not in_scope(scope, host, hostname)
        node = nodes[host]
        if hostname and hostname != host and not node.note:
            node.note = clean(hostname, 80)
        return node

    names = {s["host"]: s["hostname"] for s in services if s["hostname"]}
    for host, sid in seen_hosts.items():
        host_node(host, sid, names.get(host, ""))
    from nmap_services import scripts as read_scripts
    said, cache = {}, lab / "scans" / ".services"
    for row, lines in read_scripts(cache) if cache.is_file() else ():
        said.setdefault((row["host"], row["port"], row["proto"]), []).append((row, lines))
    covered = {}
    order = sorted(scans, key=lambda s: (scans[s]["epoch"], int(s[2:])))
    for service in services:
        history = [h.split(":", 1) for h in service["history"].split()]
        if not any(state in OPEN_STATES for _, state in history):
            continue
        parent = host_node(service["host"], service["first"], service["hostname"])
        version = " ".join(filter(None, (service["product"], service["version"], service["extra"])))
        node = add(Node(f"{service['host']}:{service['port']}/{service['proto']}", parent.id, "port",
                        f"{service['port']}/{service['proto']} {clean(service['service'], 30) or '¿?'}",
                        clean(version, 120), service["last"], opened=int(service["first_epoch"] or 0), host=parent.id))
        node.port, node.proto = service["port"], service["proto"]
        node.details.append("Visto en: " + ", ".join(f"{sid} ({state})" for sid, state in history))
        for row, lines in said.get((service["host"], service["port"], service["proto"]), ()):
            node.details.append(f"{clean(row['script'], 60)} ({row['scan']}):")
            node.details += ["  " + clean(line, 200) for line in lines[:12]] + (["  …"] if len(lines) > 12 else [])
        if service["state"] not in OPEN_STATES:
            node.gone, node.why = True, f"{service['state']} en {service['last']}"
        elif service["last"] in order:
            # Solo se da por desaparecido si otro escaneo completo volvió a mirarlo
            for sid in order[order.index(service["last"]) + 1:]:
                scan = scans[sid]
                xml = lab / "scans" / (scan["base"] + ".xml")
                alone = scan["base"].startswith(service["host"] + "_") or \
                    service["hostname"] and scan["base"].startswith(service["hostname"] + "_")
                if scan["quality"] != "ok" or not (service["host"] in scan["hosts"] or alone and all_up(xml)):
                    continue
                if sid not in covered:
                    covered[sid] = coverage(xml)
                if any(a <= int(service["port"]) <= b for a, b in covered[sid].get(service["proto"], [])):
                    node.gone, node.why = True, f"ya no aparece en {sid}"

    latest = {}
    for run in read_web(lab):
        latest[(run["host"], str(run["port"]))] = run["id"]
    for run in read_web(lab):
        parent = host_node(clean(run["host"], 80), run["id"])
        ident = f"{run['host']}:{run['port']}/tcp"
        port = nodes.get(ident)
        if port is None:
            port = add(Node(ident, parent.id, "port", f"{run['port']}/tcp http", origin=run["id"],
                            opened=run["started"], host=parent.id))
            port.port, port.proto = str(run["port"]), "tcp"
        if run["status"] == "error":
            port.details.append(f"{run['id']}: {clean(run.get('error', ''))}")
            continue
        current = latest[(run["host"], str(run["port"]))] == run["id"]
        port.state = "ok"
        if current:
            port.note = " · ".join(filter(None, [port.note] + [clean(t, 60) for t in run.get("tech", [])[:4]]))
            port.origin = " ".join(filter(None, (port.origin, run["id"]))) if port.origin != run["id"] else run["id"]
            if run.get("title"):
                port.details.append("Título: " + clean(run["title"]))
            port.details.append(f"{run['id']}: {len(run['pages'])} páginas, {clean(run['status'])}, {when(run['started'])}")
            for name in run.get("names", [])[:10]:
                name = clean(name, 120)
                other = add(Node(f"{ident}>{name}", ident, "name", name, "otro sitio enlazado", run["id"],
                                 opened=run["started"], host=parent.id))
                bare = name.rsplit(":", 1)[0] if re.search(r":\d+$", name) else name
                other.out, other.state = not in_scope(scope, bare.strip("[]")), "ok"
        for page in run["pages"]:
            page_key = page_id(ident, page)
            forms, notes = page.get("forms", []), []
            if forms:
                notes.append("formulario" if len(forms) == 1 else f"{len(forms)} formularios")
            if page["params"]:
                notes.append("parámetros")
            denied = page.get("code") in (401, 403)
            if denied:
                notes.append(f"pide permiso ({page['code']})")
            if not page.get("visited"):
                notes.append("sin visitar")
            if page_key in nodes:
                node = nodes[page_key]
                node.children, node.details = [], []
            else:
                node = add(Node(page_key, ident, "page", page_key[len(ident):], opened=run["started"], host=parent.id))
            node.note, node.origin = ", ".join(notes), run["id"]
            node.denied = denied
            # Una página sin entradas solo informa: no es un camino por probar
            node.state = "open" if notes else "ok"
            if page.get("title"):
                node.details.append("Título: " + clean(page["title"]))
            for form in forms:
                node.details.append(clean(f"Formulario {form.get('method', 'GET')} → {form.get('action', '')}: "
                                          + ", ".join(form.get("fields", []))))
            node.run = run["id"]
    complete = {r["id"] for r in read_web(lab) if r["status"] == "completo"}
    for node in nodes.values():
        if node.kind == "page":
            newest = latest[(nodes[node.parent].parent, nodes[node.parent].port)]
            if newest != node.run and newest in complete:
                node.gone, node.why = True, f"ya no aparece en {newest}"

    # Pasos a mano, en el orden en que se apuntaron
    for step in campaign.data["steps"]:
        parent = nodes.get(step["parent"])
        node = add(Node(step["id"], step["parent"] if parent else "", "step", clean(step["text"], 200),
                        origin="a mano", host=parent.host if parent else ""))
        if step["parent"] and not parent:
            node.details.append("Colgaba de " + clean(step["parent"]) + ", que ya no está en el mapa.")
    by_step = {s["finding"]: s["id"] for s in campaign.data["steps"] if s.get("finding")}
    for ident, fields in read_findings(lab):
        links = fields.get("service_link", [])
        parent = by_step.get(ident) or next((k for k in links if k in nodes), "")
        status = fields.get("status", [""])[0]
        title = clean(fields.get("title", [""])[0], 120)
        node = add(Node(ident, parent, "finding", f"{ident} {title or 'fichero dañado'}", clean(status, 30), "hallazgo",
                        FINDING.get(status, "open"), host=nodes[parent].host if parent else ""))
        created = fields.get("created", [""])[0]
        try:
            node.opened = int(time.mktime(time.strptime(created, "%Y-%m-%d %H:%M:%S")))
        except (ValueError, OverflowError):
            pass
        if not parent:
            node.note += ", sin situar"
        node.evidence = fields.get("evidence", [])
        node.details.append(f"Evidencias: {len(node.evidence)}" if node.evidence else "Sin ninguna evidencia adjunta.")

    # Resultados apuntados y accesos conseguidos
    access = []
    for ident, mark in marks.items():
        for entry in mark.get("log", []):
            if entry["result"] == "ok" and entry.get("access"):
                access.append((entry.get("order", 0), entry["at"], ident, entry["access"], nodes[ident].host if ident in nodes else ""))
    access.sort()
    seen = set(campaign.data["seen"])
    for node in nodes.values():
        parent = nodes.get(node.parent)
        node.out = node.out or bool(parent and parent.out)
        node.gone = node.gone or bool(parent and parent.gone)
        node.new = node.id not in seen and node.kind in ("host", "port", "page", "name")
        mark = marks.get(node.id, {})
        node.log = mark.get("log", [])
        last = 0
        if node.log:
            node.state, last = node.log[-1]["result"], node.log[-1]["at"]
            node.opened = last
            if node.log[-1]["text"] and node.kind != "step":
                node.note = node.log[-1]["text"]
        if mark.get("discard"):
            node.discard = mark["discard"]["reason"]
        # Regla fija: lo que falló o pedía permiso vuelve si después hubo un acceso
        blocked = node.state == "no" and node.log or not node.log and getattr(node, "denied", False)
        if blocked and node.kind != "finding":
            for order, at, source, text, host in reversed(access):
                # Con un resultado apuntado manda el orden; una página vista solo tiene hora
                later = order > node.log[-1].get("order", 0) if node.log else at >= node.opened
                if source != node.id and later and host in ("", node.host):
                    node.state, node.opened = "open", at
                    node.why = f"repetir: ahora tienes acceso ({text}, {source if source.startswith('P-') else 'anotado'})"
                    break
    for node in nodes.values():
        node.children.sort(key=lambda c: c.kind == "name")      # otros sitios, al final
        # Sin nada apuntado encima, cuenta lo que ya se ha hecho dentro
        tried = [c.state for c in node.children if c.kind in ("step", "finding") and not c.discard]
        if node.state == "open" and not node.log and tried and "open" not in tried:
            node.state = "ok" if "ok" in tried else "no"
    return campaign, nodes, roots


def dead(node, nodes):
    """Ni él ni nada por encima cuenta como camino."""
    while node:
        if node.discard or node.gone or node.out:
            return True
        node = nodes.get(node.parent)
    return False


def paths(nodes):
    """Caminos abiertos: primero lo que se acaba de abrir."""
    found = [n for n in nodes.values() if n.state == "open" and not dead(n, nodes)
             and not any(c.kind in ("step", "finding") and not c.discard for c in n.children)]
    position = {ident: i for i, ident in enumerate(nodes)}
    return sorted(found, key=lambda n: (-n.opened, position[n.id]))


def resolve(ref, nodes, campaign):
    """Admite 80, 80/udp, 80/login, /login, un equipo, P-1 o F-3."""
    ref = ref.strip()
    match = re.fullmatch(r"([PFpf])-(\d{1,6})", ref)
    if match:
        ident = f"{match[1].upper()}-{int(match[2]):03d}"
        if ident[0] == "F":
            for step in campaign.data["steps"]:
                if step.get("finding") == ident:
                    return nodes[step["id"]]
        if ident in nodes:
            return nodes[ident]
        raise Problem(f"{ident} no está en el mapa de este laboratorio.")
    if ref in nodes:
        return nodes[ref]
    hits = []
    for node in nodes.values():
        if node.kind == "port" and ref in (node.port, f"{node.port}/{node.proto}", f"{node.host}:{node.port}"):
            hits.append(node)
        elif node.kind == "page":
            port = nodes[node.parent]
            for path in {node.label, node.label.split("?")[0]}:
                if ref in (path, port.port + path, f"{port.host}:{port.port}{path}"):
                    hits.append(node)
        elif node.kind == "host" and node.note and ref == node.note:
            hits.append(node)
    exact = [n for n in hits if n.kind == "page" and "?" not in n.label]
    if len(hits) > 1 and len(exact) == 1:
        hits = exact
    if len(hits) == 1:
        return hits[0]
    if hits:
        raise Problem("Hay varios: " + ", ".join(clean(n.id, 80) for n in hits[:6]) + ". Escribe uno entero.")
    raise Problem(f"No encuentro «{clean(ref, 60)}» en el mapa. Mira los nombres con: urb ariadna --texto")


# --- Salidas --------------------------------------------------------------------------
def summary(campaign, nodes):
    count = len(paths(nodes))
    text = "1 camino abierto" if count == 1 else f"{count} caminos abiertos"
    discarded = sum(1 for n in nodes.values() if n.discard)
    return text + (f", {discarded} descartado{'s' if discarded > 1 else ''}" if discarded else "")


def notice(campaign):
    if not campaign.data["scope"]:
        return "Alcance sin apuntar: solo cuenta el objetivo del laboratorio."
    if expired(campaign.scope):
        return f"El permiso terminó el {campaign.scope['until']}. Revisa el alcance antes de seguir."
    return ""


def describe(node):
    """Lo que acompaña al nombre: el motivo manda sobre los datos."""
    if node.discard:
        return "descartado: " + node.discard
    return ", ".join(filter(None, (node.why, node.note)))


def tags(node):
    return [t for t, on in (("fuera de alcance", node.out), ("nuevo", node.new)) if on]


def tree(roots, ascii_only=False, everything=False, toggled=(), fold=True):
    """Filas del mapa: (nodo, ramas, plegados)."""
    tee, bar, end = ("|- ", "|  ", "`- ") if ascii_only else ("├─ ", "│  ", "└─ ")
    rows = []

    def walk(items, prefix, top):
        items = [n for n in items if everything or not n.discard]
        for i, node in enumerate(items):
            last = i == len(items) - 1
            children = [c for c in node.children if everything or not c.discard]
            closed = fold and bool(children) and (len(children) > FOLD) != (node.id in toggled)
            rows.append((node, "" if top else prefix + (end if last else tee), len(children) if closed else 0))
            if not closed:
                walk(node.children, "" if top else prefix + ("   " if last else bar), False)

    walk(roots, "", True)
    return rows


GLYPHS = {"ok": "●", "no": "○", "open": "◌"}
ASCII = {"ok": "*", "no": "x", "open": "o"}


def color(node):
    if node.discard or node.gone or node.out:
        return "dim"
    return node.state


def traced(args, nodes):
    """Con --trace, añade a cada paso si dejó rastro en BLUE y devuelve el resumen."""
    if not args.trace:
        return ""
    import ariadna_trace
    found, text = ariadna_trace.traces(args.lab, nodes)
    for ident, (_, what) in found.items():
        nodes[ident].note = ", ".join(filter(None, (what, nodes[ident].note)))
    return text


def cmd_rows(args):
    campaign, nodes, roots = build(args.lab)
    glyphs = ASCII if args.ascii else GLYPHS
    rows = [(n, "", 0) for n in paths(nodes)] if args.paths else tree(roots, args.ascii, args.all, set(args.toggle))
    print(summary(campaign, nodes))
    print(traced(args, nodes) or notice(campaign))
    for node, prefix, folded in rows:
        label = node.label
        if args.paths and node.kind == "page":
            label = nodes[node.parent].label.split("/")[0] + label
        if folded:
            kinds = {c.kind for c in node.children}
            label += f"  {folded} {'páginas' if kinds == {'page'} else 'elementos'} {'>' if args.ascii else '▸'}"
        print("\x1f".join((node.id, node.kind, color(node), prefix, glyphs[node.state], label,
                           describe(node), " ".join([node.origin] + tags(node)), str(folded))))


def cmd_text(args):
    campaign, nodes, roots = build(args.lab)
    glyphs = ASCII if args.ascii else GLYPHS
    print(f"ARIADNA · {clean(metadata(args.lab).get('name', args.lab.name), 60)} · {summary(campaign, nodes)}")
    about = traced(args, nodes) or notice(campaign)
    if about:
        print(about)
    print()
    if args.paths:
        for node in paths(nodes):
            where = node.id if node.kind in ("port", "page") else f"{node.id} {node.label}" if node.kind == "step" else node.label
            print(f"{glyphs['open']} {where}" + (f"  {describe(node)}" if describe(node) else ""))
        if not paths(nodes):
            print("No queda ningún camino abierto.")
        return
    rows = tree(roots, args.ascii, args.all, fold=False)
    for node, prefix, _ in rows:
        label = f"{node.id} {node.label}" if node.kind == "step" else node.label
        extra = "  ".join(filter(None, (describe(node), f"[{' · '.join([node.origin] + tags(node))}]")))
        print(f"{prefix}{glyphs[node.state]} {label}  {extra}")
    if not rows:
        print("El mapa está vacío. Empieza con: urb red recon initial")
    else:
        print(f"\n{glyphs['ok']} funcionó o visto   {glyphs['no']} no funcionó   {glyphs['open']} sin probar")


def cmd_show(args):
    campaign, nodes, _ = build(args.lab)
    node = resolve(args.id, nodes, campaign)
    print(clean(node.id if node.kind != "step" else f"{node.id} {node.label}", 400))
    state = "descartado: " + node.discard if node.discard else "visto" if node.state == "ok" and not node.log \
        and node.kind != "finding" else WORDS[node.state]
    print(f"\nEstado:  {state}")
    print(f"Origen:  {node.origin}")
    for title, value in (("Datos", node.note), ("Aviso", node.why)):
        if value:
            print(f"{title}:   {value}")
    if node.out:
        print("Fuera del alcance: desde aquí no se puede tocar.")
    for line in node.details:
        print(line)
    if node.log:
        print("\nLo que has apuntado:")
        for entry in node.log:
            print(f"  {when(entry['at'])}  {WORDS[entry['result']]}" + (f": {entry['text']}" if entry["text"] else "")
                  + (f"  (acceso: {entry['access']})" if entry["access"] else ""))
    hint = {"finding": f"urb red findings show {node.id}", "port": f"urb red services show {node.id}"}.get(node.kind)
    if hint:
        print(f"\nMás datos: {hint}")
    if node.kind == "port" and "http" in node.label and not node.out and not node.gone:
        print(f"Ver sus páginas: urb red recon web --port {node.port}")


def cmd_find(args):
    campaign, nodes, _ = build(args.lab)
    node = resolve(args.id, nodes, campaign)
    print(node.id)
    while node.parent:           # las ramas que hay que desplegar
        node = nodes[node.parent]
        if len([c for c in node.children if not c.discard]) > FOLD:
            print(node.id)


def touchable(ref, nodes, campaign):
    node = resolve(ref, nodes, campaign)
    if node.out:
        raise Problem("Eso está fuera del alcance: no se puede tocar desde aquí.")
    return node


def need(text, name, limit=1000):
    if not clean(text, limit + 1):
        raise Problem(f"Falta {name}.")
    if len(clean(text, limit + 1)) > limit:
        raise Problem(f"Demasiado largo: {name} admite {limit} caracteres.")
    return clean(text, limit)


def cmd_step(args):
    text = need(args.text, "el texto del paso", 200)
    with locked(args.lab) as campaign:
        _, nodes, _ = build(args.lab, campaign)
        parent = touchable(args.id, nodes, campaign).id if args.id else ""
        finding = ""
        if args.finding:
            match = re.fullmatch(r"[Ff]-(\d{1,6})", args.finding)
            finding = f"F-{int(match[1]):03d}" if match else ""
            if finding not in nodes:
                raise Problem("Ese hallazgo no existe. Míralos con: urb red findings")
            owner = next((s["id"] for s in campaign.data["steps"] if s.get("finding") == finding), "")
            if owner:
                raise Problem(f"{finding} ya salió de {owner}.")
            if parent.startswith("F-"):
                raise Problem("Un paso con hallazgo no puede colgar de otro hallazgo.")
        ident = f"P-{campaign.data['next']:03d}"
        campaign.data["next"] += 1
        campaign.data["steps"].append({"id": ident, "parent": parent, "text": text, "finding": finding})
        campaign.log(ident, RESULTS[args.result], args.note, args.access if args.result == "funciona" else "")
        see(campaign, parent)
        campaign.save()
    print(f"{ident} apuntado: {WORDS[RESULTS[args.result]]}.")


def cmd_mark(args):
    with locked(args.lab) as campaign:
        _, nodes, _ = build(args.lab, campaign)
        node = touchable(args.id, nodes, campaign)
        if node.kind == "finding":
            raise Problem(f"El estado de un hallazgo se cambia con: urb red findings status {node.id} <estado>")
        campaign.log(node.id, RESULTS[args.result], args.note, args.access if args.result == "funciona" else "")
        see(campaign, node.id)
        campaign.save()
    print(f"{clean(node.id, 80)}: {WORDS[RESULTS[args.result]]}.")


def cmd_discard(args):
    reason = need(args.text, "el motivo", 200)
    with locked(args.lab) as campaign:
        _, nodes, _ = build(args.lab, campaign)
        node = touchable(args.id, nodes, campaign)
        if node.kind == "finding":
            raise Problem(f"Un hallazgo se descarta con: urb red findings status {node.id} discarded")
        campaign.data["marks"].setdefault(node.id, {})["discard"] = {"reason": reason, "at": int(time.time())}
        see(campaign, node.id)
        campaign.save()
    print(f"Descartado: {clean(node.id, 80)}. Para volver atrás: urb ariadna recupera {clean(node.id, 80)}")


def cmd_restore(args):
    with locked(args.lab) as campaign:
        _, nodes, _ = build(args.lab, campaign)
        node = resolve(args.id, nodes, campaign)
        if not campaign.data["marks"].get(node.id, {}).pop("discard", None):
            raise Problem("Eso no estaba descartado.")
        campaign.save()
    print(f"Recuperado: {clean(node.id, 80)}")


def see(campaign, *idents):
    known = set(campaign.data["seen"])
    campaign.data["seen"] += [i for i in idents if i and i not in known]


def cmd_seen(args):
    if not (args.lab / "ariadna" / "campaign.json").is_file() and not args.id:
        raise Problem("Todavía no hay mapa que marcar.")
    with locked(args.lab) as campaign:
        _, nodes, _ = build(args.lab, campaign)
        before = len(campaign.data["seen"])
        see(campaign, *([resolve(args.id, nodes, campaign).id] if args.id else nodes))
        if len(campaign.data["seen"]) != before:
            campaign.save()


def cmd_scope(args):
    if args.allow is None and args.by is None and args.until is None:
        campaign = Campaign(args.lab)
        scope = campaign.scope
        print("Permitido:  " + (", ".join(scope["allow"]) or "nada: el laboratorio no tiene objetivo"))
        print("Autoriza:   " + (scope["by"] or "sin apuntar"))
        print("Hasta:      " + (scope["until"] or "sin fecha") + (" (terminado)" if expired(scope) else ""))
        if notice(campaign):
            print(notice(campaign))
        return
    with locked(args.lab) as campaign:
        scope = dict(campaign.scope)
        if args.allow is not None:
            rules = [r.lower() for r in re.split(r"[,\s]+", args.allow) if r]
            wrong = [r for r in rules if not valid_rule(r)]
            if wrong or not rules:
                raise Problem("No es una IP, red o dominio: " + clean(", ".join(wrong) or "(vacío)", 100))
            scope["allow"] = list(dict.fromkeys(rules))[:100]
        if args.by is not None:
            scope["by"] = clean(args.by, 120)
        if args.until is not None:
            if args.until:
                try:
                    datetime.date.fromisoformat(args.until)
                except ValueError:
                    raise Problem("La fecha va como AAAA-MM-DD.") from None
                if not re.fullmatch(r"\d{4}-\d\d-\d\d", args.until):
                    raise Problem("La fecha va como AAAA-MM-DD.")
            scope["until"] = args.until
        if not scope["allow"]:
            raise Problem("Falta qué está permitido: --permitir <IP, red o dominio>")
        campaign.data["scope"] = scope
        campaign.save()
    print("Alcance guardado.")


def markdown(value):
    """Texto ajeno dentro de Markdown: sin enlaces, HTML ni formato."""
    return re.sub(r"([\\`*_\[\]<>|#~])", r"\\\1", clean(value, 600))


def export(lab, level="#"):
    campaign, nodes, roots = build(lab)
    scope = campaign.scope
    out = [f"{level} Mapa de la auditoría: {markdown(metadata(lab).get('name', lab.name))}", "",
           f"- Generado: {when(time.time())}",
           f"- Permitido: {markdown(', '.join(scope['allow']) or 'sin apuntar')}",
           f"- Autoriza: {markdown(scope['by'] or 'sin apuntar')}",
           f"- Hasta: {scope['until'] or 'sin fecha'}", "", f"{level}# Caminos abiertos", ""]
    for node in paths(nodes):
        out.append(f"- {markdown(node.id)}" + (f" {markdown(node.label)}" if node.kind in ("step", "finding") else "")
                   + (f": {markdown(describe(node))}" if describe(node) else ""))
    if not paths(nodes):
        out.append("Ninguno.")
    out += ["", f"{level}# Recorrido", ""]

    def walk(items, depth):
        for node in items:
            word = "descartado" if node.discard else "ya no aparece" if node.gone else "fuera de alcance" if node.out \
                else "visto" if node.state == "ok" and not node.log and node.kind != "finding" else WORDS[node.state]
            label = f"{node.id} {node.label}" if node.kind == "step" else node.label
            out.append("  " * depth + f"- {markdown(label)} — {word}"
                       + (f" — {markdown(describe(node))}" if describe(node) else "") + f" ({node.origin})")
            for entry in node.log:
                text = "; ".join(filter(None, (entry["text"], entry["access"] and "acceso: " + entry["access"])))
                out.append("  " * (depth + 1) + f"- {when(entry['at'])}: {WORDS[entry['result']]}"
                           + (f". {markdown(text)}" if text else ""))
            walk(node.children, depth + 1)

    walk(roots, 0)
    if not roots:
        out.append("Mapa vacío.")
    out += ["", "Un puerto o una página visibles no son una vulnerabilidad. Los resultados son los que apuntó la persona."]
    return "\n".join(out) + "\n"


def cmd_check(args):
    """Avisos antes de escanear --text. Sin alcance apuntado no hay nada que decir."""
    campaign = Campaign(args.lab)
    if not campaign.data["scope"]:
        return
    if not covers(campaign.scope, args.text):
        print(f"{clean(args.text, 100)} está fuera del alcance apuntado. Revísalo con: urb ariadna alcance")
    if expired(campaign.scope):
        print(notice(campaign))


def cmd_export(args):
    content = export(args.lab)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    destination = Path(args.output) if args.output else args.lab / "reports" / f"ariadna-{stamp}.md"
    if not args.output:
        destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(destination, "x", encoding="utf-8") as output:   # nunca sobrescribe
            output.write(content)
    except FileExistsError:
        raise Problem(f"Ya existe y no se ha tocado: {destination}") from None
    print(f"Mapa guardado: {destination}")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("command")
    parser.add_argument("lab", type=Path)
    for name in ("id", "text", "note", "access", "finding", "output"):
        parser.add_argument("--" + name, default="")
    for name in ("allow", "by", "until"):
        parser.add_argument("--" + name)
    parser.add_argument("--result", choices=RESULTS, default="pendiente")
    parser.add_argument("--toggle", action="append", default=[])
    for name in ("ascii", "all", "paths", "trace"):
        parser.add_argument("--" + name, action="store_true")
    args = parser.parse_args()
    try:
        globals()["cmd_" + args.command](args)
    except Problem as problem:
        print(problem, file=sys.stderr)
        return 1
    except OSError as error:
        print(f"No se pudo leer o escribir el mapa: {clean(error)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
