#!/usr/bin/env bash
# ARIADNA y recon web. La web de prueba escucha solo en 127.0.0.1; la pantalla
# se prueba en un tmux propio. Los escaneos son ficheros: no se lanza nmap.
source "$URB_HOME/tests/test_scans.sh"
for _f in $(compgen -A function test_); do unset -f "$_f"; done; unset _f

_ari() { _URB ariadna "$@"; }
_scan() { _run "t_default_2026111$1-090000" $(( 1794300000 + $1 * 86400 )) 1 "${@:2}"; }
# Añade a un XML qué puertos dijo nmap que miraba
_covers() { sed -i "s|^<host>|<scaninfo type=\"connect\" protocol=\"tcp\" services=\"$2\"/>\n&|;t" "$(_LAB)/scans/t_default_2026111$1-090000.xml"; }
_web() {
    local i
    python3 -B "$URB_HOME/tests/fixtures/ariadna_web.py" "$HOME/port" "$HOME/hits" "$@" & WEB_PID=$!
    for (( i = 0; i < 50; i++ )); do [[ -s "$HOME/port" ]] && break; sleep 0.1; done
    WEB_PORT="$(<"$HOME/port")"
}
_web_stop() { kill "$WEB_PID"; wait "$WEB_PID" 2>/dev/null; rm -f "$HOME/port"; }

test_report_warns_about_missing_evidence() {
    _newlab
    _scan 0 '127.0.0.1|tcp|22|open|ssh||'
    _URB red findings add 'Sin pruebas' >/dev/null
    assert_contains "$(_URB red report preview 2>&1 >/dev/null)" 'Findings without evidence: F-001'
    assert_ok _URB red report generate --output "$HOME/i.md"
    assert_status 2 _URB red report preview --otra
}
