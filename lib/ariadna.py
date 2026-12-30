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
