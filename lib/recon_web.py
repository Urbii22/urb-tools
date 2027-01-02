#!/usr/bin/env python3
"""recon web: las páginas y formularios de un servicio, enlazados o no.

Sigue los enlaces desde la portada y, si está gobuster, prueba también los
nombres de una lista. Solo peticiones GET al objetivo del laboratorio, con tope
de páginas, de velocidad y de tiempo. No envía formularios, no inicia sesión y
no sale del equipo y puerto de partida.
"""
import argparse
import http.client
import ipaddress
import json
import os
import re
import shlex
import shutil
import signal
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qsl, quote, urljoin, urlsplit

import ariadna
from ariadna import Problem, clean

MAX_BODY = 512 * 1024
MAX_FOUND = 1000
TIMEOUT = 5
DEADLINE = 120
SEARCH_DEADLINE = 900
LISTS = ("/usr/share/wordlists/dirb/common.txt", "/usr/share/dirb/wordlists/common.txt", "/usr/share/seclists/Discovery/Web-Content/common.txt")
BIGGER = ("/usr/share/wordlists/dirbuster/directory-list-2.3-medium.txt", "/usr/share/wordlists/dirb/big.txt")
LINE = re.compile(r"^/?(\S*)\s+\(Status: (\d{3})\)(?:\s+\[Size: \d+\])?(?:\s+\[--> (\S+)\])?")
# Un GET a estas rutas puede cerrar la sesión o cambiar algo: se apuntan, no se abren
RISKY = re.compile(r"log[-_]?(?:out|off)|sign[-_]?(?:out|off)|salir|cerrar|delete|remove|borrar|eliminar|destroy|"
                   r"drop|reset|install|shutdown|reboot|unsubscribe", re.I)
STATIC = re.compile(r"\.(?:png|jpe?g|gif|svg|ico|webp|css|js|mjs|map|woff2?|ttf|eot|mp[34]|webm|pdf|zip|gz|tar|7z|"
                    r"iso|exe|docx?|xlsx?)$", re.I)
COOKIES = {"phpsessid": "PHP", "jsessionid": "Java", "asp.net_sessionid": "ASP.NET", "laravel_session": "Laravel",
           "csrftoken": "Django", "connect.sid": "Express"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.forms, self.title, self.generator, self.base = [], [], "", "", ""
        self._title = self._form = None

    def handle_starttag(self, tag, attrs):
        attrs = {k: v or "" for k, v in attrs}
        if tag in ("a", "area") and "href" in attrs or tag in ("iframe", "frame") and "src" in attrs:
            if len(self.links) < 500:
                self.links.append(attrs.get("href") or attrs.get("src", ""))
        elif tag == "base" and not self.base:
            self.base = attrs.get("href", "")
        elif tag == "title" and not self.title:
            self._title = []
        elif tag == "meta" and attrs.get("name", "").lower() == "generator":
            self.generator = attrs.get("content", "")
        elif tag == "form" and len(self.forms) < 20:
            method = attrs.get("method", "").upper()
            self._form = {"method": "POST" if method == "POST" else "GET", "action": attrs.get("action", ""), "fields": []}
            self.forms.append(self._form)
        elif tag in ("input", "select", "textarea") and self._form is not None and attrs.get("name"):
            if len(self._form["fields"]) < 30:
                self._form["fields"].append(clean(attrs["name"], 60))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag == "title" and self._title is not None:
            self.title, self._title = clean("".join(self._title), 150), None
        elif tag == "form":
            self._form = None

    def handle_data(self, data):
        if self._title is not None and len(self._title) < 20:
            self._title.append(data)


def fetch(address, name, port, tls, target, deadline):
    """GET sin seguir redirecciones. Conecta siempre a la IP ya comprobada."""
    left = min(TIMEOUT, deadline - time.monotonic())
    if left <= 0:
        raise TimeoutError
    raw = socket.create_connection((address, port), timeout=left)
    try:
        if tls:
            # Un laboratorio suele tener un certificado propio: se acepta, no se valida
            context = ssl._create_unverified_context()
            raw = context.wrap_socket(raw, server_hostname=name)
        connection = http.client.HTTPConnection(name, port, timeout=left)
        connection.sock = raw
        connection.request("GET", target, headers={"User-Agent": "URB-Tools recon web", "Accept": "text/html,*/*;q=0.5",
                                                   "Connection": "close"})
        response = connection.getresponse()
        body, stop = b"", min(deadline, time.monotonic() + 2 * TIMEOUT)
        kind = response.getheader("Content-Type", "").lower()
        if "html" in kind or not kind:
            while len(body) < MAX_BODY and time.monotonic() < stop:
                chunk = response.read1(65536)
                if not chunk:
                    break
                body += chunk
        return response, body, kind
    finally:
        raw.close()


def key_of(parts):
    path = re.sub(r"/{2,}", "/", parts.path or "/")
    return clean(path, 200), sorted({clean(k, 60) for k, _ in parse_qsl(parts.query, keep_blank_values=True)})[:20]


def crawl(result, address, name, port, max_pages, rate, deadline, seeds=()):
    own = (name.lower(), port)
    pages, queue, tech, others = {}, ["/"], [], []
    tls = port in (443, 8443, 9443)

    def note(url, origin_visited=False):
        """Clasifica un enlace: propio (a la cola), otro sitio o nada."""
        try:
            parts = urlsplit(url)
            other_port = parts.port or (443 if parts.scheme == "https" else 80)
            host = (parts.hostname or "").lower()
        except ValueError:
            return
        if parts.scheme not in ("http", "https") or not host:
            return
        if (host, other_port) != own and (host, other_port) != (address, port):
            label = host if other_port in (80, 443) else f"{host}:{other_port}"
            if label not in others and len(others) < 10:
                others.append(clean(label, 120))
            return
        path, params = key_of(parts)
        ident = (path, tuple(params))
        if STATIC.search(path) or ident in pages or len(pages) >= MAX_FOUND:
            return
        pages[ident] = {"path": path, "params": params, "visited": False, "forms": []}
        if not RISKY.search(path + "?" + parts.query):
            target = quote(parts.path or "/", safe="/%:@!$&'()*+,;=~-._")
            if parts.query:
                target += "?" + quote(parts.query, safe="/%:@!$&'()*+,;=~-._?")
            queue.append((target, ident))

    def add_tech(value):
        value = clean(value, 60)
        if value and value not in tech and len(tech) < 8:
            tech.append(value)

    result.update(pages=[], tech=tech, names=others)
    pages[("/", ())] = {"path": "/", "params": [], "visited": False, "forms": []}
    queue[0] = ("/", ("/", ()))
    root = f"http://{f'[{name}]' if ':' in name else name}:{port}/"
    for path, code in seeds:
        # Lo que ya contestó con una página se abre para leer sus enlaces y formularios
        if code < 400:
            note(root + quote(path.lstrip("/"), safe="/%:@!$&'()*+,;=~-._"))
        ident = (clean("/" + path.lstrip("/"), 200), ())
        page = pages.setdefault(ident, {"path": ident[0], "params": [], "visited": False, "forms": []})
        page.update(code=code, visited=True, found="gobuster")
    asked, following, status = 0, 0.0, "completo"
    try:
        while queue:
            if asked >= max_pages:
                status = "tope de páginas"
                break
            if time.monotonic() >= deadline:
                status = "tope de tiempo"
                break
            target, ident = queue.pop(0)
            time.sleep(max(0, following - time.monotonic()))
            following = time.monotonic() + 1 / rate
            page = pages[ident]
            for attempt in range(2 if not asked else 1):
                try:
                    response, body, kind = fetch(address, name, port, tls, target, deadline)
                    # Un servicio TLS suele contestar 400 si se le habla en claro
                    if not asked and not attempt and not tls and response.status == 400 and b"HTTPS" in body.upper():
                        tls = True
                        continue
                    break
                except (OSError, http.client.HTTPException, ValueError) as error:
                    failure = error
                    response = None
                    if not asked and not attempt:
                        tls = not tls
            asked += 1
            if response is None:
                if asked == 1:
                    raise Problem(f"El puerto {port} no contesta como una web ({clean(failure, 80) or 'sin respuesta'}).")
                page["error"] = clean(failure, 80)
                continue
            page.update(visited=True, code=response.status)
            add_tech(response.getheader("Server", ""))
            add_tech(response.getheader("X-Powered-By", ""))
            for cookie in response.headers.get_all("Set-Cookie") or []:
                add_tech(COOKIES.get(cookie.split("=")[0].strip().lower(), ""))
            base = f"{'https' if tls else 'http'}://{f'[{name}]' if ':' in name else name}:{port}{target}"
            if response.status in (301, 302, 303, 307, 308):
                location = response.getheader("Location", "")
                try:
                    page["redirect"] = clean(urlsplit(urljoin(base, location)).path, 200)
                    note(urljoin(base, location))
                except ValueError:
                    pass
                continue
            if not body or "html" not in kind and b"<html" not in body[:2000].lower():
                continue
            charset = response.headers.get_content_charset() or "utf-8"
            try:
                text = body.decode(charset, "replace")
            except LookupError:
                text = body.decode("utf-8", "replace")
            parsed = Page()
            try:
                parsed.feed(text)
            except (AssertionError, ValueError):     # HTML imposible: vale lo leído
                pass
            page["title"] = parsed.title
            if parsed.title and "title" not in result:
                result["title"] = parsed.title
            add_tech(parsed.generator)
            try:
                root = urljoin(base, parsed.base) if parsed.base else base
            except ValueError:
                root = base
            for form in parsed.forms:
                try:
                    form["action"] = clean(urlsplit(urljoin(root, form["action"])).path, 200)
                except ValueError:
                    form["action"] = ""
                page["forms"].append(form)
            for link in parsed.links:
                try:
                    note(urljoin(root, link.strip()))
                except ValueError:
                    continue
    except KeyboardInterrupt:
        status = "interrumpido"
    # Lo que no existe no es una página; lo que no dio tiempo a abrir, sí se enseña
    result["pages"] = [p for p in pages.values() if p.get("code") not in (404, 410)]
    result.update(tls=tls, requests=asked, status=status, tech=tech, names=others)


# --- Nombres de una lista, con gobuster --------------------------------------------------
def count(number, one, many):
    return f"{number} {one if number == 1 else many}"


def wordlist(chosen):
    """La lista que se va a usar, o '' si no hay ninguna de las conocidas."""
    if chosen:
        path = Path(chosen).expanduser()
        if not path.is_file() or not os.access(path, os.R_OK):
            raise Problem(f"No se puede leer la lista {clean(chosen)}.")
        return str(path.resolve())
    return next((path for path in LISTS if os.access(path, os.R_OK)), "")


def is_tls(address, name, port):
    """¿Habla cifrado? Se pregunta por la portada, como hará después la lectura."""
    order = (True, False) if port in (443, 8443, 9443) else (False, True)
    for tls in order:
        try:
            response, body, _ = fetch(address, name, port, tls, "/", time.monotonic() + 2 * TIMEOUT)
        except (OSError, http.client.HTTPException, ValueError):
            continue
        if tls or not (response.status == 400 and b"HTTPS" in body.upper()):
            return tls
    return None


def command(name, port, tls, words, threads, *extra):
    url = f"{'https' if tls else 'http'}://{f'[{name}]' if ':' in name else name}:{port}/"
    return ["gobuster", "dir", "-u", url, "-w", words, "-t", str(threads), "-q", "--no-progress", *(["-k"] if tls else []), *extra]


def search(words):
    """Lanza gobuster y enseña lo que encuentra. ([(ruta, código)], estado, error)."""
    found, late = [], threading.Event()
    with tempfile.TemporaryFile() as errors:
        process = subprocess.Popen(words, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=errors, start_new_session=True)

        def stop():
            late.set()
            process.terminate()
        timer = threading.Timer(SEARCH_DEADLINE, stop)
        timer.start()
        status = "completo"
        try:
            for raw in process.stdout:
                match = LINE.match(re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", raw.decode("utf-8", "replace")).strip())
                # Apache niega siempre .htaccess y compañía: no dice nada de esta web
                if not match or match[1].startswith(".ht") and match[2] == "403" or len(found) >= MAX_FOUND:
                    continue
                path, code = "/" + clean(match[1], 200), int(match[2])
                found.append((path, code))
                if len(found) <= 40:
                    where = clean(urlsplit(match[3]).path, 100) if match[3] else ""
                    print(f"    {code}  {path}" + (f"  → {where}" if where else ""), flush=True)
            code = process.wait()
        except KeyboardInterrupt:
            status, code = "interrumpido", 0
        finally:
            timer.cancel()
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGTERM)
                process.wait()
            process.stdout.close()
        if late.is_set():
            return found, "tope de tiempo", ""
        errors.seek(0)
        text = errors.read(4000).decode("utf-8", "replace")
    return found, status, clean(re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", text), 300) or f"código {code}" if code else ""


def directories(address, name, port, words, threads):
    """Lo que encuentra gobuster en un servicio: ([(ruta, código)], estado)."""
    tls = is_tls(address, name, port)
    if tls is None:
        return [], "completo"        # no es una web: lo dirá la lectura de la portada
    line = command(name, port, tls, words, threads)
    for _ in range(2):
        print(f"  $ {shlex.join(line)}", flush=True)
        found, status, error = search(line)
        # Hay webs que contestan igual a todo: se descarta esa respuesta por su tamaño
        same = re.search(r"\(Length: (\d+)\)", error)
        if not same or "--exclude-length" in line:
            break
        print("  Esta web contesta lo mismo a lo que no existe: repito sin contar esas respuestas.", flush=True)
        line = command(name, port, tls, words, threads, "--exclude-length", same[1])
    if error:
        print(f"  gobuster no ha podido terminar: {error}", file=sys.stderr)
    return found, status


def private(address):
    ip = ipaddress.ip_address(address)
    return ip.is_private or ip.is_loopback or ip.is_link_local or ip in ipaddress.ip_network("100.64.0.0/10") \
        if ip.version == 4 else ip.is_private or ip.is_loopback or ip.is_link_local


def choose(lab, campaign, port):
    """Qué servicios mirar: (equipo del mapa, IP, nombre, puerto)."""
    target, scope = campaign.target, campaign.scope
    if not target:
        raise Problem("El laboratorio no tiene objetivo. Ponlo con: urb red target set <ip>")
    if ariadna.expired(scope):
        raise Problem(f"El permiso terminó el {scope['until']}. Cámbialo con: urb ariadna alcance --hasta AAAA-MM-DD")
    single = "/" not in target and not re.fullmatch(r"[\d.]+-[\d.-]+|[\d.]*-[\d.-]*", target)
    resolved = set()
    if single:
        try:
            resolved = {info[4][0].split("%")[0] for info in socket.getaddrinfo(target, None, type=socket.SOCK_STREAM)}
        except OSError:
            raise Problem(f"No se puede resolver {target}.") from None
    found = []
    for service in ariadna.read_nmap(lab)[2]:
        if service["proto"] != "tcp" or service["state"] != "open":
            continue
        if service["host"] not in resolved and not ariadna.rule_matches(target, service["host"]):
            continue
        web = "http" in service["service"] or service["port"] in ("80", "443", "8000", "8080", "8443", "8888")
        if service["port"] == str(port) if port else web:
            found.append((service["host"], int(service["port"])))
    if port and not found and single:
        found = [(sorted(resolved, key=lambda a: (":" in a, a))[0], port)]
    if not found:
        raise Problem("No hay ningún servicio web visto por nmap. Escanea antes (urb red recon initial) o usa --port N.")
    chosen = []
    for address, number in found[:10]:
        named = single and address in resolved
        if not (ariadna.in_scope(scope, address) or named and ariadna.in_scope(scope, target)):
            raise Problem(f"{address} está fuera del alcance. Míralo con: urb ariadna alcance")
        if not private(address) and not (campaign.data["scope"] and scope["by"]):
            raise Problem(f"{address} es una dirección pública. Apunta antes quién lo autoriza: "
                          "urb ariadna alcance --autoriza \"…\" --hasta AAAA-MM-DD")
        chosen.append((address, target if named else address, number))
    return chosen


def store(lab, result):
    folder = lab / "scans" / "web"
    folder.mkdir(parents=True, exist_ok=True)
    number = max((int(p.stem[2:]) for p in folder.glob("W-*.json") if p.stem[2:].isdigit()), default=0) + 1
    temporary = folder / f".tmp-{os.getpid()}"
    while True:
        result["id"] = f"W-{number:03d}"
        temporary.write_text(json.dumps(result, ensure_ascii=False, indent=1), "utf-8")
        try:
            os.link(temporary, folder / f"{result['id']}.json")     # falla si ya existe
            return result["id"]
        except FileExistsError:
            number += 1
        finally:
            temporary.unlink()


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("lab", type=Path)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--pages", type=int, default=50)
    parser.add_argument("--rate", type=int, default=5)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--links", action="store_true")
    parser.add_argument("--wordlist", default="")
    parser.add_argument("--threads", type=int, default=10)
    args = parser.parse_args()
    failed = 0
    try:
        campaign = ariadna.Campaign(args.lab)
        chosen = choose(args.lab, campaign, args.port)
        words = "" if args.links else wordlist(args.wordlist)
        tool = not args.links and shutil.which("gobuster")
        if not args.links and not (tool and words):
            print("  Solo sigo enlaces: " + ("no encuentro common.txt. Instálala con: sudo apt install dirb" if tool
                  else "para probar también nombres corrientes, sudo apt install gobuster dirb"))
        search_on = bool(tool and words)
        for address, name, port in chosen:
            shown = f"{name}:{port}" + (f" ({address})" if name != address else "")
            print(f"  {shown}: hasta {args.pages} páginas, {args.rate} por segundo", flush=True)
            if args.dry_run:
                if search_on:
                    print(f"  $ {shlex.join(command(name, port, port in (443, 8443, 9443), words, args.threads))}")
                continue
            seeds, stopped = directories(address, name, port, words, args.threads) if search_on else ([], "")
            result = {"version": 1, "id": "", "host": address, "name": name, "port": port, "started": int(time.time())}
            try:
                # Si se corta la búsqueda, se guarda lo que había encontrado y no se abre nada más
                crawl(result, address, name, port, args.pages if stopped != "interrumpido" else 0, args.rate, time.monotonic() + DEADLINE, seeds)
                if stopped in ("interrumpido", "tope de tiempo"):
                    result["status"] = stopped
            except Problem as problem:
                result.update(status="error", error=str(problem), pages=[])
                failed += 1
            result["finished"] = int(time.time())
            ident = store(args.lab, result)
            if result["status"] == "error":
                print(f"  {ident}  {result['error']}", file=sys.stderr)
                continue
            forms = sum(len(p["forms"]) for p in result["pages"])
            print(f"  {ident}  {count(len(result['pages']), 'página', 'páginas')}, {count(forms, 'formulario', 'formularios')}, {result['status']}"
                  + (f"  [{' · '.join(result['tech'])}]" if result["tech"] else ""))
            if result["status"] == "interrumpido":
                return 130
            if len(result["pages"]) < 3:
                bigger = next((path for path in BIGGER if os.access(path, os.R_OK) and path != words), "LISTA")
                print("  Ha salido poco, y puede haber más que no está enlazado" + (f" ni en esa lista. Prueba otra: urb red recon web --port {port} --wordlist {bigger}"
                      if search_on else ". Con gobuster se prueban también nombres corrientes."))
        if args.dry_run:
            print("  Simulación: no se ha enviado nada.")
    except Problem as problem:
        print(problem, file=sys.stderr)
        return 1
    except OSError as error:
        print(f"No se pudo completar: {clean(error)}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return 1 if failed and failed == len(chosen) else 0


if __name__ == "__main__":
    sys.exit(main())
