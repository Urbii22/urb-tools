#!/usr/bin/env bash
# TÁRTARO. Lo que necesita Podman se omite si «urb tartaro check» no da el visto bueno.
# Datos inventados; la red solo se prueba contra este equipo y 192.0.2.1 (reservada).
_tar() { "$URB_HOME/bin/urb" --no-color tartaro "$@"; }
_ready() { _tar check >/dev/null 2>&1 || { echo "sin Podman listo: omitida"; return 1; }; }
_tpy() { PYTHONPATH="$URB_HOME/lib" python3 -B - "$@"; }

test_tartaro_names_in_every_environment() {
    local e out
    for e in red blue god; do assert_contains "$("$URB_HOME/bin/urb" --no-color "$e" isolate --help)" 'TÁRTARO · Aislamiento'; done
    assert_contains "$("$URB_HOME/bin/urb" --no-color tar --help)" 'urb tartaro'
    out="$("$URB_HOME/bin/urb" --no-color help)"
    assert_contains "$out" '[urb red|blue|god isolate]'; assert_not_contains "$out" 'urb todos'
    assert_contains "$(_tar --help)" 'No sirve para malware real'
}

test_tartaro_network_rules() {
    local out
    out="$(_tpy <<'P'
import ipaddress, tartaro_box as b
b.host_addresses = lambda: [ipaddress.ip_address("198.51.100.7"), ipaddress.ip_address("2001:db8::7")]
b.gateways = lambda: {ipaddress.ip_address("198.51.100.1")}
for t in ("192.0.2.5:80,443", "192.0.2.5:1-1000", "[2001:db8::5]:22"):
    print("sí", b.show_allow([b.parse_allow(t)]))
for t in ("192.0.2.5", "web.example:80", "192.0.2.5:0", "192.0.2.5:70000", "192.0.2.5:9-2", "192.0.2.5:80;x", "127.0.0.1:80", "169.254.1.2:80", "[::1]:80",
          "[::ffff:198.51.100.7]:80", "224.0.0.1:80", "0.0.0.0:80", "198.51.100.7:80", "[2001:db8::7]:80", "198.51.100.1:80", "192.0.2.0/24:80", ""):
    try: print("PASA", b.parse_allow(t))
    except b.BoxError: print("no")
lab = b.ruleset("lab", [b.parse_allow("192.0.2.5:80,90-95")], b.host_addresses())
net = b.ruleset("internet", [], b.host_addresses())
assert lab.count("policy drop") == net.count("policy drop") == 2
assert "ip daddr 192.0.2.5 tcp dport { 80, 90-95 } accept" in lab and "dport 53" not in lab and "udp" not in lab
for n in ("10.0.0.0/8", "192.168.0.0/16", "172.16.0.0/12", "100.64.0.0/10", "169.254.0.0/16", "198.51.100.7/32", "fc00::/7", "2001:db8::7/128"): assert n in net, n
assert net.index("10.0.0.0/8") < net.index("{ tcp, udp } accept")
for p in ("closed", "model"):
    try: b.ruleset(p, [], []); print("PASA", p)
    except b.BoxError: pass
print("fin")
P
)"
    assert_not_contains "$out" PASA; assert_contains "$out" fin
    assert_eq "$(grep -c '^sí' <<<"$out")" 3
}

test_tartaro_limits_and_settings() {
    assert_status 2 "$URB_HOME/bin/urb" config set TARTARO_MINUTES 0
    assert_status 2 "$URB_HOME/bin/urb" config set TARTARO_MEMORY_MB mucha
    assert_status 0 "$URB_HOME/bin/urb" config set TARTARO_TMP_MB 1000
    # /tmp no cabe en la memoria: se explica y no se abre
    local out; out="$(_tar run -- true 2>&1)"; assert_contains "$out" 'no caben en la memoria'; assert_contains "$out" 'al menos 1164'
}

test_tartaro_without_podman_runs_nothing() {
    mkdir bin; local t
    for t in bash env python3 readlink dirname id stty tput sed grep cat mktemp ip uname awk date; do ln -s "$(command -v "$t")" bin/; done
    local out; out="$(PATH="$HOME/bin" _tar run -- touch "$HOME/ejecutado" 2>&1)"
    assert_contains "$out" 'sudo apt install podman'
    assert_fail test -e ejecutado
    assert_contains "$(PATH="$HOME/bin" _tar check)" 'sudo apt install podman'
    assert_status 1 _tar run --profile aquiles -- true
    assert_contains "$(_tar run --profile aquiles -- true 2>&1)" 'Llegará con AQUILES'
}

test_tartaro_only_plain_files_go_in() {
    echo secreto >privado; ln -s privado enlace; mkfifo tubo; mkdir carpeta lab; printf 'name=x\nsensitive=1\n' >lab/.urb-lab; echo d >lab/dato
    printf 'a' >$'mal\e[31m.txt'; printf 'b' >.oculto
    local out; out="$(_tpy <<'P'
import tartaro_files as f, tartaro_box as b
from pathlib import Path
for i, t in enumerate(("enlace", "tubo", "carpeta", "noexiste")):
    try: f.take_in([t], Path(f"x{i}"), "closed"); print("PASA", t)
    except b.BoxError as e: print("no", e)
rows, secret = f.take_in(["privado", "lab/dato", "mal\033[31m.txt", ".oculto"], Path("e"), "closed")
print([r["nombre"] for r in rows], secret, oct(Path("e/privado").stat().st_mode & 0o777))
for p in ("lab/dato",):
    try: f.take_in([p], Path("y"), "internet"); print("PASA", p)
    except b.BoxError as e: print("no", e)
print(f.safe_name("../../etc/passwd"), f.safe_name("-rf"), f.safe_name("a.txt", {"a.txt"}), len(f.safe_name("ñ" * 300).encode()) <= 180)
P
)"
    assert_not_contains "$out" PASA
    assert_contains "$out" 'enlace es un enlace'; assert_contains "$out" 'es de un laboratorio'
    assert_contains "$out" "['privado', 'dato', 'mal_[31m.txt', '_oculto'] True 0o444"
    assert_contains "$out" '_etc-passwd _rf a-2.txt True'
}

test_tartaro_screen_filter() {
    local out; out="$(_tpy <<'P'
from tartaro_term import Filter
f = Filter()
assert f.feed(b"a\x1b]52;c;QUJD\x07b") == b"ab"
assert f.feed(b"\x1b]0;titulo\x1b\\c\x1bPq\x1b\\d") == b"cd"
assert f.feed(b"\x1b[31mrojo\x1b[0m\x1b[2J") == b"\x1b[31mrojo\x1b[0m\x1b[2J"
assert f.feed(b"\x1b[21tx") == b"x"
assert f.feed(b"\x1b") + f.feed(b"]52;c;") + f.feed(b"AA\x07z") == b"z"       # partido entre lecturas
assert f.feed("\u009d52;c;AA\u0007fin ñ".encode()) == "fin ñ".encode()
assert Filter(True).feed(b"\x1b[31mrojo\x1b[0m\r\n\x08\x07ok\x1bc") == b"rojo\nok"
print("bien")
P
)"; assert_eq "$out" bien
}

# Ollama de mentira: apunta lo que le piden
_ollama() {
    python3 -B - "$HOME/puerto" "$HOME/pedido" >/dev/null 2>&1 <<'P' &
import json, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
class H(BaseHTTPRequestHandler):
    def reply(self, data):
        raw = json.dumps(data).encode(); self.send_response(200); self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)
    def do_GET(self): self.note(""); self.reply({"models": [{"name": "falso"}]})
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); self.note(body["messages"][-1]["content"])
        self.reply({"model": "falso", "message": {"content": json.dumps({"respuesta": "eco: " + body["messages"][-1]["content"], "comandos": [], "ajustes": [], "necesita": [], "fuentes": []})}})
    def note(self, text): open(sys.argv[2], "a").write(f"{self.command} {self.path} {text}\n")
    def log_message(self, *_): pass
s = HTTPServer(("127.0.0.1", 0), H); open(sys.argv[1], "w").write(str(s.server_port)); s.serve_forever()
P
    OLLAMA=$!; local i
    for i in {1..50}; do [[ -s "$HOME/puerto" ]] && break; sleep 0.1; done
    mkdir -p .config/urb-tools
    printf 'AI_LOCAL_URL="http://127.0.0.1:%s"\nAI_LOCAL_MODEL="falso"\nTARTARO_MODEL_REQUESTS="2"\n' "$(<puerto)" >>.config/urb-tools/urb.conf
}

test_tartaro_model_broker_only_answers() {
    _ollama
    local out; out="$(AI_ENGINE=local AI_LOCAL_URL="http://127.0.0.1:$(<puerto)" AI_LOCAL_MODEL=falso _tpy <<'P'
import json, socket, tartaro_model as m
from pathlib import Path
log = []
b = m.Broker(Path("s"), 2, log.append); b.start()
def send(raw):
    s = socket.socket(socket.AF_UNIX); s.connect("s/modelo.sock"); s.sendall(raw); s.shutdown(socket.SHUT_WR)
    got = b""
    while x := s.recv(65536): got += x
    return json.loads(got)
for raw in (b"GET /api/tags HTTP/1.1\r\n\r\n", b'{"pregunta":"x","model":"otro"}', b'{"pregunta":5}', b"[" * 90000, b'{"pregunta":""}', json.dumps({"pregunta": "a" * 70000}).encode()):
    assert "error" in send(raw), raw[:30]
print(send(b'{"pregunta":"hola"}')["respuesta"]); send(b'{"pregunta":"dos"}')
print(send(b'{"pregunta":"tres"}')["error"]); b.close()
assert len(log) == 2 and "hola" not in json.dumps(log)
P
)"; kill "$OLLAMA"
    assert_contains "$out" 'eco: hola'; assert_contains "$out" 'máximo de 2'
    assert_eq "$(grep -vc '^GET /api/tags \|^POST /api/chat ' pedido)" 0
}

test_tartaro_sensitive_never_to_the_cloud() {
    _ready || return 0
    mkdir -p lab; printf 'name=x\nsensitive=1\n' >lab/.urb-lab; echo d >lab/dato
    printf '#!/bin/sh\nexit 0\n' >claude; chmod +x claude
    local out; out="$(URB_ODIN_CLAUDE="$HOME/claude" "$URB_HOME/bin/urb" -y --no-color tartaro run --profile model --engine claude --in lab/dato -- true 2>&1)"
    assert_contains "$out" 'Solo se admite un modelo local'
    # Y lo que sale de una sesión sensible no va a un laboratorio sin marcar
    mkdir -p urb-labs/uno; echo name=uno >urb-labs/uno/.urb-lab
    assert_contains "$(_tar run --sensitive --to lab:uno -- true 2>&1)" 'no está marcado como sensible'
}

test_tartaro_blue_refuses_links() {
    _b() { "$URB_HOME/bin/urb" --no-color blue "$@"; }
    _b workspace new caso >/dev/null; _b workspace use caso >/dev/null; _b cases new x >/dev/null
    cp "$FIXTURES/blue_linux.log" real.log; ln -s real.log enlace.log
    assert_contains "$(_b ingest linux enlace.log --tz UTC --year 2026 2>&1)" 'symbolic link'
    assert_contains "$(_b cases evidence C-001 enlace.log 2>&1)" 'symbolic link'
    assert_eq "$(find urb-blue -name '*.evidence' -o -name '*.source' -o -name '.source-*' | wc -l)" 0
    assert_contains "$(_b cases evidence C-001 real.log 2>&1)" 'Evidence copied'
}

test_tartaro_hud_shows_only_live_sessions() {
    local d="$XDG_DATA_HOME/urb-tools/tartaro" start stat p
    mkdir -p "$d/T-aaaaaa" "$d/T-bbbbbb"
    stat="$(<"/proc/$$/stat")"; read -ra stat <<<"${stat##*) }"; start="${stat[19]}"
    echo "Laboratorio $$ $start" >"$d/T-aaaaaa/hud"; echo "Internet $$ 1" >"$d/T-bbbbbb/hud"
    for p in god red blue; do
        out="$("$URB_HOME/godmode/hud/status.sh" "$HOME" 100 "$p")"
        assert_contains "$out" 'TÁRTARO Laboratorio'; assert_not_contains "$out" Internet; assert_not_contains "$out" '+1'
    done
    rm "$d/T-aaaaaa/hud"; assert_not_contains "$("$URB_HOME/godmode/hud/status.sh" "$HOME" 100 god)" 'TÁRTARO'
}

# --- Con Podman de verdad ------------------------------------------------------------
test_tartaro_closed_session_and_results() {
    _ready || return 0
    echo original >dato; mkdir sale; local out
    out="$(_tar run --in dato --to sale -- sh -c 'cat /entrada/dato; echo x >>/entrada/dato; ls -A /home; cd /salida; echo uno >uno.txt; ln -s /etc/passwd enlace; mkfifo tubo; exit 7' 2>&1)"; assert_eq $? 7
    assert_contains "$out" original; assert_contains "$out" 'enlace: es un enlace'; assert_contains "$out" 'tubo: no es un archivo normal'
    assert_eq "$(<dato)" original; assert_eq "$(ls sale | grep -vc '^tartaro-T-')" 1
    assert_eq "$(stat -c %a sale/uno.txt)" 600
    assert_contains "$(cat sale/tartaro-T-*.json)" "$(sha256sum <sale/uno.txt | cut -d' ' -f1)"
    # Otra sesión empieza vacía y no pisa lo anterior
    out="$(_tar run --to sale -- sh -c 'ls -A /tmp /salida | wc -w; echo otro >/salida/uno.txt' 2>&1)"; assert_eq $? 1
    assert_contains "$out" 'no se sobrescribe'; assert_eq "$(<sale/uno.txt)" uno
    assert_not_contains "$(_tar list)" abierta
    assert_eq "$(find "$XDG_DATA_HOME/urb-tools/tartaro" -type f ! -name sesion.json | wc -l)" 0
}

test_tartaro_limits_are_real() {
    _ready || return 0
    assert_contains "$(_tar run -- python3 -c 'bytearray(900*1024*1024)' 2>&1)" 'ha superado los 512 MB'
    local out; out="$(_tar run -- bash -c 'dd if=/dev/zero of=/tmp/g bs=1M count=300 2>&1 | grep -c "No space"; rm /tmp/g; truncate -s 5T /salida/hueco; for i in {1..200}; do sleep 9 & done 2>/dev/null; true' 2>&1)"
    assert_contains "$out" 'máximo de 128 procesos'; assert_contains "$out" 'hueco: con él se pasa de 100 MB'
    _tpy <<'P' || _fail "el tiempo no corta la sesión"
import os, subprocess, sys, time
import tartaro, tartaro_box as b
real = b.limits
b.limits = lambda: {**real(), "MINUTES": 0.05}   # 3 s
b.Box.verify = lambda *_: None
start = b.Box.start
def short(self): self.limit = {**self.limit, "MINUTES": 1}; start(self)
b.Box.start = short
t = time.monotonic(); code = tartaro.main(["run", "--", "sleep", "60"])
sys.exit(0 if code == 124 and time.monotonic() - t < 30 else 1)
P
}

test_tartaro_stops_when_isolation_is_not_confirmed() {
    _ready || return 0
    # Sin filtro, la sesión llega a Kali: la comprobación tiene que darse cuenta
    local out; out="$(_tpy 2>&1 <<'P'
import tartaro, tartaro_box as b
b.Box.filter = lambda self: None
try: tartaro.main(["run", "--profile", "lab", "--allow", "192.0.2.1:80", "--", "echo", "EJECUTADO"])
except b.BoxError as e: print("parado:", e)
P
)"
    assert_contains "$out" 'parado: no se ha podido confirmar'; assert_contains "$out" 'no llega a Kali'; assert_not_contains "$out" EJECUTADO
    out="$(_tar run --profile lab --allow 192.0.2.1:80 -- echo EJECUTADO 2>&1)"
    assert_contains "$out" 'no llega a 192.0.2.1:80'; assert_contains "$out" EJECUTADO
}

test_tartaro_killed_session_is_cleaned() {
    _ready || return 0
    local i pid
    _tar run -- sleep 97 >/dev/null 2>&1 &
    for i in {1..80}; do compgen -G "$XDG_DATA_HOME/urb-tools/tartaro/T-*/hud" >/dev/null && break; sleep 0.25; done
    read -r _ pid _ < <(cat "$XDG_DATA_HOME"/urb-tools/tartaro/T-*/hud); kill -9 "$pid"; wait 2>/dev/null
    assert_contains "$(_tar list)" interrumpida
    assert_contains "$(_tar clean)" 'resto(s) borrado(s)'
    assert_contains "$(_tar clean)" 'No hay restos'; assert_contains "$(_tar list)" 'cerrada · interrumpida'
}

test_tartaro_model_from_inside() {
    _ready || return 0
    _ollama
    local out; out="$(_tar run --profile model --engine local -- sh -c 'modelo hola; ls /modelo; curl -sm 2 http://127.0.0.1:11434 || echo sin red' 2>&1)"; kill "$OLLAMA"
    assert_contains "$out" 'eco: hola'; assert_contains "$out" 'sin red'
    assert_contains "$(_tar list)" '1 pregunta(s)'
    assert_not_contains "$(cat "$XDG_DATA_HOME"/urb-tools/tartaro/T-*/sesion.json)" hola
}

test_tartaro_terminal_open_export_and_restore() {
    _ready || return 0
    command -v script >/dev/null || return 0
    mkdir sale
    _keys() { sleep 6; printf '\n'; sleep 2; printf 'echo dentro-$((40+2)) >/salida/a.txt; cat /salida/a.txt\r'; sleep 1; printf 'exit\r'; sleep 2; printf 't\n'; sleep 1; }
    : >pantalla
    _type _keys "$HOME/pantalla" | TERM=xterm timeout 90 script -qefc "stty rows 24 cols 80; '$URB_HOME/bin/urb' --no-color tartaro open --to '$HOME/sale'; stty -a | tr ';' ' ' | grep -ow -- '-\?echo' | sed 's,^,eco=,'" pantalla >/dev/null 2>&1
    assert_contains "$(<pantalla)" '✓ no ve tus archivos'; assert_contains "$(<pantalla)" '✓ sin red'
    assert_eq "$(cat sale/a.txt 2>/dev/null)" 'dentro-42'
    assert_contains "$(tr -d '\r' <pantalla)" 'eco=echo'
    # En 80 columnas ninguna línea de la pantalla previa se parte
    assert_eq "$(tr -d '\r' <pantalla | grep '^  [│┌├└]' | awk '{ if (length($0) > 80) n++ } END { print n+0 }')" 0
}
