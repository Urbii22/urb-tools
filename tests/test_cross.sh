#!/usr/bin/env bash
# MÍMIR y ARIADNA mirando RED y BLUE. Datos inventados, direcciones de documentación.

_curb() { "$URB_HOME/bin/urb" --no-color "$@"; }
_cline() { printf '%s srv sshd[1]: %s password for %s from %s port 4000 ssh2\n' "$(date -u -d "@$1" +%Y-%m-%dT%H:%M:%S+00:00)" "$2" root "$3"; }
_csetup() {
    cd "$HOME" || return
    _curb red lab new uno --target 192.0.2.1; _curb red findings add 'Panel sin clave' --desc 'Equipo 192.0.2.1'
    _curb red lab new dos --target 192.0.2.10; _curb red findings add 'Puerto raro' --desc 'Equipo 192.0.2.10'
    _curb blue workspace new caso; _curb blue cases new 'Incidente en 192.0.2.1'
} >/dev/null 2>&1

test_cross_mimir_finds_findings_and_cases() {
    local out ref
    _csetup
    out="$(_curb mimir --texto 192.0.2.1)"
    assert_contains "$out" 'Panel sin clave'; assert_contains "$out" 'RED/uno'
    assert_contains "$out" 'C-001 Incidente en 192.0.2.1'; assert_contains "$out" 'BLUE/caso'
    # Una IP se busca exacta
    assert_not_contains "$out" 'Puerto raro'
    assert_contains "$(_curb mimir --texto 192.0.2.10)" 'Puerto raro'
    assert_not_contains "$(_curb mimir --texto 2>/dev/null)" 'Panel'
    # Lo sensible solo sale estando dentro
    (cd urb-labs/uno && _curb red lab sensitive on) >/dev/null; _curb blue workspace sensitive on >/dev/null
    assert_status 1 _curb mimir --texto 192.0.2.1
    assert_contains "$(cd urb-labs/uno && _curb mimir --texto 192.0.2.1)" 'Panel sin clave'
    assert_contains "$(URB_PROFILE=blue _curb mimir --texto 192.0.2.1)" 'Incidente en'
    # Ver uno: con su procedencia, y nunca uno sensible por su referencia
    out="$(python3 -B "$URB_HOME/lib/mimir.py" show "F:F-001:$HOME/urb-labs/dos")"
    assert_contains "$out" 'Procedencia: RED / dos / F-001'
    assert_status 1 python3 -B "$URB_HOME/lib/mimir.py" show "F:F-001:$HOME/urb-labs/uno"
    assert_status 1 python3 -B "$URB_HOME/lib/mimir.py" show "F:../../x:$HOME"
}

test_cross_ariadna_says_what_left_a_trace() {
    local now i out
    _csetup; now="$(date +%s)"; cd urb-labs/uno || return
    assert_contains "$(_curb ariadna rastro)" 'Ningún espacio de BLUE puede leer'
    for (( i = 0; i < 12; i++ )); do _cline $(( now - 60 + i * 2 )) Failed 203.0.113.9; done >"$HOME/auth.log"
    _curb blue ingest linux "$HOME/auth.log" >/dev/null
    _curb blue link add uno >/dev/null
    assert_contains "$(_curb ariadna rastro)" 'No hay pasos apuntados'
    _curb ariadna paso 'Fuerza bruta SSH' --resultado funciona >/dev/null
    out="$(_curb ariadna rastro)"
    assert_contains "$out" 'Con rastro: 1 de 1. Vistos por VULCANO: 0'
    _curb jano --texto >/dev/null
    out="$(_curb ariadna rastro)"; assert_contains "$out" 'dejó rastro (H-001, 12 registros en caso)'
    # Con la alerta de una regla, detectado; si es un falso positivo, no
    _curb blue detect >/dev/null 2>&1
    if [[ "$(_curb blue alerts list)" != *A-001* ]]; then
        python3 - "$HOME/urb-blue/caso/blue.sqlite3" <<'P'
import sqlite3, sys
db = sqlite3.connect(sys.argv[1])
db.execute("INSERT INTO alerts(rule,threshold,window_seconds,ip,first_time,last_time,created) VALUES('ssh_fuerza',5,60,'203.0.113.9','x','x','x')")
db.execute("INSERT INTO alert_events SELECT 1,id FROM events"); db.commit()
P
    fi
    out="$(_curb ariadna rastro)"; assert_contains "$out" 'detectado: A-001'; assert_contains "$out" 'Vistos por VULCANO: 1'
    # Otra hora: no es «sin rastro», es que no hay datos
    python3 - <<'P'
import json, pathlib
p = pathlib.Path("ariadna/campaign.json"); d = json.loads(p.read_text())
for m in d["marks"].values():
    for e in m.get("log", []): e["at"] -= 90000
p.write_text(json.dumps(d))
P
    assert_contains "$(_curb ariadna rastro)" 'sin datos de esa hora'
    # Al retirar el vínculo deja de mirar
    _curb blue link remove uno >/dev/null
    assert_contains "$(_curb ariadna rastro)" 'Ningún espacio de BLUE puede leer'
}
