"""Con JANO: qué pasos de la auditoría dejaron rastro y cuáles vio VULCANO.

Cruza la hora y el destino de cada paso con los eventos de los espacios de BLUE
que has vinculado a este laboratorio. Es una coincidencia, no una prueba.
"""
import datetime as dt
import re
from contextlib import closing

import blue_links
import cross

BEFORE, AFTER = 30 * 60, 2 * 60   # se apunta al acabar: se mira sobre todo hacia atrás


def epoch(stamp, offset):
    return dt.datetime.fromisoformat(stamp).timestamp() + offset if stamp else None


def linked(lab):
    """Espacios de BLUE con permiso para leer este laboratorio."""
    found = []
    for space in cross.spaces():
        try:
            if blue_links.may_read(space, lab):
                found.append(space)
        except (OSError, ValueError):
            continue
    return found


def place(node, nodes):
    """(equipo, puerto, ruta) del paso, según de dónde cuelga en el mapa."""
    port = path = ""
    while node:
        if node.kind == "page" and not path:
            path = node.label.split("?")[0]
        if node.kind == "port":
            port = node.port
        if node.kind == "host":
            return node.id, port, path
        node = nodes.get(node.parent)
    return "", port, path


def windows(steps):
    """Cada paso mira desde el anterior, como mucho media hora atrás."""
    last = 0
    for node in sorted(steps, key=lambda n: n.log[-1]["at"]):
        at = node.log[-1]["at"]
        yield node, max(last, at - BEFORE), at + AFTER
        last = at


def traces(lab, nodes):
    """({paso: (estado, texto)}, aviso). Estados: visto, rastro, nada, sin datos."""
    spaces = linked(lab)
    if not spaces:
        return {}, f"Ningún espacio de BLUE puede leer este laboratorio. En BLUE: urb blue link add {blue_links.lab_name(lab)}"
    steps = [n for n in nodes.values() if n.kind == "step" and n.log]
    if not steps:
        return {}, "No hay pasos apuntados que buscar. Se apuntan con n"
    result = {n.id: ("sin datos", "sin datos de esa hora") for n in steps}
    rank = {"sin datos": 0, "nada": 1, "rastro": 2, "visto": 3}
    opened = 0
    for space in spaces:
        db = cross.database(space)
        if db is None:
            continue
        opened += 1
        with closing(db):
            sources = {}
            for row in db.execute("SELECT e.source_id, s.clock_offset, s.kind, min(e.timestamp_utc), max(coalesce(e.end_utc,e.timestamp_utc)) "
                                  "FROM events e JOIN sources s ON s.id=e.source_id WHERE e.timestamp_utc IS NOT NULL GROUP BY e.source_id"):
                sources[row[0]] = (row[1], row[2], epoch(row[3], row[1]), epoch(row[4], row[1]))
            names = {r[1]: r[0] for r in db.execute("SELECT ip,name FROM host_names")}
            for node, start, end in windows(steps):
                host, port, path = place(node, nodes)
                hits, covered = [], False
                for source, (offset, kind, first, final) in sources.items():
                    if final < start or first > end:
                        continue
                    covered = True
                    low, high = (dt.datetime.fromtimestamp(t - offset, dt.timezone.utc).isoformat(timespec="microseconds") for t in (start, end))
                    for event in db.execute("SELECT id,host,dst_ip,dst_port,path FROM events WHERE source_id=? AND timestamp_utc<=? "
                                            "AND coalesce(end_utc,timestamp_utc)>=?", (source, high, low)):
                        # Un registro no siempre dice su equipo; una captura sí
                        there = event["dst_ip"] == host if event["dst_ip"] else names.get(event["host"], event["host"]) == host or kind in ("web", "linux", "windows")
                        if host and not there or port and event["dst_port"] and str(event["dst_port"]) != port:
                            continue
                        if path and path != "/" and kind in ("web", "pcap") and not (event["path"] or "").startswith(path):
                            continue
                        hits.append(event["id"])
                state, text = ("nada", "sin rastro en lo importado") if covered else ("sin datos", "sin datos de esa hora")
                if hits:
                    marks = ",".join("?" * min(len(hits), 900))
                    some = hits[:900]
                    facts = [f"H-{r[0]:03d}" for r in db.execute(f"SELECT DISTINCT f.id FROM fact_events x JOIN facts f ON f.id=x.fact_id "
                                                                 f"WHERE f.stale=0 AND f.decision<>'discarded' AND f.noise=0 AND x.event_id IN ({marks}) ORDER BY f.id", some)]
                    alerts = [(f"A-{r[0]:03d}", re.sub(r"[^\w.-]", "", r[1])) for r in db.execute(
                        f"SELECT DISTINCT a.id,a.rule FROM alert_events x JOIN alerts a ON a.id=x.alert_id "
                        f"WHERE a.status<>'false_positive' AND x.event_id IN ({marks}) ORDER BY a.id", some)]
                    count = f"{len(hits)} registro{'s' if len(hits) > 1 else ''}"
                    state = "visto" if alerts else "rastro"
                    text = (f"detectado: {alerts[0][0]} {alerts[0][1]}" if alerts else "dejó rastro") + f" ({', '.join([*facts[:2], count])} en {space.name})"
                if rank[state] > rank[result[node.id][0]]:
                    result[node.id] = (state, text)
    if not opened:
        return {}, "El espacio vinculado es de otra versión de URB. Ábrelo una vez con: urb jano"
    total = {s: sum(1 for v in result.values() if v[0] == s) for s in rank}
    done = total["visto"] + total["rastro"]
    return result, f"Con rastro: {done} de {len(steps)}. Vistos por VULCANO: {total['visto']}. Coinciden en hora y destino; no es una prueba"
