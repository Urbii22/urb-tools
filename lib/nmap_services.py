#!/usr/bin/env python3
# =============================================================================
#  lib/nmap_services.py — Inventario de servicios a partir del XML de nmap
#  Solo biblioteca estándar (xml.etree). Solo lee ficheros: sin red.
#
#  Entrada (stdin), una línea por escaneo:  S-001<TAB>epoch<TAB>/ruta/al.xml
#  Salida (stdout), formato de la caché <lab>/scans/.services:
#    #scan<TAB>S-001<TAB>ok|partial|incomplete|invalid|missing<TAB>hosts<TAB>detalle
#    svc<TAB>host<TAB>proto<TAB>port<TAB>state<TAB>service<TAB>product<TAB>version
#       <TAB>extrainfo<TAB>hostname<TAB>last_scan<TAB>last_epoch<TAB>last_quality
#       <TAB>first_scan<TAB>first_epoch<TAB>history
#
#  Reglas:
#   - Clave única: host + protocolo + puerto (sin duplicados entre escaneos).
#   - Vale la observación MÁS RECIENTE de esa clave (por hora del escaneo y,
#     a igualdad, por ID). Si un escaneo posterior no incluye el puerto, NO se
#     interpreta como cerrado: simplemente no hay observación nueva.
#   - El historial guarda todas las observaciones (escaneo:estado).
#   - XML truncado: se conservan los hosts completos leídos antes del error
#     (calidad "partial"); un XML sin <finished> es "incomplete". Un fichero
#     roto nunca afecta a los demás.
#   - Si nmap comprobó versiones y solo supone el servicio por el número de
#     puerto, el nombre lleva «?», como en su propia salida (ssh?).
#   - script<TAB>host<TAB>proto<TAB>port<TAB>scan<TAB>id<TAB>salida: lo que dijo cada
#     script (proto y port vacíos si es del equipo). Es texto de la víctima.
#   - Lo que nmap no informa queda vacío (se muestra como desconocido).
# =============================================================================
import re
import sys
import xml.etree.ElementTree as ET


def clean(value):
    """Texto de una línea, sin tabuladores ni caracteres de control."""
    if value is None:
        return ""
    return "".join(ch if ch.isprintable() and ch != "\t" else " " for ch in str(value)).strip()


MAX_OUTPUT = 4000
VERSIONS = re.compile(r"(?:^|\s)-(?:A|s[A-Zn]*V[A-Zn]*)(?:\s|$)")
# Salen en el detalle, pero no en el resumen: casi nunca dicen nada útil
ROUTINE = {"ssh-hostkey", "ssl-date", "ssl-cert", "tls-alpn", "tls-nextprotoneg", "http-server-header", "clock-skew", "smb2-time", "nbstat"}


def pack(text):
    """Salida de un script en una línea, sin controles de terminal."""
    lines = []
    for line in str(text or "")[:MAX_OUTPUT].splitlines():
        if body := clean(line):
            lines.append(" " * min(8, len(line) - len(line.lstrip())) + body.replace("\\", "\\\\"))
    return "\\n".join(lines)


def unpack(text):
    return [part.replace("\0", "\\") for part in text.replace("\\\\", "\0").split("\\n")]


def read_scripts(elem, host):
    """(proto, puerto, script, salida) de un equipo."""
    for port in elem.findall("ports/port"):
        for script in port.findall("script"):
            yield clean(port.get("protocol", "")), clean(port.get("portid", "")), clean(script.get("id", "")), pack(script.get("output"))
    for script in elem.findall("hostscript/script"):
        yield "", "", clean(script.get("id", "")), pack(script.get("output"))


def host_info(host):
    addr, hostname = "", ""
    for a in host.findall("address"):
        t = a.get("addrtype", "")
        if t in ("ipv4", "ipv6"):
            addr = a.get("addr", "")
            if t == "ipv4":
                break
    if not addr:
        a = host.find("address")
        if a is not None:
            addr = a.get("addr", "")
    hn = host.find("hostnames/hostname")
    if hn is not None:
        hostname = hn.get("name", "")
    return clean(addr), clean(hostname)


def parse_scan(path, observed_hosts=None, scripts=None):
    """Devuelve (calidad, observaciones, detalle). Nunca lanza excepciones."""
    obs = []
    finished = False
    failed = False
    root_ok = versions = False
    hosts = 0
    try:
        for event, elem in ET.iterparse(path, events=("start", "end")):
            if event == "start" and elem.tag == "nmaprun":
                root_ok = True
                versions = bool(VERSIONS.search(elem.get("args", "")))
            if event != "end":
                continue
            if elem.tag == "finished":
                finished = True
                failed = elem.get("exit", "success") != "success"
            elif elem.tag == "host":
                hosts += 1
                addr, hostname = host_info(elem)
                if observed_hosts is not None and addr:
                    observed_hosts.add(addr)
                if scripts is not None and addr:
                    scripts += [(addr, *found) for found in read_scripts(elem, addr) if found[2] and found[3]]
                for p in elem.findall("ports/port"):
                    st = p.find("state")
                    sv = p.find("service")
                    name = clean(sv.get("name", "") if sv is not None else "")
                    if name and versions and sv.get("method") == "table" and st is not None and st.get("state") == "open":
                        name += "?"
                    obs.append({
                        "host": addr,
                        "hostname": hostname,
                        "proto": clean(p.get("protocol", "")),
                        "port": clean(p.get("portid", "")),
                        "state": clean(st.get("state", "") if st is not None else ""),
                        "service": name,
                        "product": clean(sv.get("product", "") if sv is not None else ""),
                        "version": clean(sv.get("version", "") if sv is not None else ""),
                        "extrainfo": clean(sv.get("extrainfo", "") if sv is not None else ""),
                    })
                elem.clear()
    except FileNotFoundError:
        return "missing", [], "XML file not found"
    except ET.ParseError as exc:
        if not root_ok:
            return "invalid", [], "not a valid nmap XML (%s)" % clean(exc)
        return "partial", obs, "XML truncated or damaged (%s); %d host(s) recovered" % (clean(exc), hosts)
    except OSError as exc:
        return "invalid", [], "cannot read XML (%s)" % clean(exc)
    if not root_ok:
        return "invalid", [], "not an nmap XML"
    if not finished:
        return "incomplete", obs, "scan did not finish (no <finished>); %d host(s) read" % hosts
    if failed:
        return "incomplete", obs, "nmap reported a failed scan; %d host(s) read" % hosts
    return "ok", obs, "%d host(s)" % hosts


def main():
    scans = []
    for line in sys.stdin:
        parts = line.rstrip("\n").split("\t")
        if len(parts) != 3:
            continue
        sid, epoch, path = parts
        try:
            epoch = int(epoch)
        except ValueError:
            epoch = 0
        try:
            num = int(sid.split("-", 1)[1])
        except (IndexError, ValueError):
            continue
        scans.append((epoch, num, sid, path))
    scans.sort()

    inventory, said = {}, {}
    out = sys.stdout
    for epoch, _num, sid, path in scans:
        observed_hosts, scripts = set(), []
        quality, observations, detail = parse_scan(path, observed_hosts, scripts)
        for host, proto, port, ident, output in scripts:
            said[(host, proto, port, ident)] = (sid, output)      # vale lo último que dijo
        hosts = len(observed_hosts)
        out.write("#scan\t%s\t%s\t%d\t%s\n" % (sid, quality, hosts, clean(detail)))
        for host in sorted(observed_hosts):
            out.write("#host\t%s\t%s\n" % (sid, host))
        for o in observations:
            if not o["host"] or not o["port"] or not o["proto"]:
                continue
            key = (o["host"], o["proto"], o["port"])
            entry = inventory.get(key)
            if entry is None:
                entry = {"first_scan": sid, "first_epoch": epoch, "history": []}
                inventory[key] = entry
            # Orden cronológico: la última observación procesada es la más reciente
            entry.update(o)
            entry["last_scan"] = sid
            entry["last_epoch"] = epoch
            entry["last_quality"] = quality
            entry["history"].append("%s:%s" % (sid, o["state"] or "unknown"))

    def sort_key(item):
        (host, proto, port), _e = item
        try:
            p = int(port)
        except ValueError:
            p = 0
        return (host, proto, p)

    for (host, proto, port), e in sorted(inventory.items(), key=sort_key):
        out.write("\t".join([
            "svc", host, proto, port, e["state"], e["service"], e["product"], e["version"],
            e["extrainfo"], e["hostname"], e["last_scan"], str(e["last_epoch"]), e["last_quality"],
            e["first_scan"], str(e["first_epoch"]), " ".join(e["history"]),
        ]) + "\n")
    for (host, proto, port, ident), (sid, output) in sorted(said.items()):
        out.write("\t".join(("script", host, proto, port, sid, ident, output)) + "\n")
    return 0


def scripts(cache, **want):
    """[(campos, líneas)] de los scripts guardados que cumplen todo lo que se pide."""
    found = []
    with open(cache, encoding="utf-8", errors="replace") as lines:
        for line in lines:
            field = line.rstrip("\n").split("\t")
            if field[0] == "script" and len(field) == 7:
                row = dict(zip(("host", "proto", "port", "scan", "script"), field[1:6]))
                if all(row[key] == value for key, value in want.items()):
                    found.append((row, unpack(field[6])))
    return found


def gist(lines, width):
    """Lo que dice un script en una línea: sin los títulos que van solos."""
    body = [line.strip() for line in lines if line.strip() and not line.strip().endswith(":")] or [line.strip() for line in lines]
    text = " · ".join(body[:4]) + (" …" if len(body) > 4 else "")
    return text if len(text) <= width else text[:width - 1] + "…"


def show(mode, cache, *args):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if mode == "summary":
        scan, width = args[0], max(40, int(args[1]))
        for row, lines in scripts(cache, scan=scan):
            if row["script"] not in ROUTINE:
                where = f"{row['port']}/{row['proto']}" if row["port"] else "host"
                head = f"  {where:<10} {row['script']}: "
                print(head + gist(lines, max(20, width - len(head))))
    else:
        for row, lines in scripts(cache, host=args[0], proto=args[1], port=args[2]):
            print(f"  {row['script']} ({row['scan']})")
            for line in lines:
                print("    " + line)
    return 0


if __name__ == "__main__":
    sys.exit(show(*sys.argv[1:]) if len(sys.argv) > 1 else main())
