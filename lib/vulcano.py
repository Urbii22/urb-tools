#!/usr/bin/env python3
"""VULCANO: probar reglas antes de fiarse de ellas. Órdenes y salida de texto.

Probar no crea alertas. Se mide con lo que la persona ya ha etiquetado: los
hechos marcados en un caso son la muestra mala y lo dado por normal, la buena.
Lo que nadie ha revisado se cuenta aparte, sin llamarlo falsa alarma.
"""
import argparse
import os
import re
import sqlite3
import sys
from dataclasses import dataclass, field, replace

import blue_cli
from blue_detect import remember, run as detect
from blue_store import clean, now, open_database, visible
from vulcano_rules import FACTORY, FIELDS, GROUPS, NUMBERS, Rule, bursts, check, describe, groups, matches, parse, read_all, save, text, when

ALWAYS = "windows_4625"        # la regla de la 1.0 sigue activa sin hacer nada
COUNTS = (2, 3, 5, 10, 20, 50, 100, 200, 500, 1000, 5000)
SECONDS = (10, 30, 60, 120, 300, 600, 1800, 3600, 21600, 86400)


# --- Con qué se prueba ------------------------------------------------------------
@dataclass
class Sample:
    kind: str           # malo | normal
    name: str
    title: str
    ids: set
    first: float = 0.0
    alerts: list = field(default_factory=list)
    delay: float = None


def samples(db):
    """Las muestras etiquetadas. Lo que es incidente nunca cuenta como normal."""
    pick = lambda table: db.execute(f"SELECT c.id,c.title,f.event_id FROM {table} t JOIN cases c ON c.id=t.case_id JOIN fact_events f ON f.fact_id=t.fact_id ORDER BY c.id")
    found = {"malo": {}, "normal": {}}
    for kind, table in (("malo", "case_facts"), ("normal", "case_normal")):
        for ident, title, event in pick(table):
            found[kind].setdefault((visible("C", ident), title), set()).add(event)
    for ident, name in db.execute("SELECT id,filename FROM sources WHERE normal=1 ORDER BY id").fetchall():
        found["normal"][(visible("SRC", ident), name)] = {r[0] for r in db.execute("SELECT id FROM events WHERE source_id=?", (ident,))}
    bad = set().union(*found["malo"].values()) if found["malo"] else set()
    made = [Sample("malo", name, title, ids) for (name, title), ids in found["malo"].items()]
    made += [Sample("normal", name, title, ids - bad) for (name, title), ids in found["normal"].items()]
    return [s for s in made if s.ids]


@dataclass
class Result:
    samples: list
    loose: int = 0          # alertas sobre datos sin clasificar
    unusable: int = 0

    def of(self, kind):
        return [s for s in self.samples if s.kind == kind]

    @property
    def bad(self):
        return len(self.of("malo"))

    @property
    def hits(self):
        return sum(1 for s in self.of("malo") if s.alerts)

    @property
    def normal(self):
        return len(self.of("normal"))

    @property
    def false(self):
        return sum(len(s.alerts) for s in self.of("normal"))


def fire(found, rule):
    """[(tramo de eventos, el que la hace saltar)]"""
    return [(items[left:right + 1], items[at]) for items in groups(found) for left, right, at in bursts(items, rule.count, rule.seconds)]


def evaluate(rule, found, marks, unusable=0):
    """Pasa la regla por cada muestra por separado, sin escribir nada."""
    out = []
    for mark in marks:
        mine = [row for row in found if row[0] in mark.ids]
        alerts = fire(mine, rule)
        delay = min(at[3] for _, at in alerts) - min(row[3] for row in mine) if alerts else None
        out.append(replace(mark, alerts=alerts, delay=delay))
    known = set().union(*(m.ids for m in marks)) if marks else set()
    loose = sum(1 for events, _ in fire(found, rule) if not any(row[0] in known for row in events))
    return Result(out, loose, unusable)


def test(db, rule, marks=None):
    found, unusable = matches(db, rule)
    return evaluate(rule, found, samples(db) if marks is None else marks, unusable)


def others(rule, found, marks):
    """Qué pasaría con otro número: el actual, dos por debajo y dos por encima."""
    if rule.kind == "una":
        return []
    below, above = [n for n in COUNTS if n < rule.count][-2:], [n for n in COUNTS if n > rule.count][:2]
    return [(n, evaluate(replace(rule, count=n), found, marks)) for n in (*below, rule.count, *above)]


# --- Estado: borrador, probada o activa ---------------------------------------------
def active(db):
    """Las reglas activas, cada una en la versión que se activó."""
    rows = {r[0]: r[1] for r in db.execute("SELECT name,version FROM rule_active")}
    rules = []
    if ALWAYS not in rows:
        rules.append(factory(ALWAYS))
    for name, version in sorted(rows.items()):
        if version:
            rules.append(parse(db.execute("SELECT text FROM rule_versions WHERE name=? AND version=?", (name, version)).fetchone()[0]))
    return rules


def would_fire(db):
    """[(regla, avisos, sin probar)] de las que están en borrador y habrían saltado. No crea nada."""
    # Las que desactivó la persona no se vuelven a ofrecer
    running, found = {rule.name for rule in active(db)} | {r[0] for r in db.execute("SELECT name FROM rule_active")}, []
    for rule in read_all()[0].values():
        if rule.name not in running:
            hits = len(fire(matches(db, rule)[0], rule))
            if hits:
                found.append((rule.name, hits, state(db, rule) == "borrador"))
    return found


def factory(name):
    path = FACTORY / f"{name}.toml"
    return parse(path.read_text("utf-8"), path)


def adjusted(threshold, window):
    """La regla de Windows con otros números, solo para una ejecución."""
    base = factory(ALWAYS)
    threshold, window = base.count if threshold is None else threshold, base.seconds if window is None else window
    if threshold < 2 or window < 1:
        raise ValueError("threshold must be >= 2 and window must be positive")
    return replace(base, count=threshold, seconds=window)


def last_test(db, rule):
    return db.execute("SELECT * FROM rule_tests WHERE name=? AND version=? ORDER BY id DESC LIMIT 1", (rule.name, rule.version)).fetchone()


def state(db, rule, running=None):
    if any(r.name == rule.name and r.version == rule.version for r in (active(db) if running is None else running)):
        return "activa"
    row = last_test(db, rule)
    return "probada" if row and row["bad_hit"] and row["normal"] else "borrador"


def record(db, rule, result):
    """Anota la prueba de esta versión."""
    with db:
        remember(db, rule)
        db.execute("INSERT INTO rule_tests(name,version,created,bad,bad_hit,normal,false_alarms) VALUES(?,?,?,?,?,?,?)",
                   (rule.name, rule.version, now(), result.bad, result.hits, result.normal, result.false))


def activate(db, rule, untested=False):
    if not untested and state(db, rule) == "borrador":
        raise ValueError(f"{rule.name} es un borrador: antes tiene que detectar un caso malo y pasar por tráfico normal. {missing(test(db, rule))}")
    with db:
        remember(db, rule)
        db.execute("INSERT OR REPLACE INTO rule_active VALUES(?,?,?)", (rule.name, rule.version, now()))


def deactivate(db, name):
    with db:
        if name == ALWAYS:         # sin fila seguiría activa
            db.execute("INSERT OR REPLACE INTO rule_active VALUES(?,0,?)", (name, now()))
        elif not db.execute("UPDATE rule_active SET version=0,created=? WHERE name=? AND version>0", (now(), name)).rowcount:   # 0: la apagó la persona
            raise ValueError(f"{name} no está activa")


def missing(result):
    """Qué falta para darla por probada, con la forma de conseguirlo."""
    if not result.bad:
        return "No hay casos malos: marca los hechos del incidente en JANO (tecla m)"
    if not result.hits:
        return "No salta con ningún caso malo"
    if not result.normal:
        return "No hay tráfico normal: confírmalo en JANO (tecla n) o con urb vulcano normal SRC-001"
    return "Anota la prueba con urb vulcano prueba"


# --- Crear y cambiar --------------------------------------------------------------------
def words(items):
    """«codigo=404 ruta=/a,/b» → {campo: valor}. Un campo vacío se quita."""
    found = {}
    for item in items:
        m = re.fullmatch(r"([a-z_]+)(=|>=|<=)(.*)", item, re.S)
        if not m:
            raise ValueError(f"no entiendo {clean(item)[:60]}: escribe campo=valor. Campos: {', '.join(FIELDS)}")
        name, sign, value = m[1], m[2], m[3].strip()
        if sign != "=":
            found[name] = f"{sign} {value}"
        elif not value:
            found[name] = None
        else:
            values = [int(v) if name in NUMBERS and v.isdigit() else v for v in (part.strip() for part in value.split(",")) if v]
            found[name] = values[0] if len(values) == 1 else values
    return found


def as_words(match):
    out = []
    for name, value in match.items():
        joined = ",".join(map(str, value)) if isinstance(value, list) else str(value)
        part = f"{name}{joined.replace(' ', '')}" if joined[:2] in (">=", "<=") else f"{name}={joined}"
        out.append(f"'{part}'" if " " in part else part)
    return " ".join(out)


def step(options, value, way):
    """El siguiente número de la escala, hacia arriba o hacia abajo."""
    side = [n for n in options if (n > value if way > 0 else n < value)]
    return (side[0] if way > 0 else side[-1]) if side else value


def common(rows, column):
    values = {r[column] for r in rows}
    value = values.pop() if len(values) == 1 else None
    return value if value not in (None, "") else None


def from_fact(db, fact, name=""):
    """Borrador con lo que tienen en común los eventos de un hecho de JANO."""
    rows = db.execute("SELECT e.*,s.kind FROM fact_events f JOIN events e ON e.id=f.event_id JOIN sources s ON s.id=e.source_id "
                      "WHERE f.fact_id=? AND e.timestamp_utc IS NOT NULL ORDER BY e.timestamp_utc", (fact["id"],)).fetchall()
    if not rows:
        raise ValueError(f"{visible('H', fact['id'])} no tiene eventos con hora: no se puede hacer una regla")
    # Si mezcla fuentes o fallos con aciertos, manda lo que más se repite. Un código o
    # un puerto solo mandan si son casi todos: 60 respuestas 404 y una 200
    for column in ("kind", "event_type", "result", "status", "dst_port"):
        values = [r[column] for r in rows]
        most = "failure" if column == "result" and "failure" in values else max(sorted(set(values), key=str), key=values.count)
        if column not in ("status", "dst_port") or values.count(most) >= 0.9 * len(values):
            rows = [r for r in rows if r[column] == most]
    match = {"fuente": rows[0]["kind"]}
    for key, column in (("evento", "event_type"), ("resultado", "result"), ("dominio", "name"), ("destino", "dst_ip"), ("puerto", "dst_port"),
                        ("metodo", "method"), ("ruta", "path"), ("codigo", "status")):
        value = common(rows, column)
        if value is None or key == "evento" and value == match["fuente"] or key == "destino" and ("dominio" in match or "escaneo" in fact["kind"]):
            continue
        match[key] = re.sub(r"\*", "", clean(value))[:300] if isinstance(value, str) else value
    group = next((g for g, column in (("ip", "ip"), ("equipo", "host"), ("usuario", "username")) if all(r[column] for r in rows)), "ip")
    from jano import epoch
    span = epoch(rows[-1]["timestamp_utc"]) - epoch(rows[0]["timestamp_utc"])
    many = len(rows) > 1
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") if name else f"{re.sub(r'[^a-z0-9]+', '-', fact['kind'].lower()).strip('-')}-h{fact['id']:03d}"
    rule = check(Rule(base, clean(fact["text"])[:200], 1, "", "muchas" if many else "una", group,
                      max(n for n in COUNTS if n <= len(rows)) if many else 1,
                      next((n for n in SECONDS if n >= span), 604800) if many else 3600, match))
    if rule.name in read_all()[0]:
        raise ValueError(f"ya hay una regla {rule.name}: dale otro nombre")
    return save(rule)


# --- Texto ------------------------------------------------------------------------------
def lasts(seconds):
    from jano_facts import lapse
    return lapse(seconds)


def sample_line(sample):
    times = len(sample.alerts)
    if sample.kind == "malo":
        return f"✔ salta a los {lasts(sample.delay)}" if times else "✗ no salta"
    return "✔ no salta" if not times else f"✗ salta {times} {'vez' if times == 1 else 'veces'}"


def summary(result):
    bad = f"detecta {result.hits} de {result.bad} casos malos" if result.bad else "casos malos: no evaluado"
    quiet = f"{result.false} {'falsa alarma' if result.false == 1 else 'falsas alarmas'} en {result.normal} {'muestra normal' if result.normal == 1 else 'muestras normales'}" \
        if result.normal else "falsas alarmas: no evaluado"
    return f"{bad} · {quiet}"


def loose_text(result):
    return f"{result.loose} {'alerta más' if result.loose == 1 else 'alertas más'} sobre datos que nadie ha clasificado" if result.loose else ""


def known(name):
    rules, problems = read_all()
    if name not in rules:
        near = [n for n in rules if n.startswith(name)]
        if len(near) == 1:
            return rules[near[0]]
        raise ValueError(f"no hay ninguna regla {clean(name)[:60]}" + (f" ({problems[0]})" if problems else "") + ". Están en: urb vulcano --texto")
    return rules[name]


def show_list(db):
    rules, problems = read_all()
    running = active(db)
    print(f"VULCANO · {len(rules)} reglas\n")
    for rule in rules.values():
        print(f"{state(db, rule, running):<9} {rule.name} v{rule.version}{' (de fábrica)' if rule.factory else ''}\n          {rule.title or 'sin título'} · {when(rule)}, por {rule.group}")
        old = next((r for r in running if r.name == rule.name and r.version != rule.version), None)
        if old:
            print(f"          sigue activa la versión {old.version}, hasta que actives esta")
    for problem in problems:
        print(f"no se lee  {problem}")
    print("\nVer y probar una: urb vulcano NOMBRE · Crear: urb vulcano nueva NOMBRE campo=valor… --veces N --segundos S")


def show_rule(db, rule):
    marks = samples(db)
    found, unusable = matches(db, rule)
    result = evaluate(rule, found, marks, unusable)
    looks, group, moment = describe(rule)
    print(f"VULCANO · {rule.name} v{rule.version} · {state(db, rule)}")
    print(f"{rule.title}{' · MITRE ' + rule.mitre if rule.mitre else ''}\n\n Busca     {looks}\n Agrupa    {group}\n Salta     {moment}\n\nPRUEBAS")
    for sample in result.samples:
        print(f" {sample.kind:<7} {sample.name:<8} {sample_line(sample)}  ({sample.title})")
    print(f" En total: {summary(result)}")
    if result.loose:
        print(f" Y {loose_text(result)}")
    if unusable:
        print(f" {unusable} eventos encajan, pero no tienen hora fiable o {rule.group}: la regla no los puede contar")
    if not result.hits or not result.normal:
        print(f" {missing(result)}")
    table = others(rule, found, marks)
    if table and marks:
        print("\n¿QUÉ PASA CON OTRO NÚMERO?")
        for number, other in table:
            false = f"{other.false} {'falsa' if other.false == 1 else 'falsas'}" if other.normal else "no evaluado"
            print(f" {'▸' if number == rule.count else ' '} ≥ {number:<5} {other.hits}/{other.bad} malos   {false}")
    print("\nQue funcione con tus datos no garantiza que funcione en otra red.")


def show_alert(alert, limit=200):
    """Lo que hizo saltar la regla: grupo, tramo y eventos."""
    events, at = alert
    return [f"{events[0][1]}: {len(events)} eventos, {events[0][2][:19].replace('T', ' ')} – {events[-1][2][11:19]} UTC", f"Salta con {visible('E', at[0])}:"], [row[0] for row in events[:limit]]


def alert_lines(db, sample):
    from jano import event_line
    lines = []
    for alert in sample.alerts:
        head, ids = show_alert(alert)
        lines += head
        for ident in ids:
            lines.append("  " + event_line(db.execute("SELECT e.*,s.kind,s.filename FROM events e JOIN sources s ON s.id=e.source_id WHERE e.id=?", (ident,)).fetchone()))
        if len(alert[0]) > len(ids):
            lines.append(f"  … y {len(alert[0]) - len(ids)} más")
        lines.append("")
    return lines or ["No salta con esta muestra."]


# --- Órdenes ----------------------------------------------------------------------------
def changed(rule, args):
    """La regla con lo que se pide en la orden."""
    match = {k: v for k, v in {**rule.match, **words(args.words)}.items() if v is not None}
    kind = args.kind or rule.kind
    count = 1 if kind == "una" else args.count or (rule.count if rule.kind == "muchas" else 5)
    return check(replace(rule, title=clean(args.title) or rule.title, mitre=args.mitre.upper() or rule.mitre, kind=kind, group=args.group or rule.group,
                         count=count, seconds=args.seconds or rule.seconds, match=match))


def do_new(db, path, args):
    name = args.words.pop(0)
    if name in read_all()[0]:
        raise ValueError(f"ya hay una regla {name}. Para cambiarla: urb vulcano cambia {name} …")
    if args.count and not args.kind:
        args.kind = "muchas"
    rule = save(changed(Rule(name, kind="una", count=1, seconds=3600 if args.kind != "muchas" else 600), args))
    print(f"Regla {rule.name} guardada como borrador en {rule.path}\n")
    show_rule(db, rule)


def do_change(db, path, args):
    old = known(args.words.pop(0))
    rule = save(changed(old, args))
    print("No cambia nada" if rule.version == old.version else f"{rule.name} pasa a la versión {rule.version}, como borrador. Las alertas anteriores conservan la suya")
    print()
    show_rule(db, rule)


def do_test(db, path, args):
    rule = known(args.words[0])
    result = test(db, rule)
    record(db, rule, result)
    print(f"{rule.name} v{rule.version} · {summary(result)}\nEstado: {state(db, rule)}. No se ha creado ninguna alerta")
    if state(db, rule) == "borrador":
        print(missing(result))


def do_on(db, path, args):
    rule = known(args.words[0])
    activate(db, rule, args.untested)
    print(f"{rule.name} v{rule.version} activa en {path.name}. Creará alertas con: urb blue detect run")


def do_off(db, path, args):
    name = known(args.words[0]).name
    deactivate(db, name)
    print(f"{name} ya no está activa en {path.name}. Sus alertas siguen ahí")


def do_normal(db, path, args):
    ident = blue_cli.ref(db, "sources", args.words[0], "SRC")
    print(toggle_normal(db, ident))


def toggle_normal(db, ident):
    with db:
        db.execute("UPDATE sources SET normal=1-normal WHERE id=?", (ident,))
    on = db.execute("SELECT normal FROM sources WHERE id=?", (ident,)).fetchone()[0]
    return f"{visible('SRC', ident)} " + ("cuenta como tráfico normal: lo que salte ahí será una falsa alarma" if on else "deja de contar como tráfico normal")


def do_sigma(db, path, args):
    import vulcano_sigma
    rule = known(args.words[0])
    body, notes = vulcano_sigma.export(rule)
    if args.output:
        vulcano_sigma.write(args.output, body)
        print(f"{rule.name} exportada en {args.output}")
    else:
        print(body, end="")
    for note in notes:
        print(f"Aviso: {note}", file=sys.stderr)


COMMANDS = {"nueva": (do_new, 2, 40), "cambia": (do_change, 1, 40), "prueba": (do_test, 1, 1), "activa": (do_on, 1, 1),
            "desactiva": (do_off, 1, 1), "normal": (do_normal, 1, 1), "sigma": (do_sigma, 1, 1)}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        print(f"VULCANO: no entiendo la orden ({clean(message)}). Míralo en: urb vulcano --help", file=sys.stderr)
        sys.exit(2)


def main():
    parser = Parser(prog="urb vulcano", allow_abbrev=False, add_help=False)
    parser.add_argument("words", nargs="*")
    parser.add_argument("--texto", "--text", "-t", action="store_true", dest="text")
    parser.add_argument("--agrupa", choices=GROUPS, default="", dest="group")
    parser.add_argument("--tipo", choices=("una", "muchas"), default="", dest="kind")
    parser.add_argument("--veces", type=int, default=0, dest="count")
    parser.add_argument("--segundos", type=int, default=0, dest="seconds")
    parser.add_argument("--mitre", default="")
    parser.add_argument("--titulo", default="", dest="title")
    parser.add_argument("--sin-probar", action="store_true", dest="untested")
    parser.add_argument("--output", default="")
    args = parser.parse_intermixed_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    os.umask(0o077)
    action, name = None, ""
    if args.words and args.words[0].lower() in COMMANDS:
        word = args.words.pop(0).lower()
        action, least, most = COMMANDS[word]
        if not least <= len(args.words) <= most:
            parser.error(f"faltan o sobran datos en {word}")
    elif args.words:
        if len(args.words) > 1:
            parser.error(args.words[1])
        name = args.words[0]
    path = blue_cli.active()
    db = open_database(path / "blue.sqlite3")
    db.row_factory = sqlite3.Row
    try:
        import jano
        with jano.working(db):
            jano.sync(db)
        if action:
            action(db, path, args)
            return
        rule = known(name) if name else None
        if not args.text and sys.stdin.isatty() and sys.stdout.isatty() and os.environ.get("TERM", "dumb") != "dumb":
            import locale
            import vulcano_tui
            locale.setlocale(locale.LC_ALL, "")
            vulcano_tui.run(db, path, rule)
        elif rule:
            show_rule(db, rule)
        else:
            show_list(db)
    finally:
        db.close()


if __name__ == "__main__":
    sys.modules["vulcano"] = sys.modules["__main__"]
    try:
        main()
    except BrokenPipeError:
        os._exit(0)
    except (ValueError, OSError, sqlite3.Error, UnicodeError) as error:
        print(f"VULCANO: {clean(error)}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        sys.exit(130)
