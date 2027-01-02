#!/usr/bin/env python3
"""TÁRTARO: sesiones desechables y aisladas. El contenedor está en tartaro_box.py."""
import json
import os
import re
import secrets
import select
import shutil
import signal
import sys
import time
from pathlib import Path

import tartaro_box as box
import tartaro_files as files
import tartaro_term as term
from busy import Busy
from tartaro_box import BoxError, visible

COLOR = dict(zip(("title", "key", "accent", "dim", "ok", "warn", "bad", "end"), os.environ.get("TARTARO_PAINT", "").split("|")))
PLAIN = os.environ.get("URB_ASCII") == "1" or "utf" not in (sys.stdout.encoding or "").lower()
OK, BAD, ARROW = ("+", "x", ">") if PLAIN else ("✓", "✗", "▶")
MARK = re.compile(r"T-[0-9a-f]{6}")


class Stop(BaseException):
    """Se ha cerrado la terminal o han pedido terminar."""


def paint(kind, text):
    return f"{COLOR[kind]}{text}{COLOR['end']}" if COLOR.get(kind) else text


def say(text="", kind=""):
    print(paint(kind, text) if kind else text, file=sys.stderr, flush=True)


def interactive():
    return sys.stdin.isatty() and sys.stderr.isatty() and sys.stdout.isatty()


def ask(text, default=""):
    sys.stderr.write(text)
    sys.stderr.flush()
    try:
        return input().strip() or default
    except EOFError:
        return default


def confirm(text):
    if os.environ.get("URB_ASSUME_YES") == "1":
        return True
    return interactive() and ask(f"  {text} [s/N] ").casefold() in ("s", "si", "sí", "y", "yes")


def stamp():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def size(n):
    return f"{n} B" if n < 1024 else f"{n / 1024:.1f} KB" if n < 1048576 else f"{n / 1048576:.1f} MB"


# --- Registro --------------------------------------------------------------------------
class Session:
    """Carpeta y registro de una sesión. El registro no guarda nombres ni contenido de lo que entra."""
    def __init__(self, ident="", data=None):
        self.id = ident or "T-" + secrets.token_hex(3)
        self.folder = box.DATA / self.id
        self.data = data or {"id": self.id, "version": 1, "perfil": "", "destinos": [], "sensible": False, "estado": "abierta", "motivo": "", "inicio": stamp(),
                             "fin": "", "entradas": 0, "dueño": f"{os.getpid()}:{box.started(os.getpid())}", "modelo": "", "peticiones": [], "exportaciones": []}

    def create(self):
        box.DATA.mkdir(mode=0o700, parents=True, exist_ok=True)
        if box.DATA.is_symlink() or box.DATA.stat().st_uid != os.getuid():
            raise BoxError(f"{box.DATA} no es una carpeta tuya")
        os.chmod(box.DATA, 0o700)
        self.folder.mkdir(mode=0o700)
        self.save()

    def save(self):
        temp = self.folder / ".sesion"
        with open(os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600), "w", encoding="utf-8") as out:
            json.dump(self.data, out, ensure_ascii=False, indent=1)
        os.replace(temp, self.folder / "sesion.json")

    def update(self, **changes):
        """Vuelve a leer antes de escribir: otra terminal puede haber apuntado una exportación."""
        fresh = read(self.id)
        self.data = {**(fresh.data if fresh else self.data), **changes}
        self.save()

    def add(self, key, row):
        fresh = read(self.id)
        self.update(**{key: (fresh or self).data[key] + [row]})

    def wipe(self):
        """Borra el espacio temporal y deja solo el registro."""
        for item in self.folder.iterdir():
            if item.name != "sesion.json":
                shutil.rmtree(item) if item.is_dir() and not item.is_symlink() else item.unlink()
        return True

    def owned(self):
        return box.owner_alive(self.data["dueño"])


def read(ident):
    path = box.DATA / ident / "sesion.json"
    try:
        data = json.loads(path.read_text("utf-8"))
        return Session(ident, data) if data["id"] == ident and isinstance(data["exportaciones"], list) and isinstance(data["dueño"], str) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def sessions():
    found = [read(p.name) for p in box.DATA.glob("T-*") if MARK.fullmatch(p.name) and not p.is_symlink()] if box.DATA.is_dir() else []
    return sorted((s for s in found if s), key=lambda s: s.data["inicio"])


# --- Pantalla previa -------------------------------------------------------------------
def panel(options, limit, rows, broker):
    width = min(shutil.get_terminal_size((80, 24)).columns - 4, 72)
    h, v, corners = ("-", "|", "++++++") if PLAIN else ("─", "│", "┌┐├┤└┘")
    def line(text="", kind=""):
        text = text if len(text) <= width else text[:width - 1] + ("." if PLAIN else "…")
        say(f"  {v} {paint(kind, text) if kind else text}{' ' * (width - len(text))} {v}")
    def rule(a, b, title=""):
        say("  " + a + (h + " " + title + " " if title else "") + h * (width + 2 - (len(title) + 3 if title else 0)) + b)
    def block(label, values):
        for n, value in enumerate(values):
            while value:
                cut = value if len(value) <= width - 12 else value[:value.rfind(" ", 1, width - 11) if " " in value[1:width - 11] else width - 12]
                line(f"{label if n == 0 else '':<12}{cut}")
                value, label = value[len(cut):].strip(), ""
    profile = options["profile"]
    rule(corners[0], corners[1], "TÁRTARO · Aislamiento")
    block("Perfil", [box.PROFILES[profile][0]])
    block("Entrada", [", ".join(visible(Path(f).name) for f in options["files"]) + " (copia, solo lectura)"] if options["files"] else ["nada"])
    block("Red", [" · ".join(box.show_allow(options["allow"]))] if profile == "lab" else [box.PROFILES[profile][1]])
    if broker:
        block("Modelo", [f"{broker.label} · {broker.maximum} preguntas", f"los datos van a: {broker.where}"])
    block("Límites", [f"{limit['MEMORY_MB']} MB · {limit['CPUS']} CPU · {limit['PROCS']} procesos · {limit['MINUTES']} min · /tmp {limit['TMP_MB']} MB · salida {limit['OUT_MB']} MB"])
    if options["sensitive"]:
        block("Datos", ["sensibles: no salen a la nube"])
    rule(corners[2], corners[3])
    for good, needed, text in rows:
        line(f"{OK if good else BAD if needed else '!'} {text if good or needed else 'no ' + text}", "ok" if good else "bad" if needed else "warn")
    rule(corners[4], corners[5])
    say("  Comparte el kernel con Kali: reduce el riesgo, no lo elimina. El malware real,", "dim")
    say("  en una máquina virtual aparte.", "dim")


def wait_key(seconds=240):
    """Enter, e o q. Si nadie contesta a tiempo, se cancela: la sesión ya está gastando su plazo."""
    say(f"  {paint('key', 'Enter')} abrir · {paint('key', 'e')} editar · {paint('key', 'q')} cancelar")
    ready, _, _ = select.select([sys.stdin], [], [], seconds)
    answer = sys.stdin.readline() if ready else ""
    if not ready:
        say("  Sin respuesta: sesión cancelada.", "warn")
    return {"\n": "open", "e\n": "edit"}.get(answer.lower(), "quit")


def edit(options):
    """Pregunta por el perfil, los destinos y los archivos, con lo actual por defecto."""
    while True:
        say(f"  Perfiles: closed (sin red) · model · lab · internet")
        name = ask(f"  {ARROW} Perfil [{options['profile']}]: ", options["profile"])
        try:
            options["profile"] = profile_of(name)
            break
        except BoxError as error:
            say(f"  {error}", "warn")
    return details(options)


def details(options):
    if options["profile"] == "lab":
        target = os.environ.get("TARTARO_TARGET", "")
        now = " ".join(box.show_allow(options["allow"])) or (f"{f'[{target}]' if ':' in target else target}:80,443" if target else "")
        while True:
            text = ask(f"  {ARROW} Destinos, IP:PUERTO [{now or 'ninguno'}]: ", now)
            try:
                options["allow"] = [box.parse_allow(t) for t in text.split()]
                if options["allow"]:
                    break
                say("  Hace falta al menos un destino", "warn")
            except BoxError as error:
                say(f"  {error}. {error.hint}", "warn")
            if not text:
                raise BoxError("sin destinos no hay perfil lab")
    else:
        options["allow"] = []
    import shlex
    now = " ".join(shlex.quote(str(f)) for f in options["files"])
    text = ask(f"  {ARROW} Archivos que entran [{now or 'ninguno'}] (- para ninguno): ", now)
    try:
        options["files"] = [] if text == "-" else [str(Path(f).expanduser()) for f in shlex.split(text)]
    except ValueError:
        raise BoxError("faltan unas comillas en la lista de archivos") from None
    return options


# --- Sesión ------------------------------------------------------------------------------
def profile_of(name):
    name = box.ALIASES.get(name.casefold(), name.casefold())
    if name == "aquiles":
        raise BoxError("el perfil aquiles todavía no está disponible", "Llegará con AQUILES. Mientras tanto: lab o model")
    if name not in box.PROFILES:
        raise BoxError(f"no existe el perfil {visible(name)[:30]}", "Hay: " + ", ".join(box.PROFILES))
    return name


def permission(options, broker):
    if options["profile"] == "internet":
        say("  Con internet, lo que entre en la sesión puede salir de tu equipo.", "warn")
        if not confirm("¿Abrir con internet?"):
            raise BoxError("sin confirmar no se abre con internet", "En un script: urb -y tartaro run --profile internet …")
    if broker and broker.outside:
        say(f"  Todo lo que vea la sesión puede acabar en una pregunta a {broker.where}.", "warn")
        if not confirm("¿Permitirlo en esta sesión?"):
            raise BoxError("sin tu permiso no se pregunta a un modelo de fuera", "Uno local: --engine local")


def open_session(options, command):
    """Abre, comprueba, ejecuta, ofrece los resultados y limpia siempre."""
    while True:
        again, code = attempt(options, command)
        if not again:
            return code
        edit(options)


def attempt(options, command):
    profile, limit = options["profile"], box.limits()
    if profile == "lab" and not options["allow"]:
        target = os.environ.get("TARTARO_TARGET", "")
        raise BoxError("el perfil lab necesita los destinos autorizados", f"Añade --allow {target or 'IP'}:PUERTO (uno por destino)")
    if profile != "lab" and options["allow"]:
        raise BoxError("--allow solo vale con --profile lab")
    missing = [r for r in box.requirements() if not r[1]]
    if missing:
        raise BoxError("; ".join(f"{name}: {text}" for name, _, text, _ in missing), "Cómo se arregla: " + " · ".join(r[3] for r in missing if r[3]))
    if profile in ("lab", "internet") and box.network_requirements()[0]:
        raise BoxError(*box.network_requirements())
    target = files.Target(options["to"], options["sensitive"]) if options["to"] else None
    session, broker, cell, code, reason = Session(), None, None, 1, "fallo al abrir"
    session.create()
    sign = session.folder / "hud"
    try:
        rows, secret = files.take_in(options["files"], session.folder / "entrada", profile)
        options["sensitive"] |= secret
        if options["sensitive"] and profile == "internet":
            raise BoxError("una sesión sensible no puede tener internet", "Usa --profile closed")
        if profile == "model":
            import tartaro_model
            broker = tartaro_model.Broker(session.folder / "modelo", limit["MODEL_REQUESTS"], lambda row: session.add("peticiones", row))
            if options["sensitive"] and broker.outside:
                raise BoxError(f"los datos son sensibles y {broker.label} está fuera de este equipo", "Solo se admite un modelo local: --engine local")
        if target:
            target = files.Target(options["to"], options["sensitive"])   # ya se sabe si es sensible
        permission(options, broker)
        session.update(perfil=profile, destinos=box.show_allow(options["allow"]), sensible=options["sensitive"], entradas=len(rows), modelo=broker.label if broker else "")
        if broker:
            broker.start()
        cell = box.Box(session.id, session.folder, profile, limit, options["allow"], bool(broker))
        with Busy("preparando y comprobando la sesión"):
            cell.start()
            checks = cell.probe()
        failed = [text for good, needed, text in checks if needed and not good]
        if command is None or interactive():
            panel(options, limit, checks, broker)
        if failed:
            reason = "aislamiento sin confirmar"
            raise BoxError("no se ha podido confirmar: " + ", ".join(failed), "La sesión se cancela y no se ejecuta nada. Comprueba: urb tartaro check")
        for good, needed, text in checks:
            if not good and not (command is None or interactive()):
                say(f"  ! no {text}", "warn")
        if command is None:
            choice = wait_key()
            if choice != "open":
                reason = "cancelada"
                return choice == "edit", 130
        sign.write_text(f"{box.PROFILES[profile][0]} {session.data['dueño'].replace(':', ' ')}\n", "utf-8")
        deadline = time.monotonic() + limit["MINUTES"] * 60
        if command is None:
            say(f"  {session.id} · tus archivos en /entrada, lo que quieras conservar en /salida · exit termina", "dim")
            prompt = f"TARTARO {profile}> " if PLAIN else f"TÁRTARO {profile} ▸ "
            code, reason = term.interact(cell.argv(["/bin/bash", "--norc", "--noprofile"], True, (f"TERM={os.environ.get('TERM', 'xterm')}", "PS1=" + prompt)), deadline)
        else:
            code, reason = term.batch(cell.argv(command), deadline)
        explain(cell, limit, reason)
        if reason == "tiempo":
            code = 124
        elif cell.alive():
            try:
                results(session, cell, limit, target, options)
            except BoxError as error:
                say(f"[x] {error}", "bad")
                code, reason = code or 1, "terminada, con archivos sin exportar"
        reason = reason or "terminada"
        return False, code
    except KeyboardInterrupt:
        say("\n  Cancelada.", "warn")
        reason = "cancelada"
        return False, 130
    except Stop:
        reason = "terminal cerrada"
        raise
    finally:
        finish(session, cell, broker, reason)


def explain(cell, limit, reason):
    if reason == "tiempo":
        say(f"  Se han agotado los {limit['MINUTES']} minutos: la sesión se cierra y sus resultados se descartan.", "warn")
    if cell.event("memory.events", "oom_kill"):
        say(f"  La tarea ha superado los {limit['MEMORY_MB']} MB de memoria y el sistema ha cerrado procesos.", "warn")
    if cell.event("pids.events", "max"):
        say(f"  La tarea ha llegado al máximo de {limit['PROCS']} procesos.", "warn")


def finish(session, cell, broker, reason):
    """Se ejecuta pase lo que pase. Otra señal no la corta a medias."""
    for name in (signal.SIGINT, signal.SIGHUP, signal.SIGTERM):
        signal.signal(name, signal.SIG_IGN)
    try:
        if broker:
            broker.close()
        gone = cell.stop() if cell else True
        try:
            session.wipe()
        except OSError:
            gone = False
        session.update(estado="cerrada" if gone else "pendiente", motivo=reason, fin=stamp())
        if not gone:
            say(f"  No se ha podido limpiar del todo la sesión {session.id}. Repítelo con: urb tartaro clean", "bad")
        prune()
    except (OSError, BoxError) as error:
        print(f"  No se ha podido cerrar bien {session.id}: {error}. Repite: urb tartaro clean", file=sys.stderr)
    finally:
        signals()


def prune(keep=200):
    closed = [s for s in sessions() if s.data["estado"] == "cerrada"]
    for old in closed[:-keep]:
        shutil.rmtree(old.folder, ignore_errors=True)


# --- Resultados ----------------------------------------------------------------------------
def results(session, cell, limit, target, options):
    """Enseña lo que hay en /salida y exporta lo elegido. Sin elegir, se descarta."""
    folder = session.folder / f"resultados-{os.getpid()}"
    try:
        found, refused = files.snapshot(cell, folder, limit["OUT_MB"])
        if not found and not refused:
            return False
        say(f"\n  Resultados de {session.id}", "title")
        for n, row in enumerate(found, 1):
            say(f"  {n:>3}  {size(row['bytes']):>9}  {row['sha256'][:12]}  {row['nombre']}")
        for name, why in refused:
            say(f"    {BAD}  {name}: {why}", "warn")
        if not found:
            return False
        if not interactive():
            if not target:
                say("  No se exporta nada. Para conservarlos: --to CARPETA, lab o C-001", "warn")
                return False
            return deliver(session, target, found)
        while True:
            try:
                answer = ask(f"  Exportar: números con comas, {paint('key', 't')} todos, Enter ninguno: ").casefold()
                if not answer:
                    say("  Se descartan.", "dim")
                    return False
                chosen = found if answer in ("t", "todos") else [found[i - 1] for i in numbers(answer, len(found))]
                where = target or files.Target(ask_target(), options["sensitive"])
                return deliver(session, where, chosen)
            except BoxError as error:
                say(f"  {error}" + (f". {error.hint}" if error.hint else ""), "warn")
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def numbers(text, top):
    found = []
    for part in text.replace(" ", ",").split(","):
        if not part:
            continue
        if not part.isascii() or not part.isdigit() or not 1 <= int(part) <= top:
            raise BoxError(f"{visible(part)[:10]!r} no está en la lista", f"Del 1 al {top}, separados por comas")
        if int(part) not in found:
            found.append(int(part))
    return found


def ask_target():
    profile, lab = os.environ.get("URB_PROFILE", ""), os.environ.get("TARTARO_LAB", "")
    default = "lab" if profile == "red" and lab else "" if profile == "blue" else os.getcwd()
    answer = ask(f"  ¿Dónde? Una carpeta, lab o un caso como C-001{f' [{default}]' if default else ''}: ", default)
    if not answer:
        raise BoxError("falta el destino")
    return answer


def deliver(session, target, chosen):
    done, problems = [], []
    for row in chosen:
        try:
            target.put(row)
            done.append(row)
        except BoxError as error:
            problems.append(str(error))
    if done:
        target.sign(done, session.data)
        session.add("exportaciones", {"hora": stamp(), "destino": target.name, "archivos": [{"nombre": r["nombre"], "sha256": r["sha256"]} for r in done]})
        say(f"  {OK} {len(done)} archivo(s) en {visible(target.name)}", "ok")
    for text in problems:
        say(f"  {BAD} {text}", "bad")
    if problems:
        raise BoxError(f"{len(problems)} archivo(s) sin exportar", "Elige otro destino")
    return True


# --- Órdenes ---------------------------------------------------------------------------------
def check():
    rows = box.requirements()
    good = len(rows) > 2 and all(r[1] for r in rows)
    print("TÁRTARO · requisitos\n")
    for name, fine, text, fix in rows:
        print(f"  {paint('ok' if fine else 'bad', OK if fine else BAD)} {name:<9} {text}")
        if fix:
            print(f"      {ARROW} {fix}")
    missing, fix = box.network_requirements()
    print("\nPerfiles\n")
    for name, (title, reach) in box.PROFILES.items():
        why = "" if good else "falta lo de arriba"
        if good and name in ("lab", "internet") and missing:
            why = f"{missing}: {fix}"
        elif good and name == "model" and not os.environ.get("AI_ENGINE"):
            why = "elige un modelo con: odin ajustes"
        print(f"  {paint('bad' if why else 'ok', BAD if why else OK)} {name:<9} {reach}" + (f" ({why})" if why else ""))
    print(f"  {paint('dim', '-')} {'aquiles':<9} llegará con AQUILES")
    if good:
        print("\nEl aislamiento se comprueba de verdad al abrir cada sesión.")
    return 0 if good else 1


def listing():
    rows = sessions()
    if not rows:
        print("Todavía no has abierto ninguna sesión. Empieza con: urb tartaro open")
        return 0
    for s in rows[-20:]:
        d = s.data
        state = d["estado"] if d["estado"] != "abierta" or s.owned() else "interrumpida"
        extra = f" · {d['motivo']}" if d["motivo"] and d["estado"] != "abierta" else ""
        sent = sum(len(e["archivos"]) for e in d["exportaciones"])
        print(f"{s.id} | {state}{extra} | {d['perfil'] or '-'}{' ' + ' '.join(d['destinos']) if d['destinos'] else ''} | {d['inicio'][:16].replace('T', ' ')}"
              + (f" | {sent} exportado(s)" if sent else "") + (f" | {len(d['peticiones'])} pregunta(s)" if d["peticiones"] else "") + (" | sensible" if d["sensible"] else ""))
    if any(s.data["estado"] == "pendiente" or s.data["estado"] == "abierta" and not s.owned() for s in rows):
        print("Hay restos de sesiones interrumpidas. Bórralos con: urb tartaro clean")
    return 0


def export(ident, to):
    ident = "T-" + ident.casefold().removeprefix("t-")
    session = read(ident) if MARK.fullmatch(ident) else None
    if not session:
        raise BoxError("no existe esa sesión", "Las tuyas: urb tartaro list")
    limit = box.limits()
    cell = box.Box(ident, session.folder, session.data["perfil"], limit)
    if session.data["estado"] != "abierta" or not cell.alive():
        raise BoxError(f"{ident} ya está cerrada y sus resultados se borraron", "Se exporta al terminar o, desde otra terminal, mientras está abierta")
    options = {"sensitive": session.data["sensible"]}
    target = files.Target(to, options["sensitive"]) if to else None
    if not results(session, cell, limit, target, options):
        say("  No se ha exportado nada.", "dim")
        return 1
    return 0


def clean():
    count = bad = 0
    if box.tool("podman"):
        for name, _, owner in box.containers():
            if not box.owner_alive(owner):
                done = box.podman("rm", "--force", "--time", "0", "--ignore", name, check=False).returncode == 0
                count, bad = count + done, bad + (not done)
    for s in sessions():
        if s.data["estado"] != "cerrada" and not s.owned():
            try:
                s.wipe()
                s.update(estado="cerrada", motivo=s.data["motivo"] or "interrumpida", fin=s.data["fin"] or stamp())
                count += 1
            except OSError as error:
                bad += 1
                say(f"  {s.id}: {error}", "bad")
    print(f"{count} resto(s) borrado(s). Las sesiones abiertas y los contenedores ajenos no se tocan." if count else "No hay restos de TÁRTARO." if not bad else "No se ha podido borrar.")
    return 1 if bad else 0


def parse(words, running):
    """Opciones de open y run. Lo que va tras -- es la orden, tal cual."""
    command = None
    if "--" in words:
        cut = words.index("--")
        words, command = words[:cut], words[cut + 1:]
    options = {"profile": "closed", "allow": [], "files": [], "to": "", "sensitive": False, "ask": False}
    words = list(words)
    while words:
        word = words.pop(0)
        if word in ("--profile", "--perfil", "--allow", "--in", "--to", "--engine"):
            if not words:
                raise BoxError(f"{word} necesita un valor")
            value = words.pop(0)
            if word in ("--profile", "--perfil"):
                options["profile"] = profile_of(value)
            elif word == "--allow":
                options["allow"].append(box.parse_allow(value))
            elif word == "--in":
                options["files"].append(value)
            elif word == "--to":
                options["to"] = value
            else:
                if value not in ("claude-api", "deepseek", "claude", "codex", "local"):
                    raise BoxError("motor no válido", "Hay: claude-api, deepseek, claude, codex y local")
                os.environ["AI_ENGINE"] = value
                options["engine"] = True
        elif word == "--sensitive":
            options["sensitive"] = True
        elif word == "--ask":
            options["ask"] = True
        elif word.startswith("-"):
            raise BoxError(f"opción desconocida: {visible(word)[:40]}", "Mira: urb tartaro --help")
        elif running:
            raise BoxError("la orden va detrás de --", "Ejemplo: urb tartaro run --in script.py -- python3 /entrada/script.py")
        else:
            options["files"].append(word)
    if running and not command:
        raise BoxError("falta la orden", "Ejemplo: urb tartaro run --in script.py -- python3 /entrada/script.py")
    if not running and command is not None:
        raise BoxError("open abre una terminal; para lanzar una orden usa run")
    if options["profile"] == "model" and not options.get("engine") and os.environ.get("AI_LEVEL", "apagada") == "apagada":
        raise BoxError("la IA está apagada en los ajustes", "Actívala en: odin ajustes, o elige el motor: --engine local")
    return options, command


def signals():
    def stop(*_):
        raise Stop
    signal.signal(signal.SIGINT, signal.default_int_handler)
    signal.signal(signal.SIGHUP, stop)
    signal.signal(signal.SIGTERM, stop)


def main(words):
    signals()
    action, rest = words[0] if words else "", words[1:]
    if action in ("open", "run"):
        options, command = parse(rest, action == "run")
        if action == "open" and not interactive():
            raise BoxError("open necesita una terminal", "Para scripts: urb tartaro run … -- ORDEN")
        if options["ask"]:
            details(options)
        return open_session(options, command)
    if action == "export" and rest and (len(rest) == 1 or len(rest) == 3 and rest[1] == "--to"):
        return export(rest[0], rest[2] if len(rest) == 3 else "")
    if action in ("check", "image", "list", "clean") and not rest:
        if action == "image":
            print("Listo: " + box.build()[:12] + ". Comprueba con: urb tartaro check")
            return 0
        return {"check": check, "list": listing, "clean": clean}[action]()
    raise BoxError("orden no válida", "Mira: urb tartaro --help")


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except BoxError as problem:
        say(f"[x] {problem}", "bad")
        if problem.hint:
            say(f"    {problem.hint}")
        sys.exit(1)
    except KeyboardInterrupt:
        sys.exit(130)
    except Stop:
        sys.exit(143)
