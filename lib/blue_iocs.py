#!/usr/bin/env python3
"""Listas de IP y dominios de la persona. No se consulta ningún servicio."""
import csv
import hashlib
import ipaddress
import re
from pathlib import Path

from blue_store import clean, now

MAX_BYTES = 32 * 1024 * 1024
DOMAIN = re.compile(r"(?:[a-z0-9_](?:[a-z0-9_-]{0,61}[a-z0-9_])?\.)+[a-z][a-z0-9-]{1,62}")


def classify(cell):
    """IP, red o dominio de una celda; admite URL y direcciones «desarmadas»."""
    text = cell.strip().strip("\"'").lower().replace("[.]", ".").replace("(.)", ".").replace("[:]", ":")
    text = re.sub(r"^h(?:tt|xx)ps?://", "", text)
    if "/" in text:
        try:
            network = ipaddress.ip_network(text, strict=False)
            return ("net", str(network)) if network.num_addresses > 1 else ("ip", str(network[0]))
        except ValueError:
            text = text.split("/", 1)[0]
    try:
        return "ip", str(ipaddress.ip_address(text.strip("[]")))
    except ValueError:
        pass
    text = re.sub(r":\d+$", "", text).rstrip(".").removeprefix("*.")
    try:
        return "ip", str(ipaddress.ip_address(text))
    except ValueError:
        pass
    try:
        text = text.encode("idna").decode() if not text.isascii() else text
    except UnicodeError:
        return None
    return ("domain", text) if len(text) <= 253 and DOMAIN.fullmatch(text) else None


def read_list(data):
    """(entradas, líneas descartadas). La nota es el resto de la línea."""
    entries, rejected = {}, 0
    text = data.decode("utf-8-sig", errors="replace")
    sample = next((l for l in text.splitlines() if l.strip() and not l.lstrip().startswith("#")), "")
    separator = max(",;\t", key=sample.count)
    for row in csv.reader((l for l in text.splitlines() if l.strip() and not l.lstrip().startswith("#")), delimiter=separator):
        found = next(((i, hit) for i, cell in enumerate(row) if (hit := classify(cell.split(" #", 1)[0]))), None)
        if not found:
            rejected += 1
            continue
        index, (kind, value) = found
        note = " · ".join(clean(c) for i, c in enumerate(row) if i != index and c.strip())
        entries.setdefault(value, (kind, note[:200]))
    return entries, rejected


def add(db, filename):
    source = Path(filename)
    if not source.is_file() or source.stat().st_size > MAX_BYTES:
        raise ValueError("the list must be a regular file of up to 32 MiB")
    data = source.read_bytes()
    entries, rejected = read_list(data)
    if not entries:
        raise ValueError("no IP addresses, networks or domains found in the list")
    sha = hashlib.sha256(data).hexdigest()
    with db:
        if db.execute("SELECT 1 FROM ioc_lists WHERE sha256=?", (sha,)).fetchone():
            return None, len(entries), rejected
        ident = db.execute("INSERT INTO ioc_lists(sha256,filename,imported_at,entries,rejected) VALUES(?,?,?,?,?)",
                           (sha, clean(source.name), now(), len(entries), rejected)).lastrowid
        db.executemany("INSERT INTO iocs VALUES(?,?,?,?)", ((ident, k, v, n) for v, (k, n) in entries.items()))
    return ident, len(entries), rejected


class Watch:
    """Busca una IP o un dominio en las listas del workspace."""

    def __init__(self, db):
        self.exact, self.nets = {}, []
        for kind, value, note, name, date in db.execute(
                "SELECT i.kind,i.value,i.note,l.filename,l.imported_at FROM iocs i JOIN ioc_lists l ON l.id=i.list_id ORDER BY l.id,i.value"):
            origin = f"está en {name}, importada el {date[8:10]}/{date[5:7]}/{date[:4]}" + (f" ({note})" if note else "")
            if kind == "net":
                self.nets.append((ipaddress.ip_network(value), origin))
            else:
                self.exact.setdefault(value, origin)
        self.cache = {}

    def find(self, value):
        """Motivo por el que está en tu lista, o cadena vacía."""
        if not value or not (self.exact or self.nets):
            return ""
        if value not in self.cache:
            self.cache[value] = self._find(value.lower().rstrip("."))
        return self.cache[value]

    def _find(self, value):
        if value in self.exact:
            return f"{value} {self.exact[value]}"
        try:
            address = ipaddress.ip_address(value)
        except ValueError:
            # Un subdominio de algo listado también cuenta, y se dice cuál
            parts = value.split(".")
            for index in range(1, len(parts) - 1):
                parent = ".".join(parts[index:])
                if parent in self.exact:
                    return f"{value} es de {parent}, que {self.exact[parent]}"
            return ""
        for network, origin in self.nets:
            if network.version == address.version and address in network:
                return f"{value} es de {network}, que {origin}"
        return ""
