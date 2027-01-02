#!/usr/bin/env python3
"""Capturas de red para BLUE: tshark entiende los protocolos y aquí se agrupan.

Los paquetes se leen de uno en uno y se convierten en conexiones, consultas DNS
y peticiones web. Nunca se guarda el contenido de un formulario ni los valores
de los parámetros de una dirección: pueden llevar contraseñas.
"""
import datetime as dt
import ipaddress
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import threading
from collections import Counter, OrderedDict, defaultdict, deque
from urllib.parse import unquote_plus

from blue_store import clean, normalize_ip, parse_time

FIELDS = ("frame.number", "frame.time_epoch", "frame.protocols", "ip.src", "ip.dst", "ipv6.src", "ipv6.dst",
          "tcp.stream", "udp.stream", "tcp.srcport", "tcp.dstport", "udp.srcport", "udp.dstport", "tcp.flags", "tcp.len", "udp.length",
          "tcp.analysis.retransmission", "icmp.type", "icmpv6.type", "dns.id", "dns.flags.response", "dns.flags.rcode",
          "dns.qry.name", "dns.a", "dns.aaaa", "tls.handshake.extensions_server_name", "http.request.method", "http.request.uri",
          "http.host", "http.user_agent", "http.response.code", "http.location", "http.content_length",
          "dhcp.option.hostname", "dhcp.option.requested_ip_address", "dhcp.ip.client",
          "ftp.request.command", "ftp.request.arg", "ftp.response.code", "ftp.response.arg")
SEP = "\x1f"                       # separa los valores repetidos de un campo
PLAIN = {"eth", "ethertype", "ip", "ipv6", "tcp", "udp", "data", "vlan", "sll", "raw", "_ws.short", "_ws.malformed", "data-text-lines"}


def tshark():
    path = os.environ.get("URB_TSHARK") or shutil.which("tshark")
    if not path or not shutil.which(path):
        raise ValueError("para leer capturas hace falta tshark (sudo apt install tshark). JANO sigue funcionando con los registros")
    return path


def version():
    """Versión de tshark, para poder repetir el análisis."""
    result = subprocess.run([tshark(), "--version"], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30, check=False)
    match = re.search(r"\d+\.\d+(?:\.\d+)?", result.stdout)
    return "tshark " + (match[0] if match else "sin versión")


def run(arguments, seconds):
    """Da las líneas de tshark una a una. Sin root, sin nombres y con tiempo máximo."""
    program = tshark()
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        raise ValueError("no leo capturas como root: ejecuta urb con tu usuario")
    # Carpeta de configuración vacía: ni perfiles ni extensiones Lua del usuario
    with tempfile.TemporaryDirectory(prefix="urb-jano-") as empty, tempfile.TemporaryFile() as errors:
        env = {**os.environ, "WIRESHARK_CONFIG_DIR": empty, "LC_ALL": "C.UTF-8", "TZ": "UTC"}
        process = subprocess.Popen([program, "-n", *arguments], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=errors,
                                   env=env, start_new_session=True)
        late = threading.Event()

        def stop():
            late.set()
            kill(process)
        timer = threading.Timer(seconds, stop)
        timer.start()
        try:
            for line in process.stdout:
                yield line.decode("utf-8", "replace").rstrip("\r\n")
            code = process.wait()
            if late.is_set():
                raise ValueError(f"tshark ha pasado de {seconds:g} segundos. Quédate con un tramo o una IP, o sube TSHARK_SEGUNDOS en jano.conf")
            if code:
                errors.seek(0)
                reason = [l for l in errors.read(4000).decode("utf-8", "replace").splitlines() if l.strip()]
                yield None, clean(reason[-1])[:200] if reason else f"código {code}"
        finally:
            timer.cancel()
            kill(process)
            process.stdout.close()
            process.wait()


def kill(process):
    if process.poll() is None:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            process.kill()


# --- Tramo o IP ------------------------------------------------------------------
class Scope:
    def __init__(self, ip="", since="", until="", tz=None):
        self.ip = ""
        if ip:
            self.ip = normalize_ip(ip)
            if not self.ip:
                raise ValueError(f"IP no válida: {clean(ip)}")
        self.since, self.until = (self._time(v, tz) if v else None for v in (since, until))
        if self.since and self.until and self.since >= self.until:
            raise ValueError("el tramo termina antes de empezar")

    @staticmethod
    def _time(value, tz):
        stamp = parse_time(value, tz or dt.timezone.utc)
        if not stamp:
            raise ValueError(f"hora no válida: {clean(value)} (ejemplo: 2026-11-12T10:00)")
        return dt.datetime.fromisoformat(stamp).timestamp()

    def filter(self):
        parts = []
        if self.ip:
            parts.append(f"{'ipv6' if ':' in self.ip else 'ip'}.addr == {self.ip}")
        if self.since:
            parts.append(f"frame.time_epoch >= {self.since:.6f}")
        if self.until:
            parts.append(f"frame.time_epoch < {self.until:.6f}")
        return " && ".join(parts)

    def __str__(self):
        show = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%d/%m/%Y %H:%M:%S")
        parts = [self.ip] if self.ip else []
        if self.since or self.until:
            parts.append(f"{'desde ' + show(self.since) if self.since else ''}{' ' if self.since and self.until else ''}"
                         f"{'hasta ' + show(self.until) if self.until else ''} UTC")
        return ", ".join(parts)


# --- Paquetes → conexiones, consultas y peticiones ------------------------------------
def safe_path(uri):
    """Ruta y nombres de los parámetros, sin sus valores."""
    uri = re.sub(r"^[a-zA-Z][a-zA-Z0-9+.-]*://[^/?#]*", "", clean(uri)) or "/"
    path, _, query = uri.partition("?")
    path = path.split("#")[0].split(";")[0] or "/"
    names = [p.split("=", 1)[0][:40] for p in query.split("#")[0].split("&") if "=" in p]
    return path[:300] + ("?" + "&".join(dict.fromkeys(names))[:200] if names else "")


# Órdenes que se reconocen dentro de un parámetro. Las que también son palabras
# corrientes en inglés (find, more, type…) solo cuentan con un argumento de orden
ORDER = re.compile(r"(?:[;|&\n`]|\$\()\s*(?:/(?:usr/)?s?bin/)?(?:(?:cat|ls|id|whoami|uname|pwd|nc|ncat|netcat|wget|curl|bash|sh|python\d?|perl|php|ping|ifconfig|netstat|"
                   r"tail|grep|awk|sed|chmod|nslookup|ipconfig|powershell|cmd)(?=[\s;|&`)<>]|$)|(?:head|find|less|more|echo|type|dir|ip|ps|rm|cp|mv|tac|nl)\s+[-/.$'\"\w]*[-/.$])", re.I)
SYSTEM_FILE = re.compile(r"/etc/(?:passwd|shadow|hosts|group)\b|/proc/self/|(?:\.\.[/\\]){2}|\bwin\.ini\b|\bboot\.ini\b", re.I)


def notice(uri):
    """Qué lleva dentro una dirección, sin guardar el valor: «orden», «fichero» o ''."""
    path, _, query = str(uri)[:8000].partition("?")
    found = ""
    for value in [path, *(p.partition("=")[2] or p for p in query.split("&"))]:
        value = unquote_plus(unquote_plus(value))      # dos veces: a menudo va doblemente codificado
        if ORDER.search(value):
            return "orden"
        if SYSTEM_FILE.search(value):
            found = "fichero"
    return found


def safe_agent(text):
    return clean(text)[:200]


def integer(text):
    try:
        return int(text, 0)
    except ValueError:
        return None


class Reader:
    """Recibe paquetes por orden y acumula eventos."""

    def __init__(self):
        self.conns, self.queries, self.done = OrderedDict(), {}, []
        self.requests, self.known, self.names = defaultdict(deque), {}, {}
        self.other, self.packets, self.first, self.last, self.ends = Counter(), 0, None, None, set()
        self.passive = {}              # puertos que un FTP abre para un solo envío: (equipo, puerto) → hora

    def feed(self, line):
        row = dict(zip(FIELDS, line.split("\t")))
        get = lambda key: row.get(key, "").split(SEP, 1)[0]
        stamp = when(get("frame.time_epoch"))
        number = integer(get("frame.number"))
        if stamp is None or number is None:
            return False
        self.packets += 1
        self.first = stamp if self.first is None else min(self.first, stamp)
        self.last = stamp if self.last is None else max(self.last, stamp)
        layers = row.get("frame.protocols", "").split(":")
        src = normalize_ip(get("ip.src") or get("ipv6.src"))
        dst = normalize_ip(get("ip.dst") or get("ipv6.dst"))
        proto = next((p for p in ("icmp", "icmpv6", "tcp", "udp") if p in layers), "")
        if not src or not dst or not proto:
            self.other[next((p for p in reversed(layers) if p not in PLAIN), layers[-1] or "otros")] += 1
            return True
        if proto.startswith("icmp"):
            self.icmp(proto, integer(get(proto + ".type")), number, stamp, src, dst)
            return True
        sport, dport = integer(get(proto + ".srcport")), integer(get(proto + ".dstport"))
        stream = get(proto + ".stream")
        if sport is None or dport is None or not stream:
            self.other[proto] += 1
            return True
        conn, way = self.conn(proto, stream, integer(get("tcp.flags")) or 0, number, stamp, src, sport, dst, dport)
        size = integer(get("tcp.len")) if proto == "tcp" else max(0, (integer(get("udp.length")) or 8) - 8)
        repeated = bool(get("tcp.analysis.retransmission"))
        conn["packets"] += 1
        conn["end"] = max(conn["end"], stamp)
        conn["repeated"] += repeated
        if not repeated:
            conn[way] += size or 0
        app = next((p for p in reversed(layers) if p in ("tls", "http", "http2", "dns", "mdns", "llmnr", "quic", "ssh", "smb", "smb2", "smtp", "ftp",
                                                         "rdp", "tpkt", "kerberos", "ldap", "dhcp", "ntp", "ssdp", "nbns", "imap", "pop", "telnet", "mysql", "krb4")), "")
        conn["app"] = app or conn["app"]
        if get("tls.handshake.extensions_server_name"):
            conn["name"], conn["seen"] = host_name(get("tls.handshake.extensions_server_name")), "TLS"
        if get("dhcp.option.hostname"):
            ip = normalize_ip(get("dhcp.option.requested_ip_address")) or normalize_ip(get("dhcp.ip.client"))
            if ip and ip != "0.0.0.0":
                self.names[ip] = clean(get("dhcp.option.hostname"))[:60]
        if get("dns.qry.name") and app == "dns":
            self.dns(row, get, number, stamp, src, sport, dst, dport)
        if app == "ftp":
            self.ftp(get, conn, stamp)
        self.http(row, conn, way, number, stamp, stream)
        return True

    def ftp(self, get, conn, stamp):
        """Entradas anónimas y puertos de datos. De otros usuarios y de la clave no se guarda nada."""
        command, code, text = get("ftp.request.command").upper(), get("ftp.response.code"), get("ftp.response.arg")
        if command == "USER":
            conn["asked"] = get("ftp.request.arg").strip().lower() in ("anonymous", "ftp")
        elif code == "230" and conn.get("asked"):
            conn["login"] = "anonymous"
        elif code == "227" and (m := re.search(r"(\d{1,3}),(\d{1,3})\)?\.?\s*$", text)):
            self.passive[(conn["b"][0], int(m[1]) * 256 + int(m[2]))] = stamp
        elif code == "229" and (m := re.search(r"\|(\d{1,5})\|", text)):
            self.passive[(conn["b"][0], int(m[1]))] = stamp

    def conn(self, proto, stream, flags, number, stamp, src, sport, dst, dport):
        key = f"{proto}:{stream}"
        conn = self.conns.get(key)
        if conn is None:
            # Quien abre es el que manda SYN; sin él, el puerto bajo es el servidor
            begins = proto != "tcp" or bool(flags & 0x02)
            turned = flags & 0x12 == 0x12 if proto == "tcp" and flags & 0x02 else sport < 1024 <= dport
            # Paquetes sueltos de una conexión que ya se vio: mandan sus papeles
            if not begins and ((src, sport), (dst, dport)) in self.ends:
                turned = False
            elif not begins and ((dst, dport), (src, sport)) in self.ends:
                turned = True
            a, b = ((dst, dport), (src, sport)) if turned else ((src, sport), (dst, dport))
            self.ends.add((a, b))
            conn = self.conns[key] = {"begins": begins, "proto": proto, "stream": key, "packet": number, "start": stamp, "end": stamp, "a": a, "b": b,
                                      "out": 0, "back": 0, "packets": 0, "repeated": 0, "app": "", "name": "", "seen": "", "flags": 0, "reply": 0}
            if proto == "tcp" and 0 <= stamp - self.passive.get(b, stamp + 1) <= 300:
                conn["app"] = "ftp-data"
        way = "out" if (src, sport) == conn["a"] else "back"
        conn["flags" if way == "out" else "reply"] |= flags | 0x100
        return conn, way

    def icmp(self, proto, kind, number, stamp, src, dst):
        request, reply = (8, 0) if proto == "icmp" else (128, 129)
        if kind not in (request, reply):
            self.other[proto] += 1
            return
        a, b = (src, dst) if kind == request else (dst, src)
        key = f"{proto}:{a}>{b}"
        conn = self.conns.get(key)
        if conn is None:
            conn = self.conns[key] = {"begins": True, "proto": "icmp", "stream": key, "packet": number, "start": stamp, "end": stamp, "a": (a, None), "b": (b, None),
                                      "out": 0, "back": 0, "packets": 0, "repeated": 0, "app": "", "name": "", "seen": "", "flags": 0, "reply": 0}
        conn["packets"] += 1
        conn["end"] = max(conn["end"], stamp)
        conn["reply" if kind == reply else "flags"] |= 0x100

    def dns(self, row, get, number, stamp, src, sport, dst, dport):
        name = host_name(get("dns.qry.name"))
        answered = get("dns.flags.response").lower() in ("1", "true")
        client, server, port = (dst, src, dport) if answered else (src, dst, sport)
        key = (client, port, get("dns.id"), name)
        query = self.queries.get(key)
        if not answered:
            # La misma pregunta repetida (reenvío) no es otra consulta
            if query is None or query["answered"]:
                query = self.queries[key] = {"start": stamp, "packet": number, "client": client, "server": server, "name": name,
                                             "answered": False, "rcode": None, "found": []}
                self.done.append(("dns", query))
            return
        if query is None:
            query = self.queries[key] = {"start": stamp, "packet": number, "client": client, "server": server, "name": name,
                                         "answered": True, "rcode": None, "found": []}
            self.done.append(("dns", query))
        query["answered"], query["rcode"] = True, integer(get("dns.flags.rcode"))
        query["found"] = [ip for ip in map(normalize_ip, (row.get("dns.a", "") + SEP + row.get("dns.aaaa", "")).split(SEP)) if ip][:16]
        # _ldap._tcp… pregunta por un servicio: no es el nombre de ningún equipo
        if not name.startswith("_"):
            for ip in query["found"]:
                self.known[(client, ip)] = name

    def http(self, row, conn, way, number, stamp, stream):
        methods = [m for m in row.get("http.request.method", "").split(SEP) if m]
        if conn["proto"] != "tcp":
            return
        if methods and way == "out":
            uris, hosts = row.get("http.request.uri", "").split(SEP), row.get("http.host", "").split(SEP)
            for index, method in enumerate(methods):
                item = {"start": stamp, "end": stamp, "packet": number, "conn": conn, "method": clean(method)[:20],
                        "path": safe_path(uris[index] if index < len(uris) else ""), "notice": notice(uris[index] if index < len(uris) else ""), "host": host_name(re.sub(r":\d+$", "", hosts[min(index, len(hosts) - 1)])),
                        "agent": safe_agent(row.get("http.user_agent", "").split(SEP, 1)[0]), "status": None, "size": None, "location": "",
                        "before": conn["back"]}
                self.requests[stream].append(item)
                self.done.append(("http", item))
        codes = [c for c in row.get("http.response.code", "").split(SEP) if c]
        if codes and way == "back":
            sizes = row.get("http.content_length", "").split(SEP)
            for index, code in enumerate(codes):
                if code.startswith("1") or not self.requests[stream]:
                    continue
                item = self.requests[stream].popleft()
                item["end"], item["status"] = stamp, integer(code)
                size = integer(sizes[index]) if index < len(sizes) and sizes[index] else None
                item["size"] = size if size is not None else conn["back"] - item["before"]
                item["location"] = safe_path(row.get("http.location", "").split(SEP, 1)[0]) if row.get("http.location") else ""

    def events(self):
        """Eventos por hora, listos para la base."""
        rows = []
        for conn in self.conns.values():
            (ip, port), (dst, dport) = conn["a"], conn["b"]
            state = self.state(conn)
            name, seen = conn["name"], conn["seen"]
            if not name and self.known.get((ip, dst)):
                name, seen = self.known[(ip, dst)], "DNS"
            detail = {"estado": state, "protocolo": conn["app"], "nombre": seen, "reenvios": conn["repeated"]}
            if conn.get("login"):
                detail["entra"] = conn["login"]
            text = f"{side(ip, port)} → {side(dst, dport)} {conn['proto']}{' ' + conn['app'] if conn['app'] else ''} " \
                   f"{name + ' ' if name else ''}{conn['packets']} paquetes, {conn['out']} bytes de ida y {conn['back']} de vuelta, {state}"
            rows.append(event(conn["start"], "conn", ip, text, end=conn["end"], proto=conn["proto"], src_port=port, dst_ip=dst, dst_port=dport,
                              name=name, bytes_out=conn["out"], bytes_in=conn["back"], packets=conn["packets"], packet=conn["packet"],
                              stream=conn["stream"], detail=detail))
        for kind, item in self.done:
            if kind == "dns":
                answer = ", ".join(item["found"]) or {None: "sin respuesta", 0: "sin direcciones", 3: "no existe"}.get(item["rcode"], f"error {item['rcode']}")
                rows.append(event(item["start"], "dns", item["client"], f"{item['client']} pregunta por {item['name']}: {answer}", dst_ip=item["server"],
                                  dst_port=53, name=item["name"], status=item["rcode"], packet=item["packet"], detail={"direcciones": item["found"]}))
            else:
                (ip, port), (dst, dport) = item["conn"]["a"], item["conn"]["b"]
                text = f"{ip} → {item['host'] or dst} {item['method']} {item['path']} " + (f"→ {item['status']}, {item['size']} bytes" if item["status"] else "sin respuesta")
                rows.append(event(item["start"], "http", ip, text + (f", a {item['location']}" if item["location"] else ""), end=item["end"], proto="tcp",
                                  src_port=port, dst_ip=dst, dst_port=dport, name=item["host"], method=item["method"], path=item["path"],
                                  status=item["status"], bytes_in=item["size"], packet=item["packet"], stream=item["conn"]["stream"],
                                  detail={"agente": item["agent"], "destino": item["location"], **({"aviso": item["notice"]} if item["notice"] else {})}))
        rows.sort(key=lambda r: (r["timestamp_utc"], r["packet"], r["event_type"]))
        return rows

    @staticmethod
    def state(conn):
        if conn["proto"] != "tcp":
            return "contesta" if conn["reply"] else "sin respuesta"
        # Sin el principio y sin datos no se sabe nada: ni abierta ni rechazada. Un byte
        # por paquete es solo la comprobación de que el otro sigue ahí (keep-alive)
        if not conn["begins"] and conn["out"] + conn["back"] <= conn["packets"]:
            return "resto"
        if conn["reply"] & 0x12 == 0x12 or conn["back"]:
            return "abierta"
        if conn["reply"] & 0x04:
            return "rechazada"
        # Sin el principio de la conexión no se puede decir que fallara
        return "sin respuesta" if conn["flags"] & 0x02 and not conn["reply"] else "a medias"


def side(ip, port):
    if port is None:
        return ip
    return f"[{ip}]:{port}" if ":" in ip else f"{ip}:{port}"


def host_name(text):
    return clean(text).strip().rstrip(".").lower()[:253]


def when(text):
    try:
        return float(text)
    except ValueError:
        stamp = parse_time(re.sub(r"(\.\d{6})\d+", r"\1", text), dt.timezone.utc) if text else None
        return dt.datetime.fromisoformat(stamp).timestamp() if stamp else None


def event(start, kind, ip, message, end=None, detail=None, **fields):
    stamp = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat(timespec="microseconds")
    return {"timestamp_original": f"{start:.6f}", "timestamp_utc": stamp(start), "end_utc": stamp(end) if end else None, "host": "", "event_type": kind,
            "username": "", "ip": ip, "result": "", "message": message, "detail": json.dumps(detail or {}, ensure_ascii=False), **fields}


def read(path, scope, seconds):
    """(eventos, cobertura, nombres de equipo) de una captura."""
    arguments = ["-r", str(path), "-T", "fields", "-E", "separator=/t", "-E", "occurrence=a", "-E", f"aggregator={SEP}", "-E", "quote=n"]
    if scope.filter():
        arguments += ["-Y", scope.filter()]
    for field in FIELDS:
        arguments += ["-e", field]
    reader, unread, cut = Reader(), 0, ""
    for line in run(arguments, seconds):
        if isinstance(line, tuple):
            cut = line[1]        # tshark ha parado: captura cortada o dañada
        elif not reader.feed(line):
            unread += 1
    if not reader.packets:
        raise ValueError(f"tshark no ha podido leer la captura ({cut})" if cut else "no hay paquetes" + (" en ese tramo o con esa IP" if scope.filter() else ""))
    if any(quiet(c) for c in reader.conns.values()):
        greetings(path, scope, seconds, reader)
    coverage = {"packets": reader.packets, "first": reader.first, "last": reader.last, "other": dict(reader.other)}
    if cut:
        coverage["cut"] = cut
    return reader.events(), coverage, reader.names, unread


def quiet(conn):
    """¿Hablan los dos y tshark no sabe de qué va?"""
    return conn["proto"] == "tcp" and not conn["app"] and conn["out"] and conn["back"]


def greetings(path, scope, seconds, reader):
    """SSH en un puerto que no es el suyo: se reconoce por su saludo, no por el número."""
    chosen = "tcp.len > 4 && tcp.payload[0:4] == 53:53:48:2d"
    chosen = f"({scope.filter()}) && {chosen}" if scope.filter() else chosen
    try:
        for line in run(["-r", str(path), "-Y", chosen, "-T", "fields", "-e", "tcp.stream"], seconds):
            conn = None if isinstance(line, tuple) else reader.conns.get(f"tcp:{line.strip()}")
            if conn and quiet(conn):
                conn["app"] = "ssh"
    except ValueError:
        pass        # sin esta segunda lectura solo se pierde el nombre del protocolo


def packets(path, chosen, limit, seconds):
    """Resumen de los primeros paquetes que cumplen un filtro, en una sola lectura."""
    lines = []
    for line in run(["-r", str(path), "-Y", chosen, "-t", "ud"], seconds):
        if isinstance(line, tuple):
            break
        lines.append(clean(line.strip()))
        if len(lines) >= limit:
            break
    return lines
