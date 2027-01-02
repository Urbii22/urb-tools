"""Mirar laboratorios de RED y espacios de BLUE desde otra herramienta, sin tocarlos.

Lo marcado como sensible solo se ve estando dentro.
"""
import ipaddress
import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path

import blue_links

BLUE = Path(os.environ.get("URB_BLUE_ROOT") or "~/urb-blue").expanduser()
STATE = Path(os.environ.get("XDG_DATA_HOME") or "~/.local/share").expanduser() / "urb-tools/state"


def chosen(name):
    try:
        return (STATE / name).read_text("utf-8").splitlines()[0]
    except (OSError, IndexError):
        return ""


def inside(path):
    """¿Estás dentro? En su carpeta, o con él elegido en su entorno."""
    profile, here = os.environ.get("URB_PROFILE", ""), Path.cwd()
    if here.is_relative_to(path.resolve()):
        return True
    return (profile == "red" and chosen("active-lab") == str(path)) or (profile == "blue" and path.parent == BLUE and chosen("active-blue") == path.name)


def labs():
    for path in sorted(blue_links.LABS.iterdir()) if blue_links.LABS.is_dir() else ():
        if not path.is_symlink() and blue_links.lab_meta(path) and (not blue_links.lab_sensitive(path) or inside(path)):
            yield path


def spaces():
    for path in sorted(BLUE.iterdir()) if BLUE.is_dir() else ():
        if not path.is_symlink() and (path / ".urb-blue").is_file() and (not blue_links.workspace_sensitive(path) or inside(path)):
            yield path


def database(space):
    """La base de un espacio, solo para leer. None si es de otra versión o no se puede abrir."""
    from blue_store import VERSION
    file = space / "blue.sqlite3"
    if file.is_symlink() or not file.is_file():
        return None
    try:
        db = sqlite3.connect(file.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)
        db.row_factory = sqlite3.Row
        if db.execute("PRAGMA user_version").fetchone()[0] == VERSION:
            return db
        db.close()
    except sqlite3.Error:
        pass
    return None


def is_ip(word):
    try:
        ipaddress.ip_address(word)
        return True
    except ValueError:
        return False


def has(word, text):
    """Una IP se busca exacta: 10.0.0.1 no es 10.0.0.10."""
    if not is_ip(word):
        return word in text
    return bool(re.search(rf"(?<![0-9a-f.:]){re.escape(word)}(?!\.?[0-9]|[a-f]|:[0-9a-f]*:)", text))


def findings():
    """(laboratorio, F-NNN, campos, fecha de cambio en ms)"""
    for lab in labs():
        for file in sorted((lab / "findings").glob("F-*.finding")):
            try:
                yield lab, file.stem, blue_links.read_finding(lab, file.stem), int(file.stat().st_mtime * 1000)
            except (OSError, ValueError):
                continue


def cases():
    """(espacio, número, título, estado, creado, todo su texto)"""
    for space in spaces():
        db = database(space)
        if db is None:
            continue
        with closing(db):
            try:
                for case in db.execute("SELECT * FROM cases ORDER BY id").fetchall():
                    parts = [case["title"]]
                    for query in ("SELECT text FROM case_notes WHERE case_id=?", "SELECT filename FROM evidence WHERE case_id=?",
                                  "SELECT a.rule||' '||a.ip||' '||a.group_value FROM case_alerts c JOIN alerts a ON a.id=c.alert_id WHERE c.case_id=?",
                                  "SELECT f.who||' '||f.text FROM case_facts c JOIN facts f ON f.id=c.fact_id WHERE c.case_id=?"):
                        parts += [str(r[0]) for r in db.execute(query, (case["id"],))]
                    yield space, case["id"], case["title"], case["status"], case["created"], parts
            except sqlite3.Error:
                continue
