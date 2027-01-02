"""Web de prueba para recon web. Anota cada petición; solo escucha en 127.0.0.1."""
import http.server
import sys

PAGES = {
    "/": (200, '<title>Tienda \x1b[31mprueba</title><meta name="generator" content="CMS 1.0">'
               '<a href="/login">x</a><a href="upload?id=7">x</a><a href="upload?id=8">x</a><a href="/admin">x</a>'
               '<a href="/logout">x</a><a href="/ayuda">x</a><a href="/logo.png">x</a><a href="/no-existe">x</a>'
               '<a href="//otro.example/a">x</a><a href="http://[mal">x</a><a href="javascript:x()">x</a>'),
    "/login": (200, '<form method="post" action="/entrar"><input name="usuario"><input name="clave" type="password"></form>'),
    "/upload": (200, '<form><input type="file" name="fichero">'),
    "/admin": (403, "no"),
    "/ayuda": (200, "texto"),
    "/oculta": (200, "nadie la enlaza"),
}


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        with open(sys.argv[2], "a") as log:
            log.write(self.command + " " + self.path + "\n")
        path = self.path.split("?")[0]
        if path == "/fuera":
            self.send_response(302)
            self.send_header("Location", "http://169.254.169.254/latest")
            self.end_headers()
            return
        code, body = PAGES.get(path, (404, "nada"))
        if path == "/muchas":
            code, body = 200, "".join(f'<a href="/p{i}">x</a>' for i in range(300))
        self.send_response(code)
        self.send_header("Content-Type", "text/html")
        self.send_header("X-Powered-By", "PHP/8.1")
        self.end_headers()
        self.wfile.write(body.encode())

    do_POST = do_GET

    def log_message(self, *args):
        pass


if len(sys.argv) > 3:
    PAGES["/"] = (200, sys.argv[3])
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
with open(sys.argv[1], "w") as out:
    out.write(str(server.server_port) + "\n")
server.serve_forever()
