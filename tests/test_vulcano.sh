#!/usr/bin/env bash
# VULCANO: formato de las reglas, pruebas sin guardar, versiones, Sigma y pantalla.
_URB() { "$URB_HOME/bin/urb" --no-color "$@"; }
_vul() { _URB vulcano "$@"; }
_py() { python3 -B -c "import sys; sys.path.insert(0, '$URB_HOME/lib'); $1" "${@:2}"; }

# Un ataque en SRC-001, tráfico normal en SRC-002 y el hecho del ataque marcado
_vcase() {
    python3 -B "$URB_HOME/lib/demo_data.py" webs "$HOME/ataque.log" "$HOME/normal.log"
    _URB blue workspace new caso; _URB blue ingest web "$HOME/ataque.log"; _URB blue ingest web "$HOME/normal.log"
    _URB blue cases new 'Buscan páginas'
    VH="$(_URB jano --texto | grep -m1 '203.0.113.9' | grep -o 'H-[0-9]*')"
    _URB jano marca "$VH"; _vul normal SRC-002
} >/dev/null

test_vulcano_rule_format() {
    _py '
import pathlib
import vulcano_rules as v
rules, problems = v.read_all()
assert not problems and len(rules) >= 6, problems
for rule in rules.values():
    assert rule.factory and rule.mitre and rule.title, rule
    again = v.parse(v.text(rule))                    # escribirla y leerla da lo mismo
    assert again.same(rule) and again.version == rule.version, rule
good = "nombre = \"abc\"\ntipo = \"muchas\"\nveces = 3\n[busca]\n"
v.parse(good + "codigo = \">= 500\"")
bad = ("nombre = \"abc\"", "nombre = \"../x\"\n[busca]\ncodigo=1", good + "codigo = \"500 OR 1=1\"", good + "nada = 1", good + "codigo = true",
       good + "ruta = []", "orden = \"rm\"\n" + good + "codigo = 1", good.replace("3", "1") + "codigo = 1", good.replace("veces", "version = 0\nveces") + "codigo = 1",
       good + "fuente = \"otra\"", good + "ruta = \"a\\u001b[2J\"", good.replace("tipo", "mitre = \"1110\"\ntipo") + "codigo = 1", "no es toml")
for text in bad:
    try: v.parse(text)
    except ValueError: continue
    raise AssertionError(text)
' || _fail 'formato de regla'
}

test_vulcano_windows_same_alerts_as_before() {
    # El motor nuevo da las mismas alertas que el de la 1.0 con datos al azar
    _py '
import random, sqlite3, datetime as dt
from blue_store import create_database, open_database
from blue_detect import run
import vulcano
from pathlib import Path
import sys
def old(events, threshold, seconds):
    out = []
    for ip in sorted({e[1] for e in events if e[1]}):
        mine, spans, left = sorted((e[2], e[0]) for e in events if e[1] == ip), [], 0
        for right, (t, _) in enumerate(mine):
            while t - mine[left][0] > seconds: left += 1
            if right - left + 1 >= threshold:
                if spans and left <= spans[-1][1]: spans[-1] = (spans[-1][0], right)
                else: spans.append((left, right))
        out += [(ip, tuple(sorted(i for _, i in mine[a:b + 1]))) for a, b in spans]
    return sorted(out)
pick = random.Random(7)
for n in range(12):
    path = Path(sys.argv[1]) / f"{n}.sqlite3"
    create_database(path); db = open_database(path)
    db.execute("INSERT INTO sources(sha256,filename,kind,imported_at,snapshot) VALUES(1,1,\"windows\",1,1)")
    events = []
    for i in range(1, 300):
        ip, t = pick.choice(("", "192.0.2.1", "192.0.2.2", "192.0.2.3")), pick.randrange(40000)
        events.append((i, ip, t))
        stamp = (dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc) + dt.timedelta(seconds=t)).isoformat(timespec="microseconds")
        db.execute("INSERT INTO events(id,source_id,record,timestamp_original,timestamp_utc,host,event_type,username,ip,result,message) VALUES(?,1,?,1,?,1,4625,1,?,1,1)", (i, i, stamp, ip))
    db.commit()
    threshold, window = pick.choice(((5, 600), (3, 120), (8, 3000)))
    rule = vulcano.adjusted(threshold, window)
    made, _, _, unusable = run(db, rule, True)
    got = sorted((r[1], tuple(e[0] for e in db.execute("SELECT event_id FROM alert_events WHERE alert_id=? ORDER BY 1", (r[0],)))) for r in db.execute("SELECT id,ip FROM alerts"))
    assert got == old(events, threshold, window) and made == len(got) and unusable == sum(not e[1] for e in events), n
    assert run(db, rule, True)[:3] == (0, 0, 0)
' "$HOME" || _fail 'no da las mismas alertas'
}

test_vulcano_migrates_previous_databases() {
    _URB blue workspace new viejo >/dev/null
    local db="$HOME/urb-blue/viejo/blue.sqlite3" step
    # Formato 1.0 y formato 2, con una alerta ya hecha
    for step in 0 2; do
        rm -f "$db" "$db".*
        _py '
import sys, blue_store as b
db = b.connect(sys.argv[1]); db.executescript(b.SCHEMA)
if sys.argv[2] == "2": b.to_v2(db); db.execute("PRAGMA user_version=2")
db.execute("INSERT INTO alerts(rule,threshold,window_seconds,ip,first_time,last_time,created) VALUES(\"windows_4625\",5,600,\"192.0.2.7\",\"a\",\"b\",\"c\")"); db.commit()' "$db" "$step"
        assert_contains "$(_URB blue alerts)" 'A-001 | pending | 192.0.2.7 | 0 events | a - b | windows_4625 v1'
        assert_eq "$(compgen -G "$db.v$(( step ? step : 1 ))-*.bak" | wc -l)" 1
    done
}

test_vulcano_false_alarms_and_versions() {
    _vcase
    assert_contains "$(_URB jano regla "$VH" ciegas)" 'codigo = 404'
    local out; out="$(_vul cambia ciegas --veces 10 --segundos 60)"
    assert_contains "$out" 'malo    C-001    ✔ salta a los 4 s'
    assert_contains "$out" 'normal  SRC-002  ✗ salta 1 vez'
    assert_contains "$out" 'detecta 1 de 1 casos malos · 1 falsa alarma en 1 muestra normal'
    assert_contains "$out" '≥ 20    1/1 malos   0 falsas'
    assert_not_contains "$out" '%'
    # Probar no crea alertas ni toca el caso
    assert_contains "$(_vul prueba ciegas)" 'Estado: probada'
    assert_eq "$(_URB blue alerts)" ''
    # La alerta conserva la versión que la creó, y la activa sigue siendo esa
    assert_status 0 _vul activa ciegas
    assert_contains "$(_URB blue detect run)" 'ciegas v2: 2 created'
    assert_contains "$(_vul cambia ciegas --veces 20)" 'versión 3, como borrador'
    assert_contains "$(_vul)" 'sigue activa la versión 2'
    assert_contains "$(_URB blue detect run)" 'ciegas v2: 0 created'
    assert_contains "$(_URB blue alerts show A-001)" 'rule_version: 2'
    assert_status 1 _vul activa ciegas
    assert_status 0 _vul activa ciegas --sin-probar
    assert_contains "$(_URB blue detect run)" 'ciegas v3: 1 created'
    assert_status 0 _vul desactiva ciegas
    assert_not_contains "$(_URB blue detect run)" 'ciegas'
    # La de siempre también se puede apagar, y volver a encender
    assert_status 0 _vul desactiva windows_4625
    assert_not_contains "$(_URB blue detect rules)" 'windows_4625 v'
    assert_status 0 _vul activa windows_4625 --sin-probar
    assert_contains "$(_URB blue detect rules)" 'windows_4625 v1'
}

test_vulcano_labels_are_honest() {
    _vcase
    # Sin tráfico normal confirmado no se inventa un cero
    _vul normal SRC-002 >/dev/null
    local out; out="$(_vul web-404-masivos)"
    assert_contains "$out" 'falsas alarmas: no evaluado'
    assert_contains "$(_vul prueba web-404-masivos)" 'Estado: borrador'
    assert_contains "$(_vul cambia web-404-masivos --veces 10)" '1 alerta más sobre datos que nadie ha clasificado'
    # Un hecho no puede ser del incidente y normal a la vez
    assert_contains "$(_URB jano normal "$VH" 2>&1)" 'está marcado como parte del incidente'
    _URB jano marca "$VH" >/dev/null
    assert_contains "$(_URB jano normal "$VH")" 'es actividad normal confirmada en C-001'
    assert_contains "$(_URB jano marca "$VH" 2>&1)" 'está dado por normal'
    assert_contains "$(_URB jano "$VH")" 'Actividad normal confirmada en: C-001'
    assert_contains "$(_vul web-404-masivos)" 'normal  C-001    ✗ salta 1 vez'
    # Tu versión sustituye a la de fábrica, que no se toca
    assert_contains "$(cat "$HOME/.config/urb-tools/rules/web-404-masivos.toml")" 'version = 2'
    assert_contains "$(cat "$URB_HOME/config/rules/web-404-masivos.toml")" 'veces = 20'
}

test_vulcano_edited_by_hand() {
    _vcase
    _vul nueva mia fuente=web codigo=404 --veces 20 --segundos 60 >/dev/null
    local file="$HOME/.config/urb-tools/rules/mia.toml"
    _vul prueba mia >/dev/null
    # Cambiarla a mano sin subir la versión no reescribe la historia
    sed -i 's/veces = 20/veces = 30/' "$file"
    assert_contains "$(_vul prueba mia 2>&1)" 'sigue en la versión 1'
    sed -i 's/version = 1/version = 2/' "$file"
    assert_contains "$(_vul prueba mia)" 'mia v2'
    # Una regla rota se dice y no estorba a las demás
    printf 'nombre = "rota"\nejecuta = "rm"\n[busca]\ncodigo = 1\n' >"$HOME/.config/urb-tools/rules/rota.toml"
    ln -s /etc/passwd "$HOME/.config/urb-tools/rules/enlace.toml"
    local out; out="$(_vul --texto)"
    assert_contains "$out" 'no existe la clave ejecuta'; assert_contains "$out" 'enlace.toml: no es un archivo normal'; assert_contains "$out" 'mia v2'
    assert_status 1 _vul nueva 'a b' codigo=1
    assert_status 1 _vul nueva otra "ruta=x'; DROP TABLE events; --" 'codigo=1 OR 1'
    assert_status 2 _vul nueva otra
    assert_contains "$(_vul nueva otra "ruta=/a_b%'; DROP TABLE events; --")" 'otra v1'
    assert_contains "$(_URB blue status)" 'Events: 273'
}

test_vulcano_once_and_wildcards() {
    _vcase
    local out; out="$(_vul web-archivos-delicados)"
    assert_contains "$out" 'con una vez basta'; assert_contains "$out" 'normal  SRC-002  ✔ no salta'
    assert_not_contains "$out" 'OTRO NÚMERO'
    assert_status 0 _vul activa web-archivos-delicados --sin-probar
    assert_contains "$(_URB blue detect run)" 'web-archivos-delicados v1: 1 created'
    # % y _ son texto, no comodines; mayúsculas y minúsculas valen igual
    _URB blue ingest linux "$FIXTURES/blue_linux.log" >/dev/null
    _vul nueva porciento 'ruta=/copi_1' >/dev/null; _vul activa porciento --sin-probar >/dev/null
    _vul nueva grande 'ruta=/COPIA1' >/dev/null; _vul activa grande --sin-probar >/dev/null
    out="$(_URB blue detect run)"
    assert_contains "$out" 'porciento v1: 0 created'; assert_contains "$out" 'grande v1: 1 created'
}

test_vulcano_sigma() {
    _URB blue workspace new caso >/dev/null
    local out; out="$(_vul sigma web-404-masivos 2>/dev/null)"
    assert_contains "$out" 'category: webserver'; assert_contains "$out" 'sc-status: 404'; assert_contains "$out" 'timespan: 1m'; assert_contains "$out" '- c-ip'
    assert_contains "$(_vul sigma web-404-masivos 2>&1 >/dev/null)" 'no todos los conversores'
    out="$(_vul sigma windows-registro-borrado 2>&1)"
    assert_contains "$out" 'EventID: 1102'; assert_not_contains "$out" 'correlation'; assert_not_contains "$out" 'Aviso'
    assert_contains "$(_vul sigma ssh-fallos 2>&1)" '"Failed password"'
    assert_status 0 _vul sigma windows_4625 --output "$HOME/r.yml"
    assert_status 1 _vul sigma windows_4625 --output "$HOME/r.yml"
    _vul nueva suelta codigo=1 >/dev/null
    assert_contains "$(_vul sigma suelta 2>&1)" 'de qué fuente es'
    # El resultado no se pierde al combinarlo con varios eventos
    _vul nueva raro fuente=windows evento=4624,4625 resultado=failure >/dev/null
    out="$(_vul sigma raro 2>&1)"; assert_contains "$out" 'EventID: 4625'; assert_not_contains "$out" '4624'
    _vul nueva nunca fuente=windows evento=4624 resultado=failure >/dev/null
    assert_contains "$(_vul sigma nunca 2>&1)" 'no puede saltar'
    # Si hay un lector de YAML, lo que sale tiene que ser YAML de verdad
    python3 -c 'import yaml' 2>/dev/null || return 0
    python3 -c 'import sys,yaml; d=list(yaml.safe_load_all(open(sys.argv[1]))); assert d[1]["correlation"]["rules"]==[d[0]["name"]]' "$HOME/r.yml" || _fail 'YAML'
}

# --- La pantalla ------------------------------------------------------------------------
_vkeys() { tmux -L "$VSOCK" send-keys "$@"; }
_vshot() { tmux -L "$VSOCK" capture-pane -p; }
_vwait() {
    local n
    for (( n = 0; n < 60; n++ )); do [[ "$(_vshot)" == *"$1"* ]] && return 0; sleep 0.1; done
    _fail "no sale «$1» en:"$'\n'"$(_vshot)"; return 1
}
_vopen() {
    VSOCK="urbvul$$"
    LANG=C.UTF-8 LC_ALL=C.UTF-8 tmux -L "$VSOCK" -f /dev/null new-session -d -x "$1" -y "$2" "PS1='listo> ' bash --norc --noprofile"
    _vwait 'listo>' || return 1
    _vkeys "cd; clear; $URB_HOME/bin/urb $3; echo \"fin=\$?\"" Enter
}

test_vulcano_screen_forge() {
    command -v tmux >/dev/null || return 0
    _vcase
    _vopen 80 24 vulcano; _vwait '7 reglas'; _vwait 'Probar una regla no crea alertas'
    _vkeys /; _vwait 'Filtrar:'; _vkeys -l 404; _vkeys Enter; _vwait '1 reglas'
    _vkeys Enter; _vwait '¿Y CON OTRO NÚMERO?'; _vwait '≥ 20 veces'; _vwait '0 falsas alarmas en 1 muestra normal'
    # Al cambiar el número cambia el efecto, y no se guarda solo
    _vkeys Left; _vwait '≥ 10 veces'; _vwait '1 falsa alarma'; _vwait 'sin guardar'
    _vkeys Down Down Down; _vkeys Enter; _vwait 'normal SRC-002'; _vwait '10.0.0.15: 12 eventos'; _vkeys q
    _vwait 'PRUEBAS'; _vkeys a; _vwait 'cambios sin guardar'
    _vkeys p; _vwait 'Prueba anotada: probada'; _vwait 'v2'
    _vkeys a; _vwait 'Activa en este workspace'
    _vkeys s; _vwait 'web-404-masivos-v2.yml'
    _vkeys b; _vwait 'Busca (fuente=web codigo=404)'; _vkeys -l 'codigo= metodo=GET'; _vkeys Enter; _vwait 'metodo = GET'
    _vkeys q; _vwait 'sin guardarlos'; _vkeys s Enter; _vwait '1 reglas'; _vwait 'activa'
    _vkeys q; _vwait 'fin=0'; assert_not_contains "$(_vshot)" 'VULCANO'
    # Desde JANO, con la tecla v
    _vkeys 'clear; '"$URB_HOME"'/bin/urb jano' Enter; _vwait 'q salir'; _vkeys v; _vwait 'Nombre de la regla'; _vkeys -l nacida; _vkeys Enter
    _vwait 'nacida v1'; _vkeys q; _vwait 'Wireshark'; _vkeys q
    # Pequeña no se rompe, y Ctrl+C deja la terminal bien
    _vkeys 'clear; '"$URB_HOME"'/bin/urb vulcano nacida; echo "fin=$?"' Enter; _vwait 'nacida v1'
    tmux -L "$VSOCK" resize-window -x 50 -y 12; _vwait 'Agranda la terminal'
    tmux -L "$VSOCK" resize-window -x 120 -y 30; _vwait 'nacida v1'
    _vkeys C-c; _vwait 'fin=130'; _vkeys 'echo hola' Enter; _vwait 'hola'
    tmux -L "$VSOCK" kill-server 2>/dev/null
    assert_eq "$(_URB blue alerts)" ''
}

# Una regla en borrador que habría saltado se dice; no crea alertas ni insiste si la desactivas
test_vulcano_says_when_a_draft_would_fire() {
    local i out
    _URB blue workspace new caso >/dev/null
    for i in $(seq 10 25); do echo "2026-12-31T02:10:$i+00:00 web01 sshd[9]: Failed password for admin from 203.0.113.50 port 41 ssh2"; done >"$HOME/a.log"
    _URB blue ingest linux "$HOME/a.log" >/dev/null
    out="$(_URB blue detect run)"
    assert_contains "$out" '0 created'; assert_contains "$out" 'ssh-fallos no está activa, pero habría avisado 1 vez'
    assert_eq "$(_URB blue alerts)" ''
    # El comando que propone funciona tal cual
    assert_contains "$out" 'urb vulcano activa ssh-fallos --sin-probar'
    assert_ok _URB vulcano activa ssh-fallos --sin-probar
    assert_contains "$(_URB blue detect run)" '1 created'
    assert_ok _URB vulcano desactiva ssh-fallos
    assert_not_contains "$(_URB blue detect run)" 'ssh-fallos no está activa'
}

test_vulcano_warns_about_new_linux_accounts() {
    _URB blue workspace new cuentas >/dev/null
    printf '%s\n' '2026-11-12T10:00:00+00:00 srv useradd[10]: new user: name=intruso, UID=1002, GID=1002, home=/home/intruso, shell=/bin/bash, from=/dev/pts/0' \
        '2026-11-12T12:00:00+00:00 srv useradd[11]: new user: name=otro, UID=0, GID=0, home=/root, shell=/bin/bash, from=none' \
        '2026-11-12T14:00:00+00:00 srv useradd[12]: new user: name=mysql, UID=112, GID=120, home=/nonexistent, shell=/usr/sbin/nologin, from=none' \
        '2026-11-12T16:00:00+00:00 srv app[13]: useradd[1]: new user: name=x, UID=1003, home=/home/x' >"$HOME/auth.log"
    _URB blue ingest linux "$HOME/auth.log" >/dev/null
    # Dos cuentas de verdad; ni la de un paquete ni un texto que lo imita
    assert_contains "$(_URB blue detect run)" 'linux-usuario-nuevo no está activa, pero habría avisado 2 veces'
    _URB vulcano activa linux-usuario-nuevo --sin-probar >/dev/null
    assert_contains "$(_URB blue detect run)" '2 created'
}
