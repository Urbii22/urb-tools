#!/usr/bin/env bash
# JANO: la línea temporal de BLUE. Los registros y capturas son inventados y se
# generan en cada prueba; las direcciones son de documentación (RFC 5737).
_URB() { "$URB_HOME/bin/urb" --no-color "$@"; }
_jano() { _URB jano "$@"; }
_jws() { _URB blue workspace new caso >/dev/null; }
# _ssh FICHERO SEGUNDO Failed|Accepted usuario IP → una línea de auth.log
_ssh() { printf '%s srv sshd[1]: %s password for %s from %s port 4000 ssh2\n' "$(date -u -d "@$(( 1794477600 + $2 ))" +%Y-%m-%dT%H:%M:%S+00:00)" "$3" "$4" "$5" >>"$1"; }

test_jano_login_facts_from_logs() {
    _jws
    assert_contains "$(_jano)" 'Todavía no hay nada que mirar'
    local log="$HOME/auth.log" i out id
    for (( i = 0; i < 12; i++ )); do _ssh "$log" $(( i * 2 )) Failed root 203.0.113.9; done
    _ssh "$log" 30 Accepted root 203.0.113.9
    # Un despiste y un acceso normal no llaman la atención
    _ssh "$log" 4000 Failed ana 10.0.0.5
    _ssh "$log" 4010 Accepted ana 10.0.0.5
    _ssh "$log" 4020 Accepted ana 10.0.0.5
    printf 'ruido ilegible\n' >>"$log"
    _URB blue ingest linux "$log" >/dev/null
    out="$(_jano --texto)"
    assert_contains "$out" '10:00:00 ! H-001  12 accesos fallidos a srv desde 203.0.113.9 (root)  [LOG]'
    assert_contains "$out" '10:00:30 ! H-002  root inicia sesión en srv desde 203.0.113.9 tras 12 fallos'
    assert_contains "$out" 'podría ser: acceso con contraseña adivinada (3 indicios)'
    assert_contains "$out" 'o también: la persona se equivocó'
    assert_contains "$out" '11:06:40   H-003  ana no consigue entrar en srv desde 10.0.0.5'
    assert_contains "$out" 'ana inicia sesión en srv desde 10.0.0.5 (2 veces)'
    assert_contains "$out" '1 línea sin leer'
    assert_contains "$out" '1 hueco sin nada'
    # Las tres formas dan lo mismo, y repetir no cambia nada
    assert_eq "$(_URB blue timeline --texto)" "$out"
    assert_eq "$(_URB jan --texto)" "$out"
    # El detalle vuelve al registro original
    out="$(_jano h-2)"
    assert_contains "$out" '12 fallos desde el mismo sitio en los 30 s anteriores'
    assert_contains "$out" 'viene de fuera de la red interna'
    assert_contains "$out" 'Sale de 13 registros'
    assert_contains "$out" '(auth.log:1)'
    assert_contains "$(_jano --texto --filtro ANA)" '2 hechos'
    assert_contains "$(_jano --texto --tz +01:00)" '11:00:00 ! H-001'
    # Con más datos, los hechos anteriores conservan su número
    _ssh "$HOME/otro.log" -3600 Accepted eva 10.0.0.7
    _URB blue ingest linux "$HOME/otro.log" >/dev/null
    out="$(_jano --texto)"
    assert_contains "$out" 'H-005  eva inicia sesión en srv'
    assert_contains "$out" 'H-001  12 accesos fallidos'
    assert_status 1 _jano H-099
    assert_status 2 _jano nada
    assert_status 2 _jano H-001 H-002
}

test_jano_limits_file_and_untimed_events() {
    _jws
    local log="$HOME/auth.log" i conf="$XDG_CONFIG_HOME/urb-tools/jano.conf"
    for (( i = 0; i < 4; i++ )); do _ssh "$log" $(( i * 60 )) Failed ana 10.0.0.5; done
    printf 'Nov 12 10:15:00 srv sshd[3]: Failed password for ana from 10.0.0.5 port 1 ssh2\n' >>"$log"
    _URB blue ingest linux "$log" >/dev/null
    local out; out="$(_jano --texto)"
    assert_contains "$out" 'H-001  4 accesos fallidos'
    assert_not_contains "$out" '!'
    # Sin año ni zona no se sabe cuándo fue: se dice, no se coloca a ojo
    assert_contains "$out" '1 línea sin hora fiable'
    mkdir -p "${conf%/*}"; printf 'FALLOS_ACCESO="3"\n' >"$conf"
    assert_contains "$(_jano --texto)" '! H-001  4 accesos fallidos'
    printf 'FALLO_ACCESO="3"\n' >"$conf"
    assert_contains "$(_jano --texto 2>&1)" 'no existe el límite FALLO_ACCESO'
    printf 'FALLOS_ACCESO="muchos"\n' >"$conf"
    assert_contains "$(_jano --texto 2>&1)" 'límite no válido'
    assert_contains "$(URB_PYTHON=/nonexistent _jano 2>&1)" 'necesita python3'
}

test_jano_strips_terminal_controls() {
    _jws
    printf 'Timestamp,EventID,Host,User,IP,Message\n2026-11-12T10:00:00Z,4624,PC\033]0;x\007,ma\033[31mria,10.0.0.5,hola\033[2J\n' >"$HOME/w.csv"
    _URB blue ingest windows "$HOME/w.csv" >/dev/null
    assert_not_contains "$(_jano --texto; _jano H-001)" $'\033'
}

test_jano_own_lists() {
    _jws
    local log="$HOME/auth.log" list="$HOME/lista.csv" i out
    for (( i = 0; i < 6; i++ )); do _ssh "$log" $(( i * 2 )) Failed root 203.0.113.9; done
    _ssh "$log" 60 Accepted ana 198.51.100.40
    _ssh "$log" 90 Accepted eva 10.0.0.7
    _URB blue ingest linux "$log" >/dev/null
    printf '%s\n' '# mi lista' 'indicador,nota' '203.0.113.9,visto en marzo' '198.51.100.32/27,red alquilada' \
        'hxxps://malo[.]example/ruta,phishing' '*.otro.example,' 'esto no vale,' >"$list"
    assert_contains "$(_URB blue iocs add "$list")" 'L-001 imported: 4 entries, 2 skipped'
    assert_contains "$(_URB blue iocs add "$list")" 'already imported'
    out="$(_jano --texto)"
    assert_contains "$out" '203.0.113.9, en tu lista, intenta entrar en srv, 6 veces'
    assert_contains "$out" '198.51.100.40, en tu lista, entra en srv'
    assert_not_contains "$out" '10.0.0.7, en tu lista'
    assert_contains "$(_jano "$(grep -o 'H-[0-9]*  198' <<<"$out" | cut -c1-5)")" 'es de 198.51.100.32/27, que está en lista.csv, importada el'
    # Sin la lista, sus hechos desaparecen
    assert_status 0 _URB blue iocs remove L-001
    assert_not_contains "$(_jano --texto)" 'en tu lista'
    printf 'nada\n' >"$HOME/vacia.txt"; assert_status 1 _URB blue iocs add "$HOME/vacia.txt"
}

test_jano_list_formats() {
    python3 -B - "$URB_HOME" <<'P' || _fail 'list formats'
import sys
sys.path.insert(0, sys.argv[1] + "/lib")
from blue_iocs import classify, read_list
for text, want in {"1.2.3.4": ("ip", "1.2.3.4"), "1.2.3.4:443": ("ip", "1.2.3.4"), "http://1.2.3.4/x": ("ip", "1.2.3.4"),
                   "10.0.0.0/8": ("net", "10.0.0.0/8"), "1.2.3.4/32": ("ip", "1.2.3.4"), "2001:db8::1": ("ip", "2001:db8::1"),
                   "[2001:db8::1]": ("ip", "2001:db8::1"), "Malo[.]Example": ("domain", "malo.example"),
                   "españa.example": ("domain", "xn--espaa-rta.example"), "indicador": None, "a b.com": None, "": None, "..": None}.items():
    assert classify(text) == want, (text, classify(text))
assert read_list(b"a.example;1.2.3.4;nota\n")[0] == {"a.example": ("domain", "1.2.3.4 \u00b7 nota")}
P
}
