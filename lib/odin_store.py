"""Lo que ODÍN guarda: conversaciones, permisos de envío y cambios deshechos.

Todo en ~/.local/share/urb-tools/odin/, solo legible por tu usuario.
"""
import hashlib
import json
import os
import re
import tempfile
import time
from pathlib import Path

DATA = Path(os.environ.get("XDG_DATA_HOME") or "~/.local/share").expanduser() / "urb-tools"
ROOT = DATA / "odin"
MAX_TURNS, MAX_IDLE, RECOVER, RECALL = 15, 3600, 6, 20   # RECALL: las anteriores, en una línea
KEEP_TURNS = 200


def folder():
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    if ROOT.is_symlink() or ROOT.stat().st_uid != os.getuid():
        raise OSError(f"carpeta no segura: {ROOT}")
    os.chmod(ROOT, 0o700)
    return ROOT


def write(path, data):
    fd, temp = tempfile.mkstemp(prefix=".odin-", dir=folder())   # nace con permisos 600
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            json.dump(data, out, ensure_ascii=False, indent=1)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def load(path, empty):
    try:
        if path.is_symlink():
            return empty
        data = json.loads(path.read_text("utf-8"))
        return data if isinstance(data, type(empty)) else empty
    except (OSError, ValueError):
        return empty


# --- Conversaciones ----------------------------------------------------------------------
def thread_file(scope):
    # Sin laboratorio ni espacio, cada sesión de URB tiene su charla
    key = scope.key if scope.path else f"{scope.key}:{os.environ.get('TMUX', '')}"
    return ROOT / f"hilo-{hashlib.sha256(key.encode()).hexdigest()[:20]}.json"


class Thread:
    """La charla de un laboratorio, un espacio o la sesión."""
    def __init__(self, scope):
        self.scope, self.path = scope, thread_file(scope)
        data = load(self.path, {})
        self.turns = [t for t in data.get("turns", []) if isinstance(t, dict) and isinstance(t.get("q"), str) and isinstance(t.get("a"), str)]
        self.live = data.get("live") if isinstance(data.get("live"), dict) else {}

    def save(self):
        write(self.path, {"version": 1, "scope": {"key": self.scope.key, "name": self.scope.name}, "turns": self.turns[-KEEP_TURNS:], "live": self.live})

    def valid(self, engine, model, level, permitted):
        live = self.live
        return (bool(live) and live.get("engine") == engine and live.get("model") == model and live.get("level") == level
                and live.get("count", 0) < MAX_TURNS and time.time() - live.get("last", 0) < MAX_IDLE
                and all(permitted(o) for o in live.get("origins", [])))

    def start(self, engine, model, level):
        self.live = {"engine": engine, "model": model, "level": level, "count": 0, "last": time.time(), "origins": [], "state": "",
                     "thread": "", "messages": [], "total": [0, 0]}

    def recoverable(self, permitted):
        """Preguntas anteriores cuyos datos sigues pudiendo usar: las seis últimas van casi enteras y las demás, en una línea."""
        since = max((i for i, t in enumerate(self.turns) if t.get("cut")), default=-1)
        return [t for t in self.turns[since + 1:] if all(permitted(o) for o in t.get("origins", []))][-RECOVER - RECALL:]


def ids_of(turns):
    seen = []
    for turn in turns:
        for ident in turn.get("ids", []):
            if ident in seen:
                seen.remove(ident)
            seen.append(ident)
    return seen


def erase(scope):
    """Borra la charla y la copia que guardan Claude Code y Codex. Devuelve lo que no se pudo."""
    data, left = load(thread_file(scope), {}), []
    known = {t.get("thread") for t in data.get("turns", []) if isinstance(t, dict)} | {(data.get("live") or {}).get("thread")}
    roots = (Path(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude").expanduser() / "projects",
             Path(os.environ.get("CODEX_HOME") or "~/.codex").expanduser() / "sessions")
    for ident in known:
        # Solo un UUID completo: nada que pueda casar con otra conversación tuya
        if not isinstance(ident, str) or not re.fullmatch(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}", ident):
            continue
        for root in roots:
            for file in root.rglob(f"*{ident}*.jsonl") if root.is_dir() else ():
                try:
                    file.unlink()
                except OSError:
                    left.append(str(file))
    thread_file(scope).unlink(missing_ok=True)
    return left


# --- Permisos de envío ---------------------------------------------------------------------
# Se pide una vez por laboratorio y destino, y vale para todos estos datos
KINDS = {"pregunta": "tus preguntas, el manual y el estado", "salida": "salidas de la terminal", "datos": "hallazgos, escaneos y casos",
         "historial": "comandos de MÍMIR", "charla": "la conversación anterior"}


def grants():
    return [g for g in load(ROOT / "permisos.json", []) if isinstance(g, dict) and isinstance(g.get("kinds"), list)]


def granted(scope, where):
    return {k for g in grants() if g.get("scope") == scope.key and g.get("where") == where for k in g["kinds"]}


def grant(scope, where, kinds):
    rows = grants()
    for row in rows:
        if row.get("scope") == scope.key and row.get("where") == where:
            row["kinds"] = sorted(set(row["kinds"]) | set(kinds))
            break
    else:
        rows.append({"scope": scope.key, "name": scope.name, "where": where, "kinds": sorted(kinds), "when": time.strftime("%Y-%m-%d %H:%M")})
    write(ROOT / "permisos.json", rows)


def withdraw(number=None):
    rows = grants()
    gone = rows if number is None else [rows[number - 1]] if 1 <= number <= len(rows) else []
    write(ROOT / "permisos.json", [r for r in rows if r not in gone])
    return gone


# --- Cambios de ajustes ----------------------------------------------------------------------
def content(path):
    try:
        return Path(path).read_text("utf-8")
    except FileNotFoundError:
        return None


def remember(text, before):
    """Anota un cambio ya hecho. before: {fichero: contenido anterior}."""
    rows = load(ROOT / "cambios.json", [])
    rows.append({"when": time.strftime("%Y-%m-%d %H:%M"), "text": text, "undone": False,
                 "files": [{"path": p, "before": b, "after": content(p)} for p, b in before.items() if content(p) != b]})
    write(ROOT / "cambios.json", rows[-50:])


def undo():
    """(hecho, explicación). No pisa un fichero que hayas cambiado después."""
    rows = load(ROOT / "cambios.json", [])
    last = next((r for r in reversed(rows) if not r.get("undone")), None)
    if last is None:
        return False, "No hay ningún cambio de ODÍN que deshacer"
    touched = [f["path"] for f in last["files"] if content(f["path"]) != f["after"]]
    if touched:
        return False, f"No lo deshago: después cambiaste {', '.join(touched)}"
    for file in last["files"]:
        path = Path(file["path"])
        if file["before"] is None:
            path.unlink(missing_ok=True)
            continue
        fd, temp = tempfile.mkstemp(prefix=".odin-", dir=path.parent)
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            out.write(file["before"])
        os.replace(temp, path)
    last["undone"] = True
    write(ROOT / "cambios.json", rows)
    return True, f"Deshecho: {last['text']} ({last['when']})"
