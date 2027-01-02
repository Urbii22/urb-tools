"""urb red flags: busca flags de CTF en los ficheros de un laboratorio.

Solo lee. No sigue enlaces, no sale del laboratorio y enseña cada flag una vez,
con los ficheros donde está. Lo que lee es texto de la víctima: sale sin controles.
"""
import os
import re
import sys
from pathlib import Path

from nmap_services import clean

USUAL = ("FLAG", "THM", "HTB")
LARGEST = 200 * 1024 * 1024
CHUNK, OVERLAP = 4 * 1024 * 1024, 1024
MOST = 200


def pattern(names):
    # «FLAG{…}» y también «FLAG:{…}», como la escriben algunas máquinas
    return re.compile(rb"(?<![A-Za-z0-9])(?:" + b"|".join(re.escape(n.encode()) for n in names) + rb")\s{0,2}:?\s{0,2}\{[^{}\r\n]{1,200}\}", re.I)


def files(lab):
    for folder, inside, names in os.walk(lab, followlinks=False):
        inside[:] = sorted(d for d in inside if not d.startswith("."))
        for name in sorted(names):
            path = Path(folder, name)
            if not name.startswith(".") and path.is_file() and not path.is_symlink():
                yield path


def scan(path, wanted):
    """(flag, línea) de un fichero, por trozos para no cargar una captura entera."""
    line, tail, seen = 1, b"", set()
    with open(path, "rb") as data:
        while chunk := data.read(CHUNK):
            text = tail + chunk
            for match in wanted.finditer(text):
                flag = match[0].decode("utf-8", "replace")
                if flag not in seen:
                    seen.add(flag)
                    yield flag, line + text.count(b"\n", 0, match.start())
            keep = text[-OVERLAP:] if len(text) > OVERLAP else text
            line += text.count(b"\n", 0, len(text) - len(keep))
            tail = keep


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    lab, names = Path(sys.argv[1]), [n.rstrip("{}") for n in sys.argv[2:]] or list(USUAL)
    found, skipped = {}, 0
    wanted = pattern(names)
    for path in files(lab):
        try:
            if path.stat().st_size > LARGEST:
                skipped += 1
                continue
            for flag, line in scan(path, wanted):
                if len(found) < MOST or flag in found:
                    found.setdefault(flag, []).append(f"{path.relative_to(lab)}:{line}")
        except OSError:
            skipped += 1
    for flag, places in found.items():
        print(f"  {clean(flag)}")
        print(f"      {', '.join(clean(p) for p in places[:3])}" + (f" y {len(places) - 3} más" if len(places) > 3 else ""))
    if not found:
        print(f"  Ninguna flag de {', '.join(n + '{}' for n in names)} en los ficheros del laboratorio.")
    if skipped:
        print(f"  Sin mirar: {skipped}, por tamaño o permisos.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
