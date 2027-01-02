#!/usr/bin/env python3
"""JANO: la línea temporal de un caso. Datos, órdenes y salida de texto.

Los hechos se calculan a partir de los eventos ya importados en BLUE. En la base
quedan con su ID, junto a lo que decide la persona. El original no se toca.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sqlite3
import sys

import blue_cli
import jano_case
from blue_iocs import Watch
from busy import Busy
from blue_store import clean, normalize_ip, now, open_database, parse_id, parse_timezone, visible
from jano_facts import ENGINE, Context, count, logins, watched
from jano_system import actions
from jano_limits import read_limits
from jano_net import clock, network

SHOWN = "noise=0"


# --- Eventos ----------------------------------------------------------------------
class Event:
    __slots__ = ("id", "t", "end", "label", "host", "type", "user", "ip", "result", "proto", "port", "dst", "dport",
                 "name", "method", "path", "status", "out", "back", "packets", "source", "stream", "state", "agent", "location", "message", "app", "login", "notice")

    def __init__(self, row):
        offset = row["clock_offset"]
        self.t = epoch(row["timestamp_utc"], offset)
        self.end = epoch(row["end_utc"], offset) or self.t
        self.id, self.type, self.source = row["id"], row["event_type"], row["source_id"]
        kind = row["kind"]
        self.label = "WEB" if kind == "web" else "LOG" if kind != "pcap" else "DNS" if self.type == "dns" else "PCAP"
        self.host = clean(row["host"]) or ("la web" if kind == "web" else "el equipo") + f" de {visible('SRC', self.source)}"
        self.user, self.ip, self.result, self.proto = clean(row["username"]), row["ip"], row["result"], row["proto"]
        self.port, self.dst, self.dport, self.name = row["src_port"], row["dst_ip"], row["dst_port"], row["name"]
        self.method, self.path, self.status = row["method"], row["path"], row["status"]
        self.out, self.back, self.packets = row["bytes_out"] or 0, row["bytes_in"] or 0, row["packets"] or 0
        self.stream = row["stream"]
        # Solo hace falta el texto de lo que no es un acceso
        self.message = clean(row["message"])[:2000] if self.label == "LOG" and not self.result else ""
        extra = json.loads(row["detail"] or "{}")
        self.state, self.agent, self.location = extra.get("estado", ""), extra.get("agente", ""), extra.get("destino", "")
        self.app, self.login, self.notice = extra.get("protocolo", ""), extra.get("entra", ""), extra.get("aviso", "")


def epoch(stamp, offset=0.0):
    return dt.datetime.fromisoformat(stamp).timestamp() + offset if stamp else None


def iso(seconds):
    return dt.datetime.fromtimestamp(seconds, dt.timezone.utc).isoformat(timespec="microseconds")


def build(events, ctx):
    """Todos los hechos, por hora. Los eventos sin hora fiable no entran."""
    timed = sorted((e for e in events if e.t is not None), key=lambda e: (e.t, e.id))
    facts = [fact for rule in (logins, watched, actions, network) for fact in rule(timed, ctx)]
    facts.sort(key=lambda f: (f.start, f.kind, f.key))
    return facts


# --- Hechos en la base ----------------------------------------------------------------
def signature(db, limits):
    parts = [ENGINE, json.dumps(limits, sort_keys=True)]
    for query in ("SELECT id,records,clock_offset,host FROM sources ORDER BY id", "SELECT id,entries FROM ioc_lists ORDER BY id",
                  "SELECT ip,name FROM host_names ORDER BY ip"):
        parts.append(repr([tuple(row) for row in db.execute(query)]))
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def load(db):
    return [Event(r) for r in db.execute(
        "SELECT e.*,s.kind,s.clock_offset FROM events e JOIN sources s ON s.id=e.source_id ORDER BY e.id")]


def working(db):
    """Aviso mientras se recalcula, con cuántos registros son."""
    total = db.execute("SELECT count(*) FROM events").fetchone()[0]
    return Busy("JANO · ordenando " + f"{total:,} registros".replace(",", "."))


def sync(db):
    """Recalcula los hechos solo si ha cambiado algo de lo que dependen."""
    limits = read_limits()
    mark = signature(db, limits)
    stored = db.execute("SELECT value FROM jano_state WHERE key='signature'").fetchone()
    if stored and stored[0] == mark:
        return False
    db.execute("BEGIN IMMEDIATE")
    try:
        mark = signature(db, limits)
        stored = db.execute("SELECT value FROM jano_state WHERE key='signature'").fetchone()
        if stored and stored[0] == mark:       # otra terminal lo hizo mientras esperaba
            db.rollback()
            return False
        events = load(db)
        names = dict(tuple(r) for r in db.execute("SELECT ip,name FROM host_names"))
        facts = build(events, Context(limits, names, Watch(db)))
        # Lo que ya no sale se borra, salvo que la persona lo haya usado
        db.execute("UPDATE facts SET stale=1")
        for fact in facts:
            values = (ENGINE, fact.kind, iso(fact.start), iso(fact.end), fact.who, clean(fact.text), json.dumps(fact.why, ensure_ascii=False),
                      fact.labels, int(fact.noise and not fact.why), fact.suggestion, json.dumps(fact.clues, ensure_ascii=False), fact.other)
            row = db.execute("SELECT id FROM facts WHERE key=?", (fact.key,)).fetchone()
            if row:
                ident = row[0]
                db.execute("UPDATE facts SET engine=?,kind=?,start_utc=?,end_utc=?,who=?,text=?,why=?,labels=?,noise=?,"
                           "suggestion=?,clues=?,other=?,stale=0 WHERE id=?", (*values, ident))
                db.execute("DELETE FROM fact_events WHERE fact_id=?", (ident,))
            else:
                ident = db.execute("INSERT INTO facts(engine,kind,start_utc,end_utc,who,text,why,labels,noise,suggestion,clues,other,key) "
                                   "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)", (*values, fact.key)).lastrowid
            db.executemany("INSERT OR IGNORE INTO fact_events VALUES(?,?)", ((ident, e.id) for e in fact.events))
        db.execute("DELETE FROM facts WHERE stale=1 AND decision='' AND id NOT IN (SELECT fact_id FROM case_facts) AND id NOT IN (SELECT fact_id FROM case_normal)")
        db.execute("INSERT OR REPLACE INTO jano_state VALUES('clocks',?)", (json.dumps(clocks(db, events, float(limits["MARGEN_RELOJ"]))),))
        db.execute("INSERT OR REPLACE INTO jano_state VALUES('signature',?)", (mark,))
        db.commit()
        return True
    except BaseException:
        db.rollback()
        raise


# --- Relojes y nombres ---------------------------------------------------------------
def clocks(db, events, margin):
    """Ajuste que se propone para cada registro web: {fuente: [desfase, coinciden, total]}."""
    if not any(e.type == "http" for e in events):
        return {}
    found = {}
    for (source,) in db.execute("SELECT id FROM sources WHERE kind='web' ORDER BY id"):
        guess = clock([e for e in events if e.t is not None], source)
        if guess and abs(guess[0]) > margin:
            found[source] = guess
    return found


def proposals(db):
    row = db.execute("SELECT value FROM jano_state WHERE key='clocks'").fetchone()
    return {int(k): v for k, v in json.loads(row[0]).items()} if row else {}


def clock_text(ident, guess):
    shift, same, total = guess
    way = "atrasado" if shift > 0 else "adelantado"
    return f"el reloj de {visible('SRC', ident)} parece ir {abs(shift):g} s {way}: así coinciden {same} de {total} peticiones con la captura"


def set_clock(db, ident, shift):
    current = db.execute("SELECT clock_offset FROM sources WHERE id=?", (ident,)).fetchone()[0]
    with db:
        db.execute("UPDATE sources SET clock_offset=? WHERE id=?", (round(shift, 3), ident))
        record(db, f"reloj de {visible('SRC', ident)}: de {current:+g} a {shift:+g} s")
    sync(db)
    return f"Reloj de {visible('SRC', ident)} ajustado a {shift:+g} s. La hora original no cambia."


def do_clock(db, path, args, zone):
    if not args.words:
        offers = proposals(db)
        for row in db.execute("SELECT id,filename,clock_offset FROM sources ORDER BY id"):
            print(f"{visible('SRC', row['id'])}  {row['filename']}  ajuste {row['clock_offset']:+g} s")
            if row["id"] in offers:
                print(f"  {clock_text(row['id'], offers[row['id']])}\n  Para aceptarlo: urb jano reloj {visible('SRC', row['id'])} aplica")
        return
    ident = blue_cli.ref(db, "sources", args.words[0], "SRC")
    current = db.execute("SELECT clock_offset FROM sources WHERE id=?", (ident,)).fetchone()[0]
    if len(args.words) < 2:
        raise ValueError(f"di cuántos segundos o «aplica»: urb jano reloj {visible('SRC', ident)} +120 (0 lo quita)")
    if fold(args.words[1]) == "aplica":
        if ident not in proposals(db):
            raise ValueError("no hay ningún ajuste que proponer: hacen falta al menos 3 peticiones iguales en la captura y en el registro")
        shift = current + proposals(db)[ident][0]
    elif re.fullmatch(r"[+-]?\d{1,9}(?:\.\d+)?", args.words[1]):
        shift = float(args.words[1])
    else:
        raise ValueError(f"no entiendo el ajuste: {clean(args.words[1])}")
    print(set_clock(db, ident, shift))


def do_name(db, path, args, zone):
    if not args.words:
        for row in db.execute("SELECT * FROM host_names ORDER BY ip"):
            print(f"{row['ip']}  {row['name']}  ({row['origin']})")
        return
    ip = normalize_ip(args.words[0])
    if not ip:
        raise ValueError(f"IP no válida: {clean(args.words[0])}")
    name = clean(args.words[1]).strip()[:60] if len(args.words) > 1 else ""
    with db:
        if name:
            db.execute("INSERT OR REPLACE INTO host_names VALUES(?,?,'puesto a mano')", (ip, name))
        else:
            db.execute("DELETE FROM host_names WHERE ip=?", (ip,))
        record(db, f"nombre de {ip}: {name or 'quitado'}")
    print(f"{ip} se llama ahora {name}" if name else f"{ip} vuelve a salir como IP")


# --- Lo que hace la persona con un hecho ---------------------------------------------------
def do_mark(db, path, args, zone):
    case, row = pick_case(db, args.case), fact(db, args.words[0])
    done = jano_case.mark(db, case, row)
    print(f"{visible('H', row['id'])} {'marcado en' if done else 'deja de estar marcado en'} {visible('C', case)}")


def do_normal(db, path, args, zone):
    case, row = pick_case(db, args.case), fact(db, args.words[0])
    done = jano_case.normal(db, case, row)
    print(f"{visible('H', row['id'])} {'es actividad normal confirmada en' if done else 'deja de ser normal en'} {visible('C', case)}")


def do_rule(db, path, args, zone):
    import vulcano
    row = fact(db, args.words[0])
    rule = vulcano.from_fact(db, row, args.words[1] if len(args.words) > 1 else "")
    print(f"Regla {rule.name} creada como borrador a partir de {visible('H', row['id'])}")
    print("\n".join("  " + line for line in vulcano.describe(rule)))
    print(f"Pruébala con: urb vulcano {rule.name}")


def do_accept(db, path, args, zone):
    case, row = pick_case(db, args.case), fact(db, args.words[0])
    jano_case.decide(db, case, row, "accepted")
    print(f"{visible('H', row['id'])}: aceptada como hipótesis en {visible('C', case)}")


def do_discard(db, path, args, zone):
    case, row = pick_case(db, args.case), fact(db, args.words[0])
    jano_case.decide(db, case, row, "discarded", args.words[1])
    print(f"{visible('H', row['id'])}: sugerencia descartada. El hecho sigue en la línea temporal")


def do_evidence(db, path, args, zone):
    case, row = pick_case(db, args.case), fact(db, args.words[0])
    saved = jano_case.evidence(db, path, case, row, detail(db, row, zone))
    print(f"Guardado en {visible('C', case)}: {', '.join(saved)}")


def do_open(db, path, args, zone):
    print(jano_case.wireshark(db, path, fact(db, args.words[0])))


def do_export(db, path, args, zone):
    case = pick_case(db, args.case)
    text = jano_case.story(db, case, zone, zone_name(zone), coverage(db, zone))
    print(f"Historia de {visible('C', case)} en {jano_case.export(db, path, case, text, args.output)}")


def do_log(db, path, args, zone):
    for row in db.execute("SELECT * FROM jano_log ORDER BY id"):
        print(f"{row['created']}  {row['action']}")


def record(db, action):
    """Lo que cambia la persona y afecta a los hechos queda anotado."""
    db.execute("INSERT INTO jano_log(created,action) VALUES(?,?)", (now(), clean(action)))


def listed(db, everything=False, words="", case=None):
    """Filas de la línea temporal, filtradas por texto o por historia del caso."""
    query = "SELECT f.*, (SELECT count(*) FROM case_facts c WHERE c.fact_id=f.id AND (? IS NULL OR c.case_id=?)) AS marked, " \
            "(SELECT count(*) FROM case_normal n WHERE n.fact_id=f.id AND (? IS NULL OR n.case_id=?)) AS quiet FROM facts f"
    rows = db.execute(query + ("" if everything else f" WHERE {SHOWN} OR decision<>'' OR marked>0 OR quiet>0") + " ORDER BY start_utc,id", (case, case, case, case)).fetchall()
    terms = fold(words).split()
    return [r for r in rows if all(t in fold(f"{r['text']} {r['labels']} {r['suggestion']} {visible('H', r['id'])}") for t in terms)]


def fold(text):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", text.casefold()) if unicodedata.category(c) != "Mn")


# --- Qué cubren los datos ------------------------------------------------------------
# Lo que ningún hecho explica
PLAIN = ("e.result='' AND e.event_type NOT IN ('conn','dns','http','web') "
         "AND NOT EXISTS (SELECT 1 FROM fact_events f JOIN facts h ON h.id=f.fact_id WHERE f.event_id=e.id AND h.stale=0)")


def unexplained(db, words):
    """Identificadores de las líneas sin clasificar que contienen esas palabras."""
    wanted = fold(words).split()
    return [r[0] for r in db.execute(f"SELECT e.id,e.host,e.username,e.message FROM events e WHERE {PLAIN} ORDER BY e.id")
            if all(w in fold(" ".join(map(str, r[1:]))) for w in wanted)]


def coverage(db, zone):
    """Una línea por fuente: tramo, cantidad, y lo que no se ha podido leer o situar."""
    lines, gap, offers = [], float(read_limits()["HUECO_SEGUNDOS"]), proposals(db)
    for source in db.execute("SELECT * FROM sources ORDER BY id"):
        times = [epoch(r[0], source["clock_offset"]) for r in db.execute(
            "SELECT timestamp_utc FROM events WHERE source_id=? AND timestamp_utc IS NOT NULL ORDER BY timestamp_utc", (source["id"],))]
        lost = db.execute("SELECT count(*) FROM events WHERE source_id=? AND timestamp_utc IS NULL", (source["id"],)).fetchone()[0]
        extra = json.loads(source["coverage"] or "{}")
        if extra.get("first"):
            times = sorted(times + [extra["first"] + source["clock_offset"], extra["last"] + source["clock_offset"]])
        text = f"{visible('SRC', source['id'])} {source['filename']} ({source['kind']})"
        text += f" {moment(times[0], zone)} – {moment(times[-1], zone)}" if times else " sin horas"
        text += " · " + (count(extra["packets"], "paquete", "paquetes") if "packets" in extra else count(source["records"], "línea", "líneas"))
        if source["scope"]:
            text += f" · solo {source['scope']}"
        plain = db.execute(f"SELECT count(*) FROM events e WHERE source_id=? AND {PLAIN}", (source["id"],)).fetchone()[0]
        for number, what in ((source["rejected"], "sin leer"), (lost, "sin hora fiable: no salen en la línea temporal"),
                             (plain, "sin clasificar")):
            if number:
                text += f" · {count(number, 'línea', 'líneas')} {what}"
        if extra.get("other"):
            kinds = ", ".join(f"{name} {n}" for name, n in sorted(extra["other"].items(), key=lambda x: (-x[1], x[0]))[:4])
            text += f" · {count(sum(extra['other'].values()), 'paquete', 'paquetes')} sin clasificar ({kinds})"
        if extra.get("cut"):
            text += f" · captura cortada o dañada: {extra['cut']}"
        if source["clock_offset"]:
            text += f" · reloj corregido {source['clock_offset']:+g} s"
        lines.append(text)
        if source["id"] in offers:
            lines.append(f"  {clock_text(source['id'], offers[source['id']])}. Para corregirlo: urb jano reloj {visible('SRC', source['id'])} aplica")
        holes = [(a, b) for a, b in zip(times, times[1:]) if b - a > gap]
        if holes:
            lines.append(f"  {count(len(holes), 'hueco', 'huecos')} sin nada, el mayor {moment(max(holes, key=lambda h: h[1] - h[0])[0], zone)} – "
                         f"{moment(max(holes, key=lambda h: h[1] - h[0])[1], zone)}")
    return lines


def moment(seconds, zone, date=True):
    return dt.datetime.fromtimestamp(seconds, zone).strftime("%d/%m %H:%M:%S" if date else "%H:%M:%S")


def zone_name(zone):
    return "UTC" if zone == dt.timezone.utc else dt.datetime.now(zone).strftime("UTC%z")


# --- Órdenes ---------------------------------------------------------------------------
def show_list(db, args, zone):
    case = pick_case(db, args.case, required=False)
    rows, total = listed(db, args.all, args.filter, case), db.execute("SELECT count(*) FROM facts").fetchone()[0]
    records = db.execute("SELECT count(*) FROM events").fetchone()[0]
    print(f"JANO · {visible('C', case) + ' · ' if case else ''}{count(records, 'registro', 'registros')} → {count(len(rows), 'hecho', 'hechos')}"
          + (f" ({total - len(rows)} más con --todo)" if total > len(rows) and not args.filter else "") + f" · horas en {zone_name(zone)}")
    if not records:
        print("\nTodavía no hay nada que mirar. Importa algo con: urb blue ingest linux|windows <fichero>")
        return
    day = ""
    print()
    for row in rows:
        start = epoch(row["start_utc"])
        today = dt.datetime.fromtimestamp(start, zone).strftime("%d/%m/%Y")
        if today != day:
            print(f"── {today}")
            day = today
        flag = "!" if row["why"] != "[]" else " "
        print(f"{'*' if row['marked'] else 'n' if row['quiet'] else ' '}{moment(start, zone, False)} {flag} {visible('H', row['id'])}  {row['text']}  [{row['labels']}]"
              + ("  (ya no sale con los datos actuales)" if row["stale"] else ""))
        if row["suggestion"] and row["decision"] != "discarded":
            clues = len(json.loads(row["clues"]))
            state = "aceptada como hipótesis" if row["decision"] == "accepted" else count(clues, "indicio", "indicios")
            print(f"               ↳ podría ser: {row['suggestion']} ({state})")
            print(f"               ↳ o también: {row['other']}")
    named = db.execute("SELECT count(*) FROM jano_log").fetchone()[0]
    if named:
        print(f"\n{count(named, 'ajuste tuyo', 'ajustes tuyos')} de relojes o nombres, con su fecha: urb jano historial")
    loose = unexplained(db, args.filter) if args.filter else []
    if loose:
        print(f"\nAdemás, {count(len(loose), 'línea sin clasificar lo menciona', 'líneas sin clasificar lo mencionan')}: "
              + ", ".join(visible("E", i) for i in loose[:5]) + ("…" if len(loose) > 5 else "") + f". Verla: urb blue events show {visible('E', loose[0])}")
    print("\nCubre:")
    for line in coverage(db, zone):
        print("  " + line)
    print("Que algo no salga no significa que no pasara.")


def detail(db, row, zone, events=True):
    """Todo sobre un hecho: por qué llama la atención y de dónde sale."""
    start, end = epoch(row["start_utc"]), epoch(row["end_utc"])
    lines = [f"{visible('H', row['id'])}  {row['text']}",
             f"Cuándo:   {moment(start, zone)}" + (f" – {moment(end, zone)}" if end - start >= 1 else "") + f" ({zone_name(zone)})"]
    why = json.loads(row["why"])
    if why:
        lines.append("Por qué llama la atención:")
        lines += ["  · " + reason for reason in why]
    if row["suggestion"]:
        lines += [f"Podría ser: {row['suggestion']}"] + ["  · " + clue for clue in json.loads(row["clues"])] + [f"O también:  {row['other']}"]
        if row["decision"]:
            lines.append(("Aceptada como hipótesis" if row["decision"] == "accepted" else "Descartada")
                         + (f": {row['reason']}" if row["reason"] else ""))
    cases = [visible("C", r[0]) for r in db.execute("SELECT case_id FROM case_facts WHERE fact_id=? ORDER BY case_id", (row["id"],))]
    if cases:
        lines.append("Marcado en: " + ", ".join(cases))
    quiet = [visible("C", r[0]) for r in db.execute("SELECT case_id FROM case_normal WHERE fact_id=? ORDER BY case_id", (row["id"],))]
    if quiet:
        lines.append("Actividad normal confirmada en: " + ", ".join(quiet))
    if row["stale"]:
        lines.append("Ya no sale con los datos o los límites actuales. Se conserva porque lo habías usado.")
    total = db.execute("SELECT count(*) FROM fact_events WHERE fact_id=?", (row["id"],)).fetchone()[0]
    lines.append(f"Sale de {count(total, 'registro', 'registros')} (JANO {row['engine']})" + (":" if events else ""))
    if not events:
        return lines
    for event in db.execute("SELECT e.*,s.kind,s.filename FROM fact_events f JOIN events e ON e.id=f.event_id JOIN sources s ON s.id=e.source_id "
                            "WHERE f.fact_id=? ORDER BY e.timestamp_utc,e.id LIMIT 20", (row["id"],)):
        lines.append("  " + event_line(event))
    if total > 20:
        lines.append(f"  … y {total - 20} más")
    return lines


def event_line(event):
    where = f"{event['filename']}, paquete {event['packet']}" if event["packet"] else f"{event['filename']}:{event['record']}"
    return f"{visible('E', event['id'])}  {event['timestamp_utc'][11:23] if event['packet'] else event['timestamp_original']}  {clean(event['message'])[:160] or event['event_type']}  ({where})"


def fact(db, value):
    row = db.execute("SELECT f.*,(SELECT count(*) FROM case_facts c WHERE c.fact_id=f.id) AS marked FROM facts f WHERE id=?",
                     (parse_id(value or "", "H"),)).fetchone()
    if row is None:
        raise ValueError(f"no existe el hecho {clean(value)}")
    return row


def pick_case(db, value=None, required=True):
    """El caso pedido o, si no se dice, el abierto más reciente."""
    if value:
        return blue_cli.ref(db, "cases", value, "C")
    row = db.execute("SELECT id FROM cases WHERE status<>'closed' ORDER BY id DESC LIMIT 1").fetchone()
    if row is None and required:
        raise ValueError('no hay ningún caso abierto. Crea uno con: urb blue cases new "título"')
    return row[0] if row else None


class Parser(argparse.ArgumentParser):
    def error(self, message):
        print(f"JANO: no entiendo la orden ({clean(message)}). Míralo en: urb jano --help", file=sys.stderr)
        sys.exit(2)


def do_show(db, path, args, zone):
    row = fact(db, args.words[0])
    print("\n".join(detail(db, row, zone)))
    if args.all:
        print("\nOriginales:\n" + "\n".join(jano_case.originals(db, path, row)))


# orden → (función, cuántas palabras lleva como mínimo y como máximo)
COMMANDS = {"reloj": (do_clock, 0, 2), "nombra": (do_name, 0, 2), "historial": (do_log, 0, 0),
            "marca": (do_mark, 1, 1), "normal": (do_normal, 1, 1), "regla": (do_rule, 1, 2), "acepta": (do_accept, 1, 1), "descarta": (do_discard, 2, 2), "evidencia": (do_evidence, 1, 1),
            "wireshark": (do_open, 1, 1), "exporta": (do_export, 0, 0)}


def main():
    parser = Parser(prog="urb jano", allow_abbrev=False, add_help=False)
    parser.add_argument("words", nargs="*")
    parser.add_argument("--texto", "--text", "-t", action="store_true", dest="text")
    parser.add_argument("--todo", "--all", action="store_true", dest="all")
    parser.add_argument("--filtro", "--filter", default="", dest="filter")
    parser.add_argument("--caso", "--case", default="", dest="case")
    parser.add_argument("--tz", default="UTC")
    parser.add_argument("--output", default="")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    os.umask(0o077)
    zone = parse_timezone(args.tz) or dt.timezone.utc
    action = None
    if args.words:
        first = args.words[0]
        if re.fullmatch(r"[Hh]-\d+", first):
            action, least, most = do_show, 1, 1
        elif re.fullmatch(r"[Cc]-\d+", first) and not args.case and len(args.words) == 1:
            args.case = first
        elif fold(first) in COMMANDS:
            action, least, most = COMMANDS[fold(first)]
            args.words.pop(0)
        else:
            parser.error(first)
        if action and not least <= len(args.words) <= most:
            parser.error("faltan o sobran datos en " + first)
    path = blue_cli.active()
    db = open_database(path / "blue.sqlite3")
    db.row_factory = sqlite3.Row
    try:
        screen = not action and not args.text and sys.stdin.isatty() and sys.stdout.isatty() and os.environ.get("TERM", "dumb") != "dumb"
        with working(db):
            sync(db)
        if action:
            action(db, path, args, zone)
        elif screen:
            import locale
            import jano_tui
            locale.setlocale(locale.LC_ALL, "")
            jano_tui.run(db, path, zone, pick_case(db, args.case, required=False), args.all, args.filter)
        else:
            show_list(db, args, zone)
    finally:
        db.close()


if __name__ == "__main__":
    sys.modules["jano"] = sys.modules["__main__"]     # la pantalla usa este mismo módulo
    try:
        main()
    except BrokenPipeError:
        os._exit(0)
    except (ValueError, OSError, sqlite3.Error, UnicodeError) as error:
        print(f"JANO: {clean(error)}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        sys.exit(130)
