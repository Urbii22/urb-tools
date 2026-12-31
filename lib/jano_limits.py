#!/usr/bin/env python3
"""Los límites de JANO: config/jano.conf y, por encima, los de la persona."""
import ipaddress
import os
import re
from pathlib import Path

from blue_store import clean

DEFAULTS = Path(__file__).resolve().parent.parent / "config" / "jano.conf"
OWN = Path(os.environ.get("XDG_CONFIG_HOME", "~/.config")).expanduser() / "urb-tools" / "jano.conf"


def read_limits():
    limits = {}
    for path in (DEFAULTS, OWN):
        if path is OWN and not path.is_file():
            continue
        for number, line in enumerate(path.read_text("utf-8").splitlines(), 1):
            match = re.fullmatch(r'\s*([A-Z_]+)\s*=\s*"?([^"#]*?)"?\s*(?:#.*)?', line)
            if not match:
                if line.strip() and not line.lstrip().startswith("#"):
                    raise ValueError(f'{path}:{number}: se espera CLAVE="valor"')
                continue
            if path is OWN and match[1] not in limits:
                raise ValueError(f"{path}:{number}: no existe el límite {match[1]}")
            limits[match[1]] = match[2].strip()
    for key, value in limits.items():
        try:
            if key == "INTERNAS":
                [ipaddress.ip_network(n) for n in value.split()]
            elif key.startswith("PUERTOS_") or key == "PERIODICA_IGNORA":
                [int(p) for p in value.split()]
            elif not 0 <= float(value) < 1e12:
                raise ValueError
        except ValueError:
            raise ValueError(f"límite no válido en jano.conf: {key}={clean(value)}") from None
    return limits
