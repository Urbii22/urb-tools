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
        mark.setdefault("log", []).append(
            {"at": int(time.time()), "result": result, "text": clean(text, 1000), "access": clean(access, 80)})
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
