#!/usr/bin/env python3
"""Lo que hace la persona con los hechos: marcarlos, decidir sobre las
sugerencias, guardarlos como evidencia, contarlos y abrirlos en Wireshark."""
import csv
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import blue_cli
from blue_store import clean, now, visible
from jano_limits import read_limits

MAX_LINES = 5000


# --- Marcar y decidir -----------------------------------------------------------------
def mark(db, case, fact):
    """Pone o quita el hecho de la historia del caso. Devuelve si queda marcado."""
    ident = visible("H", fact["id"])
    with db:
        if db.execute("DELETE FROM case_facts WHERE case_id=? AND fact_id=?", (case, fact["id"])).rowcount:
            blue_cli.history(db, "case", case, f"JANO: {ident} deja de estar marcado")
            return False
        if db.execute("SELECT 1 FROM case_normal WHERE case_id=? AND fact_id=?", (case, fact["id"])).fetchone():
            raise ValueError(f"{ident} está dado por normal: quítaselo antes de marcarlo como parte del incidente")
        db.execute("INSERT INTO case_facts VALUES(?,?,?)", (case, fact["id"], now()))
        blue_cli.history(db, "case", case, f"JANO: marcado {ident} · {fact['text']}")
        return True


def normal(db, case, fact):
    """Pone o quita el hecho como actividad legítima confirmada. VULCANO mide con esto las falsas alarmas."""
    ident = visible("H", fact["id"])
    with db:
        if db.execute("DELETE FROM case_normal WHERE case_id=? AND fact_id=?", (case, fact["id"])).rowcount:
            blue_cli.history(db, "case", case, f"JANO: {ident} deja de ser normal")
            return False
        if db.execute("SELECT 1 FROM case_facts WHERE case_id=? AND fact_id=?", (case, fact["id"])).fetchone():
            raise ValueError(f"{ident} está marcado como parte del incidente: quítale la marca antes de darlo por normal")
        db.execute("INSERT INTO case_normal VALUES(?,?,?)", (case, fact["id"], now()))
        blue_cli.history(db, "case", case, f"JANO: {ident} es actividad normal confirmada")
        return True


def decide(db, case, fact, decision, reason=""):
    """Acepta o descarta la sugerencia de un hecho; '' vuelve a dejarla sin decidir."""
    ident, reason = visible("H", fact["id"]), clean(reason).strip()
    if not fact["suggestion"]:
        raise ValueError(f"{ident} no tiene ninguna sugerencia: es un hecho, no hay nada que aceptar o descartar")
    if decision == "discarded" and not reason:
        raise ValueError("di por qué la descartas")
    if len(reason) > 500:
        raise ValueError("el motivo admite hasta 500 caracteres")
    done = {"accepted": "aceptada como hipótesis", "discarded": f"descartada: {reason}", "": "vuelve a estar sin decidir"}[decision]
    with db:
        db.execute("UPDATE facts SET decision=?,reason=? WHERE id=?", (decision, reason if decision == "discarded" else "", fact["id"]))
        blue_cli.history(db, "case", case, f"JANO: {ident} «podría ser {fact['suggestion']}» {done}")


# --- Volver al original ------------------------------------------------------------------
def fact_events(db, fact):
    return db.execute("SELECT e.*,s.kind,s.filename,s.snapshot,s.sha256,s.clock_offset FROM fact_events f JOIN events e ON e.id=f.event_id "
                      "JOIN sources s ON s.id=e.source_id WHERE f.fact_id=? ORDER BY e.timestamp_utc,e.id", (fact["id"],)).fetchall()


def original(path, source, verify=False):
    """Copia de solo lectura que guardó BLUE."""
    from blue_store import fingerprint
    file = path / "sources" / source["snapshot"]
    if not re.fullmatch(r"[0-9a-f]{64}\.source", source["snapshot"]) or file.is_symlink() or not file.is_file():
        raise ValueError(f"falta la copia original de {source['filename']}")
    if verify and fingerprint(file) != source["sha256"]:
        raise ValueError(f"la copia de {source['filename']} no coincide con su huella: no la uso como evidencia")
    return file


def raw_lines(file, kind, records):
    """Las líneas originales, sin interpretar, de los registros pedidos."""
    wanted, last, found = set(records), max(records), {}
    with open(file, encoding="utf-8-sig", errors="surrogateescape", newline="") as source:
        if kind == "windows":
            # Un registro CSV puede ocupar varias líneas
            kept = []

            def feed():
                for line in source:
                    kept.append(line)
                    yield line
            for number, _ in enumerate(csv.reader(feed()), 1):
                if number in wanted:
                    found[number] = "".join(kept).rstrip("\r\n")
                kept.clear()
                if number >= last:
                    break
        else:
            for number, line in enumerate(source, 1):
                if number in wanted:
                    found[number] = line.rstrip("\r\n")
                if number >= last:
                    break
    return found


def by_source(events):
    groups = {}
    for event in events:
        groups.setdefault(event["source_id"], []).append(event)
    return groups.values()


def originals(db, path, fact, limit=40):
    """Líneas para la pantalla: registros tal cual y resumen de los paquetes."""
    import blue_pcap
    lines = []
    for events in by_source(fact_events(db, fact)):
        first = events[0]
        file = original(path, first)
        lines.append(f"{first['filename']}:")
        if first["kind"] != "pcap":
            for number, text in raw_lines(file, first["kind"], [e["record"] for e in events[:limit]]).items():
                lines.append(f"  {number}: {clean(text)}")
            if len(events) > limit:
                lines.append(f"  … y {len(events) - limit} líneas más")
            continue
        streams = list({e["stream"] or e["packet"]: e for e in events}.values())
        shown = blue_pcap.packets(file, packet_filter(streams[:4]), limit, 60)
        lines += ["  " + text for text in shown]
        if len(streams) > 4 or len(shown) == limit:
            lines.append(f"  … esto es el principio de {len(streams)} conexiones o consultas. En Wireshark se ven todas: urb jano wireshark {visible('H', fact['id'])}")
    return lines


def packet_filter(events):
    """Filtro de Wireshark con los paquetes de un hecho, sin pasarse de largo."""
    streams, frames = {"tcp": set(), "udp": set()}, set()
    for event in events:
        kind, _, value = event["stream"].partition(":")
        if kind in streams and value.isdigit():
            streams[kind].add(int(value))
        elif event["event_type"] == "dns" or not event["stream"]:
            frames.add(event["packet"])
    parts = [f"{kind}.stream in {{{','.join(map(str, sorted(v)))}}}" for kind, v in streams.items() if v]
    if frames:
        parts.append(f"frame.number in {{{','.join(map(str, sorted(frames)))}}}")
    text = " || ".join(parts)
    if parts and len(text) <= 4000 and not any(e["stream"].startswith("icmp") for e in events):
        return text
    # Demasiadas conexiones (un escaneo): por equipos y tramo
    ips, ends = sorted({e["ip"] for e in events}), [stamp(e["end_utc"] or e["timestamp_utc"]) for e in events]
    side = lambda ip: f"{'ipv6' if ':' in ip else 'ip'}.addr == {ip}"
    where = f"({' || '.join(map(side, ips[:20]))}) && " if len(ips) <= 20 else ""
    return f"{where}frame.time_epoch >= {stamp(events[0]['timestamp_utc']) - 0.001:.6f} && frame.time_epoch <= {max(ends) + 1:.6f}"


def stamp(text):
    return dt.datetime.fromisoformat(text).timestamp()


def wireshark(db, path, fact):
    """Abre la captura en el primer paquete del hecho. Devuelve el mensaje."""
    events = [e for e in fact_events(db, fact) if e["kind"] == "pcap"]
    if not events:
        raise ValueError(f"{visible('H', fact['id'])} sale de registros, no de una captura: no hay nada que abrir en Wireshark")
    program = os.environ.get("URB_WIRESHARK") or shutil.which("wireshark")
    if not program or not shutil.which(program):
        raise ValueError("no encuentro wireshark (sudo apt install wireshark)")
    if not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        raise ValueError("Wireshark necesita un escritorio y aquí no hay ninguno")
    events = [e for e in events if e["source_id"] == events[0]["source_id"]]
    subprocess.Popen([program, "-n", "-r", str(original(path, events[0])), "-g", str(events[0]["packet"]), "-Y", packet_filter(events)],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return f"Wireshark se abre en el paquete {events[0]['packet']} de {events[0]['filename']}"


# --- Evidencia -----------------------------------------------------------------------------
def evidence(db, path, case, fact, detail):
    """Guarda en el caso el hecho y sus paquetes o líneas originales, con su huella."""
    import blue_pcap
    ident, saved = visible("H", fact["id"]), []
    events = fact_events(db, fact)
    if not events:
        raise ValueError(f"{ident} ya no tiene registros detrás")
    with tempfile.TemporaryDirectory(prefix=".jano-", dir=path) as folder:
        folder = Path(folder)
        for group in by_source(events):
            first = group[0]
            file = original(path, first, verify=True)
            if first["kind"] == "pcap":
                target = folder / f"{ident}-{visible('SRC', first['source_id'])}.pcapng"
                for line in blue_pcap.run(["-r", str(file), "-Y", packet_filter(group), "-w", str(target)], float(read_limits()["TSHARK_SEGUNDOS"])):
                    if isinstance(line, tuple) and not target.is_file():
                        raise ValueError(f"tshark no ha podido separar los paquetes ({line[1]})")
            else:
                target = folder / f"{ident}-{visible('SRC', first['source_id'])}.log"
                lines = raw_lines(file, first["kind"], [e["record"] for e in group[:MAX_LINES]])
                with open(target, "w", encoding="utf-8", errors="surrogateescape", newline="") as out:
                    out.writelines(text + "\n" for text in lines.values())
            saved.append(target)
        note = folder / f"{ident}.md"
        sources = "\n".join(f"- {visible('SRC', g[0]['source_id'])} `{clean(g[0]['filename'])}`, SHA-256 `{g[0]['sha256']}`"
                            + (f", {len(g)} registros (se guardan los primeros {MAX_LINES})" if g[0]["kind"] != "pcap" and len(g) > MAX_LINES else "") for g in by_source(events))
        note.write_text("\n".join(detail) + f"\n\nOriginales:\n{sources}\n", encoding="utf-8")
        for file in (note, *saved):
            blue_cli.add_evidence(db, path, case, file, file.name)
    return [file.name for file in (note, *saved)]


# --- Historia del caso -----------------------------------------------------------------------
def escape(text):
    return re.sub(r"([\\`*_\[\]<>|#])", r"\\\1", clean(text))


def story(db, case, zone, label, coverage):
    """Markdown con lo marcado, las hipótesis aceptadas y lo que cubren los datos."""
    row = db.execute("SELECT * FROM cases WHERE id=?", (case,)).fetchone()
    show = lambda text: dt.datetime.fromtimestamp(stamp(text), zone).strftime("%d/%m/%Y %H:%M:%S")
    lines = [f"# {visible('C', case)} · {escape(row['title'])}", "", f"Estado: {row['status']}. Horas en {label}.", "", "## Qué pasó", ""]
    facts = db.execute("SELECT f.* FROM facts f JOIN case_facts c ON c.fact_id=f.id WHERE c.case_id=? ORDER BY f.start_utc,f.id", (case,)).fetchall()
    if not facts:
        lines += ["Todavía no hay ningún hecho marcado.", ""]
    for fact in facts:
        lines.append(f"- **{show(fact['start_utc'])}** {escape(fact['text'])} ({visible('H', fact['id'])}, {fact['labels']})")
        lines += [f"  - Llama la atención porque {escape(reason)}." for reason in json.loads(fact["why"])]
        if fact["stale"]:
            lines.append("  - No sale con los datos o los límites actuales; se marcó antes.")
    # Una sugerencia solo aparece si se aceptó, y como hipótesis
    accepted = [f for f in facts if f["decision"] == "accepted"]
    if accepted:
        lines += ["", "## Hipótesis", "", "No están demostradas. Son explicaciones posibles que se han aceptado al revisar los hechos.", ""]
        for fact in accepted:
            lines.append(f"- {visible('H', fact['id'])}: podría ser **{escape(fact['suggestion'])}**.")
            lines += [f"  - {escape(clue)}" for clue in json.loads(fact["clues"])]
            lines.append(f"  - Otra explicación: {escape(fact['other'])}.")
    notes = db.execute("SELECT created,text FROM case_notes WHERE case_id=? ORDER BY id", (case,)).fetchall()
    if notes:
        lines += ["", "## Notas", ""] + [f"- {show(n['created'])} {escape(n['text'])}" for n in notes]
    files = db.execute("SELECT filename,sha256 FROM evidence WHERE case_id=? ORDER BY id", (case,)).fetchall()
    if files:
        lines += ["", "## Evidencias", ""] + [f"- {escape(e['filename'])}, SHA-256 `{e['sha256']}`" for e in files]
    lines += ["", "## Qué cubren los datos", ""] + [f"- {escape(line.strip())}" for line in coverage]
    lines += ["", "Que algo no salga no significa que no pasara.", "", "## Para repetirlo", ""]
    for source in db.execute("SELECT * FROM sources ORDER BY id"):
        lines.append(f"- {visible('SRC', source['id'])} {escape(source['filename'])}, SHA-256 `{source['sha256']}`" + (f", {source['tool']}" if source["tool"] else ""))
    for entry in db.execute("SELECT * FROM ioc_lists ORDER BY id"):
        lines.append(f"- Lista {escape(entry['filename'])}, importada el {show(entry['imported_at'])}, SHA-256 `{entry['sha256']}`")
    for change in db.execute("SELECT * FROM jano_log ORDER BY id"):
        lines.append(f"- {show(change['created'])} {escape(change['action'])}")
    from jano_facts import ENGINE
    return "\n".join(lines + [f"- Motor de hechos de JANO, versión {ENGINE}", ""])


def export(db, path, case, text, output=""):
    """Escribe sin pisar nada; por defecto en reports/ del workspace."""
    if output:
        target = Path(output).expanduser()
    else:
        folder = path / "reports"
        folder.mkdir(mode=0o700, exist_ok=True)
        if folder.is_symlink():
            raise ValueError("reports no puede ser un enlace")
        target = folder / f"{visible('C', case)}-{dt.datetime.now().strftime('%Y%m%d-%H%M%S')}.md"
        for number in range(2, 100):
            if not target.exists():
                break
            target = target.with_name(f"{target.stem.split('_')[0]}_{number}.md")
    try:
        with open(target, "x", encoding="utf-8", newline="\n") as out:
            out.write(text)
    except FileExistsError:
        raise ValueError(f"ya existe {target}; elige otro nombre") from None
    return target
