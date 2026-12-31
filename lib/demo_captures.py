#!/usr/bin/env python3
"""Capturas inventadas para la demo y las pruebas de JANO, escritas byte a byte.

  python3 demo_captures.py incidente|normal|escaneo|web|balizas <salida.pcap>
  python3 demo_captures.py registro <salida.log> <segundos que atrasa o adelanta>

Los equipos, dominios y direcciones son de documentación (RFC 5737 y 2606) o de
red privada. La misma orden da siempre el mismo fichero.
"""
import random
import socket
import struct
import sys

BASE = 1794477600.0          # 2026-11-12 10:00:00 UTC


def checksum(data):
    data += b"\0" * (len(data) % 2)
    total = sum(struct.unpack(f"!{len(data) // 2}H", data))
    while total >> 16:
        total = (total & 0xFFFF) + (total >> 16)
    return ~total & 0xFFFF


class Capture:
    def __init__(self):
        self.frames, self.port = [], 40000

    def frame(self, t, src, dst, proto, payload):
        six = ":" in src
        family = socket.AF_INET6 if six else socket.AF_INET
        a, b = socket.inet_pton(family, src), socket.inet_pton(family, dst)
        if six:
            header = struct.pack("!IHBB", 6 << 28, len(payload), proto, 64) + a + b
        else:
            header = struct.pack("!BBHHHBBH", 0x45, 0, 20 + len(payload), 0, 0, 64, proto, 0) + a + b
            header = header[:10] + struct.pack("!H", checksum(header)) + header[12:]
        ether = b"\x02\0\0\0\0\x01\x02\0\0\0\0\x02" + (b"\x86\xdd" if six else b"\x08\x00")
        self.frames.append((BASE + t, ether + header + payload))

    def raw(self, t, ethertype, payload):
        self.frames.append((BASE + t, b"\xff" * 6 + b"\x02\0\0\0\0\x01" + struct.pack("!H", ethertype) + payload))

    def udp(self, t, src, sport, dst, dport, data):
        self.frame(t, src, dst, 17, struct.pack("!HHHH", sport, dport, 8 + len(data), 0) + data)

    def segment(self, t, src, sport, dst, dport, seq, ack, flags, data=b""):
        self.frame(t, src, dst, 6, struct.pack("!HHIIBBHHH", sport, dport, seq & 0xFFFFFFFF, ack & 0xFFFFFFFF, 0x50, flags, 64000, 0, 0) + data)

    def tcp(self, t, src, dst, dport, talk=(), gap=0.02, close=True, sport=None):
        """Conexión completa. talk: pares ('>' o '<', datos)."""
        self.port = 40000 + (self.port - 39999) % 20000
        sport = sport or self.port
        c, s = 1000, 5000
        self.segment(t, src, sport, dst, dport, c, 0, 0x02)
        self.segment(t + gap / 4, dst, dport, src, sport, s, c + 1, 0x12)
        self.segment(t + gap / 2, src, sport, dst, dport, c + 1, s + 1, 0x10)
        c, s = c + 1, s + 1
        for way, data in talk:
            t += gap
            for at in range(0, len(data), 1400):
                part = data[at:at + 1400]
                if way == ">":
                    self.segment(t, src, sport, dst, dport, c, s, 0x18, part)
                    c += len(part)
                else:
                    self.segment(t, dst, dport, src, sport, s, c, 0x18, part)
                    s += len(part)
                t += gap / 100
        if close:
            self.segment(t + gap, src, sport, dst, dport, c, s, 0x11)
            self.segment(t + gap * 1.2, dst, dport, src, sport, s, c + 1, 0x11)
        return sport

    def syn(self, t, src, dst, dport, answer=None, sport=50000):
        self.segment(t, src, sport, dst, dport, 1, 0, 0x02)
        if answer == "rst":
            self.segment(t + 0.0005, dst, dport, src, sport, 0, 2, 0x14)
        elif answer == "open":
            self.segment(t + 0.0005, dst, dport, src, sport, 9, 2, 0x12)
            self.segment(t + 0.0008, src, sport, dst, dport, 2, 0, 0x04)

    def dns(self, t, src, name, *addresses, server="10.0.0.1", rcode=0):
        self.port = 40000 + (self.port - 39999) % 20000
        ident = self.port & 0xFFFF
        question = b"".join(bytes([len(p)]) + p.encode() for p in name.split(".")) + b"\0" + struct.pack("!HH", 1, 1)
        self.udp(t, src, self.port, server, 53, struct.pack("!HHHHHH", ident, 0x0100, 1, 0, 0, 0) + question)
        answers = b"".join(b"\xc0\x0c" + struct.pack("!HHIH", 1, 1, 60, 4) + socket.inet_aton(a) for a in addresses)
        self.udp(t + 0.01, server, 53, src, self.port,
                 struct.pack("!HHHHHH", ident, 0x8180 | rcode, 1, len(addresses), 0, 0) + question + answers)

    def dhcp(self, t, ip, name):
        body = struct.pack("!BBBBIHH", 1, 1, 6, 0, 7, 0, 0) + b"\0" * 16 + b"\x02\0\0\0\0\x01" + b"\0" * 202 + b"\x63\x82\x53\x63"
        body += b"\x35\x01\x03" + b"\x32\x04" + socket.inet_aton(ip) + bytes([12, len(name)]) + name.encode() + b"\xff"
        self.udp(t, "0.0.0.0", 68, "255.255.255.255", 67, body)

    def save(self, path):
        with open(path, "wb") as out:
            out.write(struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1))
            for t, data in sorted(self.frames, key=lambda f: f[0]):
                out.write(struct.pack("<IIII", int(t), round((t % 1) * 1e6) % 1000000, len(data), len(data)) + data)


def hello(name):
    """ClientHello mínimo con el nombre del servidor."""
    host = name.encode()
    sni = struct.pack("!HBH", len(host) + 3, 0, len(host)) + host
    extensions = struct.pack("!HH", 0, len(sni)) + sni
    body = b"\x03\x03" + b"\x11" * 32 + b"\0" + b"\0\x02\x13\x01" + b"\x01\0" + struct.pack("!H", len(extensions)) + extensions
    shake = b"\x01" + struct.pack("!I", len(body))[1:] + body
    return b"\x16\x03\x01" + struct.pack("!H", len(shake)) + shake


def record(size):
    return b"".join(b"\x17\x03\x03" + struct.pack("!H", min(size - at, 16000)) + b"\xaa" * min(size - at, 16000) for at in range(0, size, 16000))


def request(method, path, host="web.example", body=b""):
    text = f"{method} {path} HTTP/1.1\r\nHost: {host}\r\nUser-Agent: prueba/1\r\n"
    return (text + (f"Content-Type: application/x-www-form-urlencoded\r\nContent-Length: {len(body)}\r\n" if body else "") + "\r\n").encode() + body


def response(code, size=200, location=""):
    return (f"HTTP/1.1 {code} X\r\nContent-Length: {size}\r\n" + (f"Location: {location}\r\n" if location else "") + "\r\n").encode() + b"x" * size


def normal():
    """Una hora corriente: páginas, DNS, correo, hora y una impresora."""
    c, rnd = Capture(), random.Random(7)
    c.dhcp(0, "10.0.0.5", "PC-07")
    c.dhcp(1, "10.0.0.6", "PC-08")
    for n in range(60):
        c.udp(n * 64 + 0.3, "10.0.0.5", 123, "198.51.100.123", 123, b"\x23" + b"\0" * 47)
        c.raw(n * 60, 0x0806, b"\0\x01\x08\0\x06\x04\0\x01" + b"\x02\0\0\0\0\x01" + b"\x0a\0\0\x05" + b"\0" * 6 + b"\x0a\0\0\x01")
    for pc in ("10.0.0.5", "10.0.0.6"):
        at = 5.0
        while at < 3500:
            site = rnd.randrange(12)
            name, ip = f"sitio{site}.example", f"198.51.100.{10 + site}"
            c.dns(at, pc, name, ip)
            for _ in range(rnd.randrange(1, 5)):
                at += rnd.uniform(0.05, 2)
                c.tcp(at, pc, ip, 443, [(">", hello(name)), ("<", record(rnd.randrange(3000, 40000))), (">", record(rnd.randrange(300, 2500)))])
            at += rnd.expovariate(1 / 90)
    for at in (300, 1500):
        c.tcp(at, "10.0.0.5", "10.0.0.20", 9100, [(">", b"P" * 90000)])
    c.tcp(700, "10.0.0.6", "10.0.0.10", 445, [(">", b"\0" * 300), ("<", b"\0" * 9000)])
    c.udp(40, "10.0.0.5", 5353, "224.0.0.251", 5353, b"\0" * 12)
    c.udp(55, "10.0.0.6", 60000, "239.255.255.250", 1900, b"M-SEARCH * HTTP/1.1\r\n\r\n")
    return c


def incidente():
    """PC-07 llama cada 60 s a un sitio nuevo, entra en otros equipos y sube 12 MB."""
    c = normal()
    c.dns(842, "10.0.0.5", "actualiza-app.example", "203.0.113.45")
    for n in range(40):
        c.tcp(843 + n * 60 + (n % 3) * 0.4, "10.0.0.5", "203.0.113.45", 443, [(">", hello("actualiza-app.example")), ("<", record(400)), (">", record(180))])
    for n, ip in enumerate(("10.0.0.30", "10.0.0.31", "10.0.0.32")):
        c.tcp(2000 + n * 40, "10.0.0.5", ip, 445, [(">", b"\0" * 900), ("<", b"\0" * 900)])
    c.tcp(3300, "10.0.0.5", "203.0.113.45", 443, [(">", hello("actualiza-app.example")), (">", record(12_000_000)), ("<", record(300))])
    return c


def escaneo():
    """203.0.113.9 prueba 200 puertos de un equipo; 10.0.0.66 busca el 445 en la red."""
    c = Capture()
    for n in range(200):
        c.syn(5 + n * 0.02, "203.0.113.9", "10.0.0.5", n + 1, "open" if n + 1 in (22, 80) else "rst")
    c.tcp(40, "203.0.113.9", "10.0.0.5", 22, [("<", b"SSH-2.0-x\r\n"), (">", b"SSH-2.0-y\r\n")])
    for n in range(1, 60):
        c.syn(100 + n * 0.1, "10.0.0.66", f"10.0.0.{n}", 445, "open" if n in (10, 11) else None)
    for n in range(90):       # traceroute: muchos puertos UDP que no son un escaneo
        c.udp(200 + n * 0.05, "10.0.0.7", 45000, "198.51.100.7", 33434 + n, b"x" * 32)
    return c


def web():
    """Búsqueda de páginas, formulario probado 12 veces y la última es distinta."""
    c, who, srv = Capture(), "203.0.113.9", "10.0.0.80"
    for n in range(80):
        c.tcp(5 + n * 0.1, who, srv, 80, [(">", request("GET", f"/zona{n}?token=secreto{n}")), ("<", response(200 if n == 7 else 404))])
    for n in range(12):
        body = f"user=admin&pass=Secreta{n}".encode()
        last = n == 11
        c.tcp(60 + n * 1.5, who, srv, 80, [(">", request("POST", "/login", body=body)),
                                          ("<", response(302, 0, "/panel?sid=abcdef" if last else "/login?error=1"))])
    c.tcp(80, who, srv, 80, [(">", request("GET", "/panel")), ("<", response(200, 4000))])
    c.tcp(90, "10.0.0.5", srv, 80, [(">", request("GET", "/")), ("<", response(200, 900)), (">", request("GET", "/logo.png")), ("<", response(304, 0))])
    return c


def balizas():
    """Lo que enseñaron dos capturas reales: programas que llaman por HTTP a una IP,
    uno por el 443; telemetría normal; un controlador de dominio y restos."""
    c, pc = Capture(), "10.0.0.5"
    c.dns(1, pc, "_ldap._tcp.dc._msdcs.empresa.example", "10.0.0.2")
    c.tcp(2, pc, "10.0.0.2", 88, [(">", b"k" * 200), ("<", b"k" * 900)])
    for n in range(40):
        c.tcp(20 + n * 60, pc, "203.0.113.85", 443, [(">", request("POST", "/fakeurl.htm", "203.0.113.85", b"CMD=POLL")), ("<", response(200, 60))])
    c.dns(70, pc, "telemetria.example", "198.51.100.30")
    for n in range(9):
        c.tcp(71 + n * 300, pc, "198.51.100.30", 443, [(">", hello("telemetria.example")), (">", record(500 + n * n * 90)), ("<", record(300))])
    c.dns(100, pc, "certificados.example", "198.51.100.31")
    c.tcp(101, pc, "198.51.100.31", 80, [(">", request("GET", "/lista.crl", "certificados.example")), ("<", response(200, 900))])
    port = c.tcp(200, pc, "10.0.0.2", 49668, [(">", b"r" * 99), ("<", b"r" * 99)])
    for t in (600, 1200):                 # la conexión ya se cerró; sobran paquetes
        c.segment(t, "10.0.0.2", 49668, pc, port, 9, 9, 0x10, b"\0")
        c.segment(t + 0.01, pc, port, "10.0.0.2", 49668, 9, 0, 0x04)
    return c


def web_log(path, shift=0):
    """El registro Apache del mismo tráfico que web(), con el reloj movido."""
    import time
    lines = [(5 + n * 0.1, "203.0.113.9", "GET", f"/zona{n}?token=secreto{n}", 200 if n == 7 else 404, 200) for n in range(80)]
    lines += [(60 + n * 1.5, "203.0.113.9", "POST", "/login", 302, 0) for n in range(12)]
    lines += [(80, "203.0.113.9", "GET", "/panel", 200, 4000), (90, "10.0.0.5", "GET", "/", 200, 900), (90, "10.0.0.5", "GET", "/logo.png", 304, 0)]
    lines += [(900, "10.0.0.9", "GET", "/ayuda", 200, 700)]     # solo en el registro
    with open(path, "w", encoding="utf-8", newline="\n") as out:
        for t, ip, method, target, code, size in lines:
            stamp = time.strftime("%d/%b/%Y:%H:%M:%S +0000", time.gmtime(BASE + t + shift))
            out.write(f'{ip} - - [{stamp}] "{method} {target} HTTP/1.1" {code} {size or "-"} "-" "prueba/1"\n')


if __name__ == "__main__":
    if sys.argv[1] == "registro":
        web_log(sys.argv[2], int(sys.argv[3]))
        sys.exit()
    {"normal": normal, "incidente": incidente, "escaneo": escaneo, "web": web, "balizas": balizas}[sys.argv[1]]().save(sys.argv[2])
