#!/usr/bin/env python3
"""MÍMIR: memoria local de la terminal. Guarda y busca; nunca ejecuta nada."""
import argparse
import datetime as dt
import fcntl
import os
import re
import sqlite3
import sys
import time
import unicodedata
from contextlib import closing, contextmanager
from pathlib import Path

HOME = os.path.expanduser("~")
DATA = Path(os.environ.get("XDG_DATA_HOME") or f"{HOME}/.local/share") / "urb-tools"
ROOT = DATA / "mimir"
DB, SPOOL, PAUSE = ROOT / "mimir.db", ROOT / "pendiente", ROOT / "pausa"
VERSION = 1
KEEP = 20000             # comandos distintos; los favoritos no caducan
NOTE_MAX = 1024 * 1024   # una nota mayor no se lee
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}")
RECORD = re.compile(rb"M1\0(\d{1,15})\0(\d{1,15})\0(\d{1,3})\0([^\0]*)\0([^\0]+)\0\n")
INTERRUPTED = (130, 146, 147, 148)   # Ctrl+C y Ctrl+Z: ni bien ni mal
SCHEMA = """
CREATE TABLE IF NOT EXISTS commands (
 id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT NOT NULL UNIQUE,
 favorite INTEGER NOT NULL DEFAULT 0, uses INTEGER NOT NULL DEFAULT 0,
 failures INTEGER NOT NULL DEFAULT 0,
 last_ms INTEGER NOT NULL DEFAULT 0, last_rc INTEGER NOT NULL DEFAULT 0,
 last_dir TEXT NOT NULL DEFAULT '', last_dur INTEGER NOT NULL DEFAULT 0,
 ok_ms INTEGER, ok_dir TEXT, ok_dur INTEGER
);
"""


class Problem(Exception):
    pass


def clean(text):
    """Una línea sin controles de terminal ni marcas que alteren el orden."""
    text = text.strip().replace("\r\n", "\n").replace("\n", " ↵ ").replace("\t", " ")
    return "".join("?" if unicodedata.category(c) in ("Cc", "Cf", "Cs", "Zl", "Zp") else c for c in text)


def fold(text):
    text = unicodedata.normalize("NFD", text.casefold())
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


def short(path):
    if path == HOME or path.startswith(HOME + "/"):
        path = "~" + path[len(HOME):]
    return clean(path)


def ago(ms):
    seconds = max(0, time.time() - ms / 1000)
    for limit, size, one, many in ((60, 1, None, None), (3600, 60, "min", "min"), (86400, 3600, "h", "h"),
                                   (7 * 86400, 86400, "día", "días"), (35 * 86400, 7 * 86400, "semana", "semanas")):
        if seconds < limit:
            if one is None:
                return "ahora"
            count = int(seconds // size)
            return f"hace {count} {one if count == 1 else many}"
    return dt.datetime.fromtimestamp(ms / 1000).strftime("%d/%m/%Y")


def lasted(ms):
    if ms < 1000:
        return f"{ms} ms"
    if ms < 60000:
        return f"{ms / 1000:.1f} s".replace(".", ",")
    minutes, seconds = divmod(ms // 1000, 60)
    return f"{minutes} min {seconds} s" if minutes < 60 else f"{minutes // 60} h {minutes % 60} min"


@contextmanager
def locked():
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(ROOT, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def connect():
    if DB.is_symlink():
        raise Problem("La base de MÍMIR es un enlace. No se abre.")
    if not DB.exists():
        os.close(os.open(DB, os.O_CREAT | os.O_WRONLY, 0o600))
    db = sqlite3.connect(DB, timeout=3)
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA secure_delete=ON")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version > VERSION:
            raise Problem("La base de MÍMIR es de una versión más nueva de URB. No se toca.")
        db.executescript(SCHEMA)
        db.execute(f"PRAGMA user_version={VERSION}")
    except BaseException:
        db.close()
        raise
    return db


def remember(db, start, duration, rc, folder, text):
    ok = rc == 0
    db.execute("INSERT OR IGNORE INTO commands(text) VALUES (?)", (text,))
    db.execute(
        "UPDATE commands SET uses=uses+1, failures=failures+? WHERE text=?",
        (int(not ok and rc not in INTERRUPTED), text))
    db.execute(
        "UPDATE commands SET last_ms=?, last_rc=?, last_dir=?, last_dur=? WHERE text=? AND last_ms<=?",
        (start, rc, folder, duration, text, start))
    if ok:
        db.execute(
            "UPDATE commands SET ok_ms=?, ok_dir=?, ok_dur=? WHERE text=? AND (ok_ms IS NULL OR ok_ms<=?)",
            (start, folder, duration, text, start))


def ingest(db):
    """Pasa a la base lo que apuntaron las terminales. Requiere locked()."""
    if SPOOL.is_file() and not SPOOL.is_symlink():
        SPOOL.rename(ROOT / f"pendiente.{time.time_ns()}")
        time.sleep(0.02)   # quien ya lo tenía abierto acaba su única escritura
    for path in sorted(ROOT.glob("pendiente.*")):
        if path.is_symlink() or not path.is_file():
            continue
        with db:
            for match in RECORD.finditer(path.read_bytes()):
                start, duration, rc = (int(n) for n in match.groups()[:3])
                folder, text = (part.decode("utf-8", "replace") for part in match.groups()[3:])
                if text.strip():
                    remember(db, start, duration, rc, folder, text.rstrip())
            db.execute(
                "DELETE FROM commands WHERE favorite=0 AND id NOT IN "
                "(SELECT id FROM commands ORDER BY favorite DESC, last_ms DESC LIMIT ?)", (KEEP,))
        path.unlink()


@contextmanager
def memory():
    with locked(), closing(connect()) as db:
        ingest(db)
        yield db


def command_rows(db, words):
    import cross
    for row in db.execute("SELECT * FROM commands"):
        worked = row["ok_ms"] is not None
        folder = row["ok_dir"] if worked else row["last_dir"]
        if not all(cross.has(word, fold(f"{row['text']} {short(folder)} {folder}")) for word in words):
            continue
        when = row["ok_ms"] if worked else row["last_ms"]
        state = "ok" if worked else "int" if row["last_rc"] in INTERRUPTED else "mal"
        info = [lasted(row["ok_dur"] if worked else row["last_dur"]),
                "1 uso" if row["uses"] == 1 else f"{row['uses']} usos"]
        if row["failures"]:
            info.append("1 fallo" if row["failures"] == 1 else f"{row['failures']} fallos")
        if state == "mal":
            info.append(f"código {row['last_rc']}")
        yield {"ref": f"M-{row['id']}", "kind": "comando", "state": state, "fav": row["favorite"],
               "text": clean(row["text"]), "place": short(folder), "ms": when, "info": " · ".join(info)}


def read_text(path):
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > NOTE_MAX:
            return None
        return path.read_text("utf-8", "replace")
    except OSError:
        return None


def modified(path):
    return int(path.stat().st_mtime * 1000)


def groups():
    base = DATA / "productivity"
    if base.is_dir():
        for folder in sorted(base.iterdir()):
            if folder.is_dir() and not folder.is_symlink() and (folder.name == "_general" or NAME.fullmatch(folder.name)):
                yield folder, "General" if folder.name == "_general" else folder.name


def note_files():
    for path in sorted((DATA / "workspaces/notes").glob("*.md")):
        if NAME.fullmatch(path.stem):
            yield path, path.stem, "notebook"
    for folder, label in groups():
        yield folder / "notebook.md", label, "notebook"
        for path in sorted((folder / "Notes").glob("*.md")):
            if NAME.fullmatch(path.stem):
                yield path, label, path.stem


def note_rows(words):
    for path, label, title in note_files():
        body = read_text(path)
        if body is None:
            continue
        lines = [line for line in body.splitlines() if line.strip()]
        context = fold(f" {title} {label}")
        hits = [line for line in lines if all(w in fold(line) + context for w in words)] if words else []
        # Sin búsqueda, o si solo coincide el nombre, basta una fila por nota
        if not words or all(w in context for w in words):
            hits = lines[:1] or ["(nota vacía)"]
        for line in hits[:5]:
            yield {"ref": f"N:{path.relative_to(DATA)}", "kind": "nota", "state": "", "fav": 0,
                   "text": clean(line), "place": clean(f"{label}/{title}"), "ms": modified(path), "info": "nota"}


def task_rows(words):
    for folder, label in groups():
        for path in sorted((folder / "Tasks").glob("*.*")):
            if not re.fullmatch(r"(task|done)\.[A-Za-z0-9]+", path.name):
                continue
            body = read_text(path)
            done = path.name.startswith("done.")
            if not body or (done and not words) or not all(w in fold(f"{body} {label}") for w in words):
                continue
            yield {"ref": f"N:{path.relative_to(DATA)}", "kind": "tarea", "state": "", "fav": 0,
                   "text": clean(body), "place": clean(label), "ms": modified(path),
                   "info": "hecha" if done else "pendiente"}


def finding_rows(words):
    """Hallazgos de tus laboratorios de RED."""
    import cross
    for lab, ident, fields, when in cross.findings():
        name = cross.blue_links.lab_name(lab)
        target = cross.blue_links.lab_meta(lab).get("target", "")
        title = next((v for k, v in fields if k == "title"), "?")
        if all(cross.has(w, fold(f"{ident} {name} {target} " + " ".join(v for k, v in fields if k != "log"))) for w in words):
            yield {"ref": f"F:{ident}:{lab}", "kind": "hallazgo", "state": "", "fav": 0, "text": clean(f"{ident} {title}"),
                   "place": clean(f"RED/{name}"), "ms": when, "info": next((v for k, v in fields if k == "status"), "")}


def case_rows(words):
    """Casos de tus espacios de BLUE."""
    import cross
    for space, number, title, status, created, parts in cross.cases():
        if all(cross.has(w, fold(f"c-{number:03d} {space.name} " + " ".join(parts))) for w in words):
            yield {"ref": f"C:C-{number:03d}:{space}", "kind": "caso", "state": "", "fav": 0, "text": clean(f"C-{number:03d} {title}"),
                   "place": clean(f"BLUE/{space.name}"), "ms": int(dt.datetime.fromisoformat(created).timestamp() * 1000), "info": clean(status)}


def search(query, everywhere=True):
    words = fold(query).split()
    rows, problem = [], None
    try:
        with memory() as db:
            rows.extend(command_rows(db, words))
    except (sqlite3.Error, OSError, Problem) as error:
        problem = f"No se pueden leer los comandos guardados: {error}"
    rows.extend(note_rows(words))
    rows.extend(task_rows(words))
    if everywhere and words:
        rows.extend(finding_rows(words))
        rows.extend(case_rows(words))
    rows.sort(key=lambda r: (0 if r["fav"] else 1 if r["state"] == "ok" else 2, -r["ms"]))
    return rows, problem


def command_id(ref):
    match = re.fullmatch(r"[Mm]-0*(\d{1,12})", ref)
    if not match:
        raise Problem(f"'{clean(ref)}' no es un identificador de comando. Ejemplo: M-12")
    return int(match[1])


def one(db, ref):
    row = db.execute("SELECT * FROM commands WHERE id=?", (command_id(ref),)).fetchone()
    if row is None:
        raise Problem(f"No existe {clean(ref)}.")
    return row


def saved_file(ref):
    """Solo notas y tareas que el propio buscador puede enumerar."""
    known = {f"N:{p.relative_to(DATA)}": p for p, _, _ in note_files()}
    for folder, _ in groups():
        known.update({f"N:{p.relative_to(DATA)}": p for p in (folder / "Tasks").glob("*.*")})
    body = read_text(known[ref]) if ref in known else None
    if body is None:
        raise Problem("Ese texto ya no está disponible.")
    return body


def do_rows(args):
    rows, problem = search(args.query)
    print(problem or "")
    print(len(rows))
    for r in rows[:args.limit]:
        print("\x1f".join((r["ref"], r["kind"], str(r["fav"]), r["state"], r["text"], r["place"],
                           ago(r["ms"]), r["info"])))


def do_list(args):
    rows, problem = search(args.query)
    if problem:
        print(problem, file=sys.stderr)
    for r in rows[:args.limit]:
        ref = r["ref"] if r["kind"] == "comando" else "-"
        print(f"{ref:<7} {r['kind']:<7} {'*' if r['fav'] else ' '} {r['state'] or r['info']:<9} "
              f"{ago(r['ms']):<15} {r['place']}  {r['text']}")
    if len(rows) > args.limit:
        print(f"{len(rows) - args.limit} resultados más. Concreta la búsqueda o usa -n.", file=sys.stderr)
    if not rows:
        print("Sin resultados.", file=sys.stderr)
    return 0 if rows else 1


def do_take(args):
    with memory() as db:
        row = one(db, args.ref)
    # Se devuelve el texto exacto; quien lo recibe solo lo deja escrito
    sys.stdout.write((row["ok_dir"] or row["last_dir"]) if args.folder else row["text"])


def do_show(args):
    kind, _, rest = args.ref.partition(":")
    if kind in ("F", "C"):
        import cross
        ident, _, place = rest.partition(":")
        if kind == "F":
            for lab, name, fields, _ in cross.findings():
                if (name, str(lab)) == (ident, place):
                    print(cross.blue_links.finding_text(lab, name, fields))
                    print(f"\nAbrirlo: urb red lab use {cross.blue_links.lab_name(lab)}, y después: urb red findings show {name}")
                    return
        for space, number, title, status, created, parts in cross.cases() if kind == "C" else ():
            if (f"C-{number:03d}", str(space)) == (ident, place):
                print("\n".join(clean(p) for p in (f"{ident} · {title}", f"Procedencia: BLUE / {space.name}", f"Estado: {status}   Creado: {created}", *parts[1:40])))
                print(f"\nAbrirlo: urb blue workspace use {space.name}, y después: urb blue cases show {ident}")
                return
        raise Problem("Eso ya no está disponible.")
    for line in saved_file(args.ref).splitlines():
        print(clean(line) if line.strip() else "")


def do_favorite(args):
    with memory() as db, db:
        row = one(db, args.ref)
        db.execute("UPDATE commands SET favorite=? WHERE id=?", (1 - row["favorite"], row["id"]))
    print(f"M-{row['id']} " + ("ya no es favorito." if row["favorite"] else "es favorito."))


def do_delete(args):
    with memory() as db, db:
        row = one(db, args.ref)
        db.execute("DELETE FROM commands WHERE id=?", (row["id"],))
    print(f"Borrado M-{row['id']}.")


def do_wipe(_):
    with memory() as db:
        with db:
            count = db.execute("DELETE FROM commands").rowcount
        db.execute("VACUUM")
    print(f"Memoria vacía: {count} comandos borrados. Tus notas y tareas siguen igual.")


def do_pause(_):
    with locked():
        os.close(os.open(PAUSE, os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW, 0o600))
    print("MÍMIR en pausa: no apunta comandos. Sigue con: mimir reanuda")


def do_resume(_):
    with locked():
        PAUSE.unlink(missing_ok=True)
    print("MÍMIR vuelve a apuntar los comandos que lances dentro de URB.")


def do_status(_):
    with memory() as db:
        total, favorites = db.execute("SELECT COUNT(*), COALESCE(SUM(favorite),0) FROM commands").fetchone()
    print(f"Estado      {'en pausa' if PAUSE.exists() else 'apuntando'}")
    print(f"Comandos    {total} distintos, {favorites} favoritos")
    print(f"Base        {short(str(DB))} ({DB.stat().st_size // 1024} KB)")


def main():
    parser = argparse.ArgumentParser(prog="mimir")
    actions = parser.add_subparsers(dest="action", required=True)
    for name, run in (("rows", do_rows), ("list", do_list)):
        sub = actions.add_parser(name)
        sub.add_argument("--limit", type=int, default=50)
        sub.add_argument("--query", default="")
        sub.set_defaults(run=run)
    for name, run in (("take", do_take), ("show", do_show), ("favorite", do_favorite), ("delete", do_delete)):
        sub = actions.add_parser(name)
        sub.add_argument("ref")
        sub.add_argument("--folder", action="store_true")
        sub.set_defaults(run=run)
    for name, run in (("wipe", do_wipe), ("pause", do_pause), ("resume", do_resume), ("status", do_status)):
        actions.add_parser(name).set_defaults(run=run)
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    try:
        return args.run(args) or 0
    except (Problem, sqlite3.Error, OSError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
