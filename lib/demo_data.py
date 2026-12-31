#!/usr/bin/env python3
"""Datos inventados para `urb demo`. Solo escribe donde se le dice.

  demo_data.py accesos <auth.log>        12 fallos y un acceso, para JANO
  demo_data.py webs <ataque.log> <normal.log>  registros web, para VULCANO
  demo_data.py antigua <blue.sqlite3>    base de BLUE con el formato de la 1.0
  demo_data.py memoria <pendiente> <carpeta>   comandos lanzados, para MÍMIR
  demo_data.py escaneo <scan.xml> <puerto>     resultado de nmap, si no está nmap
  demo_data.py web <fichero del puerto>  web de prueba en 127.0.0.1, para ARIADNA
"""
import os
import sys
import time

START = 1794477600          # 2026-11-12 10:00:00 UTC, como las capturas

PAGES = {
    "/": (200, "<title>Tienda de prueba</title><a href='/login'>Entrar</a><a href='/subir'>Subir</a>"
               "<a href='/admin'>Admin</a><a href='/ayuda'>Ayuda</a>"),
    "/login": (200, "<form method='post' action='/entrar'><input name='usuario'><input name='clave' type='password'></form>"),
    "/subir": (200, "<form method='post'><input type='file' name='fichero'></form>"),
    "/admin": (403, "Hace falta permiso"),
    "/ayuda": (200, "Una página sin nada que probar"),
}


def logins(path):
    with open(path, "w", encoding="utf-8", newline="\n") as out:
        for n in range(13):
            stamp = time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime(START + (n * 2 if n < 12 else 30)))
            out.write(f"{stamp} srv sshd[1]: {'Failed' if n < 12 else 'Accepted'} password for root from 203.0.113.9 port 4000 ssh2\n")


def webs(attack, quiet):
    """Uno con 60 páginas buscadas a ciegas en 30 s; otro, un día de visitas con enlaces rotos."""
    def line(second, ip, path, status):
        stamp = time.strftime("%d/%b/%Y:%H:%M:%S +0000", time.gmtime(START + second))
        return f'{ip} - - [{stamp}] "GET {path} HTTP/1.1" {status} 512 "-" "Mozilla/5.0"\n'
    with open(attack, "w", encoding="utf-8", newline="\n") as out:
        out.writelines(line(n / 2, "203.0.113.9", f"/copia{n}", 404) for n in range(60))
        out.write(line(31, "203.0.113.9", "/.env.bak", 200))
    with open(quiet, "w", encoding="utf-8", newline="\n") as out:
        for n in range(200):
            out.write(line(90000 + n * 120, f"10.0.0.{n % 9 + 10}", f"/noticia/{n}", 200))
        # Una galería con las fotos movidas: 12 fallos seguidos sin mala intención
        out.writelines(line(120000 + n, "10.0.0.15", f"/fotos/{n}.jpg", 404) for n in range(12))


def old_store(path):
    from blue_store import SCHEMA, connect
    os.unlink(path)
    db = connect(path)
    db.executescript(SCHEMA)
    db.execute("INSERT INTO sources(sha256,filename,kind,imported_at,timezone,year,records,snapshot) "
               "VALUES('aa','viejo.csv','windows','2026-11-12','',NULL,5,'aa.source')")
    for n in range(5):
        db.execute("INSERT INTO events(source_id,record,timestamp_original,timestamp_utc,host,event_type,username,ip,result,message) "
                   "VALUES(1,?,?,?,'PC','4625','ana','192.0.2.7','failure','x')",
                   (n + 2, f"2026-11-12T10:0{n}:00Z", f"2026-11-12T10:0{n}:00.000000+00:00"))
    db.commit()
    db.close()


def memory(path, folder):
    """El mismo formato que escribe la Zsh de URB: hora, duración, código, carpeta y comando."""
    now, day = int(time.time()), 86400
    rows = [(21 * day, 1, "ffmpeg -i clase.mkv audio.mp3"), (21 * day - 60, 0, "ffmpeg -i clase.mkv -vn audio.mp3"),
            (9 * day, 0, "tar -czf entrega.tar.gz practica/"), (3 * day, 0, "nmap -sV -p 80 192.0.2.10"),
            (3600, 0, "git log --oneline -5"), (600, 130, "tail -f servidor.log")]
    with open(path, "ab") as out:
        for ago, code, command in rows:
            fields = ("M1", (now - ago) * 1000, 1500, code, folder, command, "\n")
            out.write("\0".join(map(str, fields)).encode())


def scan(path, port):
    now = int(time.time())
    with open(path, "w", encoding="utf-8", newline="\n") as out:
        out.write(f'<?xml version="1.0"?>\n<nmaprun scanner="nmap" args="demo" start="{now}" version="0">\n'
                  f'<scaninfo type="connect" protocol="tcp" services="{port}"/>\n'
                  '<host><status state="up"/><address addr="127.0.0.1" addrtype="ipv4"/><ports>\n'
                  f'<port protocol="tcp" portid="{port}"><state state="open"/><service name="http" product="Tienda de prueba"/></port>\n'
                  f'</ports></host>\n<runstats><finished time="{now}" exit="success"/><hosts up="1" down="0" total="1"/></runstats>\n</nmaprun>\n')


def web(port_file):
    import http.server
    import threading

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            code, body = PAGES.get(self.path.split("?")[0], (404, "No existe"))
            data = f"<!doctype html><meta charset='utf-8'>{body}".encode()
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server, parent = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler), os.getppid()

    def follow():       # si la demo muere sin poder limpiar, la web se va con ella
        while os.getppid() == parent:
            time.sleep(1)
        os._exit(0)

    threading.Thread(target=follow, daemon=True).start()
    with open(port_file + ".tmp", "w", encoding="ascii") as out:
        out.write(str(server.server_port))
    os.rename(port_file + ".tmp", port_file)
    server.serve_forever()


if __name__ == "__main__":
    {"accesos": logins, "antigua": old_store, "memoria": memory, "escaneo": scan, "web": web, "webs": webs}[sys.argv[1]](*sys.argv[2:])
