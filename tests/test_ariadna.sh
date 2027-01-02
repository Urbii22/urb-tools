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

test_ariadna_map_from_nmap_without_duplicates() {
    _newlab
    assert_contains "$(_ari)" 'mapa está vacío'
    _scan 0 '127.0.0.1|tcp|22|open|ssh|OpenSSH|9' '127.0.0.1|tcp|3306|open|mysql||' '127.0.0.1|tcp|25|closed|smtp||'
    local out; out="$(_ari --texto)"
    assert_contains "$out" '2 caminos abiertos'
    assert_contains "$out" '├─ ◌ 22/tcp ssh  OpenSSH 9  [S-001 · nuevo]'
    assert_not_contains "$out" '25/tcp'
    # Otro escaneo que solo miró el 22 no dice nada del 3306
    _scan 1 '127.0.0.1|tcp|22|open|ssh|OpenSSH|9'; _covers 1 '1-1000'
    out="$(_ari --texto)"
    assert_eq "$(grep -c '22/tcp' <<<"$out")" 1
    assert_contains "$out" '2 caminos abiertos'
    # Uno que sí lo miró lo atenúa, sin borrarlo
    _scan 2 '127.0.0.1|tcp|22|open|ssh|OpenSSH|9'; _covers 2 '1-65535'
    out="$(_ari --texto)"
    assert_contains "$out" 'ya no aparece en S-003'
    assert_contains "$out" '1 camino abierto'
    # Con --open, nmap omite el equipo si ya no tiene nada abierto
    printf '%s\n' '<nmaprun start="1794900000"><scaninfo type="connect" protocol="tcp" services="22"/>' \
        '<runstats><finished exit="success"/><hosts up="1" down="0" total="1"/></runstats></nmaprun>' \
        >"$(_LAB)/scans/127.0.0.1_default_20261117-090000.xml"
    assert_contains "$(_ari --texto | grep '22/tcp')" 'ya no aparece en S-004'
    # Si el equipo no respondió, no se sabe nada
    sed -i 's/up="1" down="0"/up="0" down="1"/' "$(_LAB)/scans/127.0.0.1_default_20261117-090000.xml"
    assert_not_contains "$(_ari --texto | grep '22/tcp')" 'ya no aparece'
    # Consultar no crea el mapa
    assert_fail test -e "$(_LAB)/ariadna"
}

test_ariadna_steps_results_and_reopened_paths() {
    _newlab
    _scan 0 '127.0.0.1|tcp|22|open|ssh||' '127.0.0.1|tcp|80|open|http||'
    assert_contains "$(_ari paso 'subir una shell' --en 80 --resultado falla --nota 'pide sesión')" 'P-001 apuntado: no funcionó'
    assert_contains "$(_ari --texto)" '○ P-001 subir una shell'
    _URB red findings add 'Clave por defecto' >/dev/null
    assert_ok _ari paso 'admin con clave por defecto' --en 80 --acceso admin --hallazgo f-1
    local out; out="$(_ari caminos)"
    # Lo que falló antes del acceso vuelve, primero y con el motivo
    assert_contains "$(sed -n 3,4p <<<"$out")" 'P-001 subir una shell  repetir: ahora tienes acceso (admin, P-002)'
    assert_contains "$out" '127.0.0.1:22/tcp'
    assert_contains "$(_ari F-001 | head -n 1)" 'P-002 admin con clave'
    assert_ok _ari resultado P-1 falla 'tampoco como admin'
    assert_not_contains "$(_ari caminos)" 'P-001'
    assert_contains "$(_ari P-001)" 'tampoco como admin'
    assert_status 2 _ari resultado 22 quizas
    assert_status 1 _ari resultado 99 falla
    assert_status 1 _ari paso x --hallazgo F-009
}

test_ariadna_discard_scope_and_untrusted_text() {
    _newlab
    _scan 0 '127.0.0.1|tcp|22|open|ssh||' '10.9.9.9|tcp|80|open|http|<b>[x](http://m)|'
    sed -i 's/<b>/\&lt;b\&gt;/' "$(_LAB)"/scans/*.xml
    assert_status 2 _ari descarta 22
    assert_ok _ari descarta 22 'clave pública, sin contraseña'
    assert_contains "$(_ari --texto)" '0 caminos abiertos, 1 descartado'
    assert_not_contains "$(_ari --texto)" '22/tcp'
    assert_contains "$(_ari --todo)" 'descartado: clave pública'
    # Fuera del alcance se ve, pero no se toca
    assert_contains "$(_ari --texto)" 'fuera de alcance'
    assert_status 1 _ari resultado 10.9.9.9:80/tcp funciona
    assert_status 1 _ari paso x --en 80
    assert_status 1 _ari alcance --permitir 'no válido; rm'
    assert_status 1 _ari alcance --hasta 31-12-2026
    assert_ok _ari alcance --permitir '127.0.0.1, 10.9.9.0/24' --autoriza 'Empresa' --hasta 2020-01-01
    assert_ok _ari resultado 80 funciona $'nota\e[31m <script>'
    assert_contains "$(_ari --texto)" 'El permiso terminó el 2020-01-01'
    assert_ok _ari recupera 22
    assert_contains "$(_ari caminos)" '22/tcp'
    assert_ok _ari exporta --output "$HOME/mapa.md"
    assert_status 1 _ari exporta --output "$HOME/mapa.md"
    assert_contains "$(<"$HOME/mapa.md")" '\<script\>'
    assert_not_contains "$(<"$HOME/mapa.md")" '](http'
    assert_not_contains "$(<"$HOME/mapa.md")" $'\e'
    # Un mapa dañado no se pisa
    printf 'roto' >"$(_LAB)/ariadna/campaign.json"
    assert_status 1 _ari descarta 22 otra
    assert_eq "$(<"$(_LAB)/ariadna/campaign.json")" roto
}

test_ariadna_parallel_steps_are_all_kept() {
    _newlab
    local i; for i in 1 2 3 4 5 6; do _ari paso "paso $i" >/dev/null & done; wait
    assert_eq "$(_ari --texto | grep -o 'P-00[0-9]' | sort -u | wc -l)" 6
}

test_ariadna_report_map_and_missing_evidence() {
    _newlab
    _scan 0 '127.0.0.1|tcp|22|open|ssh||'
    _URB red findings add 'Sin pruebas' >/dev/null
    assert_contains "$(_URB red report preview 2>&1 >/dev/null)" 'Findings without evidence: F-001'
    assert_not_contains "$(_URB red report preview 2>/dev/null)" 'Mapa de la auditoría'
    assert_contains "$(_URB red report preview --map 2>/dev/null)" 'Mapa de la auditoría: demo'
    assert_ok _URB red report generate --map --output "$HOME/i.md"
    assert_contains "$(<"$HOME/i.md")" 'Mapa de la auditoría'
    assert_status 2 _URB red report preview --otra
}

test_recon_web_only_gets_linked_pages() {
    _newlab; _no_gobuster; _web
    _scan 0 "127.0.0.1|tcp|${WEB_PORT}|open|http|Server|"
    assert_contains "$(_URB red recon web --dry-run)" 'no se ha enviado nada'
    assert_fail test -e "$HOME/hits"
    local out; out="$(_URB red recon web --rate 20)"
    _web_stop
    assert_contains "$out" 'W-001'
    # Solo GET, cada página una vez, sin cerrar sesión ni pedir ficheros
    assert_eq "$(sort "$HOME/hits" | tr '\n' ' ')" 'GET / GET /admin GET /ayuda GET /login GET /no-existe GET /upload?id=7 '
    out="$(_ari --texto)"
    assert_contains "$out" 'PHP/8.1'
    assert_contains "$out" '/login  formulario'
    assert_contains "$out" '/upload?id  formulario, parámetros'
    assert_contains "$out" '/admin  pide permiso (403)'
    assert_contains "$out" '/logout  sin visitar'
    assert_contains "$out" '● /ayuda'
    assert_contains "$out" 'otro.example  otro sitio enlazado  [W-001 · fuera de alcance · nuevo]'
    assert_not_contains "$out" 'no-existe'
    assert_not_contains "$out" $'\e'
    assert_contains "$(_ari /login)" 'Formulario POST → /entrar: usuario, clave'
    # El valor de un parámetro puede ser una clave: no se guarda
    assert_not_contains "$(cat "$(_LAB)"/scans/web/W-001.json)" 'id=7'
    assert_ok _ari paso entra --en /login --acceso admin
    assert_contains "$(_ari --texto)" '● /login'
    assert_contains "$(_ari caminos)" '/admin  repetir: ahora tienes acceso (admin, P-001)'
}

test_recon_web_limits_and_refusals() {
    _newlab; _no_gobuster
    assert_status 1 _URB red recon web
    assert_status 2 _URB red recon web --pages 201
    _web '<a href="/fuera">x</a><a href="/muchas">x</a>'
    local out; out="$(_URB red recon web --port "$WEB_PORT" --pages 6 --rate 20)"
    assert_contains "$out" 'tope de páginas'
    assert_eq "$(wc -l <"$HOME/hits")" 6
    out="$(_ari --texto)"
    assert_contains "$out" '169.254.169.254  otro sitio enlazado'
    # Velocidad: 4 peticiones a 4 por segundo tardan al menos 0,7 s
    local t0; t0="$(date +%s%N)"
    _URB red recon web --port "$WEB_PORT" --pages 4 --rate 4 >/dev/null
    assert_ok test $(( ($(date +%s%N) - t0) / 1000000 )) -ge 700
    # Permiso terminado, fuera del alcance o dirección pública: no sale nada
    : >"$HOME/hits"
    _ari alcance --hasta 2020-01-01 >/dev/null
    assert_status 1 _URB red recon web --port "$WEB_PORT"
    _ari alcance --hasta '' --permitir 10.0.0.0/8 >/dev/null
    assert_status 1 _URB red recon web --port "$WEB_PORT"
    assert_eq "$(<"$HOME/hits")" ''
    _web_stop
    _URB red lab new otro --target 8.8.8.8 >/dev/null
    assert_contains "$(_URB red recon web --port 80 2>&1)" 'dirección pública'
    # Un puerto cerrado se cuenta como error, no como web
    _URB red lab use demo >/dev/null
    _ari alcance --permitir 127.0.0.1 >/dev/null
    assert_status 1 _URB red recon web --port "$WEB_PORT"
}

test_ariadna_screen() {
    command -v zsh >/dev/null && command -v tmux >/dev/null || return 0
    source "$URB_HOME/tests/test_mimir.sh"
    _newlab
    _scan 0 '127.0.0.1|tcp|22|open|ssh||' '127.0.0.1|tcp|80|open|http||'
    _mstart 80 24
    _mkeys 'ariadna' Enter
    _mwait 'redes o dominios'; _mkeys Enter
    _mwait 'autoriza'; _mkeys Enter
    _mwait 'Hasta cu'; _mkeys Enter
    _mwait '2 caminos abiertos'
    assert_eq "$(_mscreen | awk 'length($0) > 80')" ''
    _mkeys Down Enter; _mwait 'Origen:  S-001'
    _mkeys 2; _mwait 'Nota'; _mkeys 'pide clave' Enter
    _mwait '1 camino abierto'; _mwait '○ 22/tcp ssh  pide clave'
    _mkeys n; _mwait 'Paso nuevo'; _mkeys 'mirar versiones' Enter; _mwait '3 sin probar'
    _mkeys 3; _mwait 'hallazgo'; _mkeys Enter; _mwait 'P-001 mirar versiones'
    _mkeys Down Down x; _mwait 'Por qué'; _mkeys 'no toca' Enter; _mwait '1 descartado'
    # Se refresca sola cuando termina otro escaneo
    _scan 1 '127.0.0.1|tcp|8443|open|https||'; _URB red scans >/dev/null
    _mwait '8443/tcp https'
    _mkeys c; _mwait 'Caminos abiertos ═'
    _mkeys q; sleep 0.5
    _mkeys 'echo eco-$((40+2))' Enter; _mwait 'eco-42'
    _mkeys 'ariadna p-1' Enter; _mwait 'P-001 mirar versiones'
    _mkeys C-c; sleep 0.5; _mkeys 'echo eco-$((40+3))' Enter; _mwait 'eco-43'
    _mstop
}

test_red_recon_warns_outside_scope_without_blocking() {
    _newlab
    local out rc target
    _dry() { _URB red recon quick --dry-run --target "$1" 2>&1; }
    # Sin alcance apuntado no hay aviso ni se crea el mapa
    assert_not_contains "$(_dry 10.0.0.9)" 'alcance'
    assert_fail test -e "$(_LAB)/ariadna"
    assert_ok _ari alcance --permitir '10.0.0.0/24, 192.168.1.10-20, *.app.local' --autoriza yo
    for target in 10.0.0.9 10.0.0.0/25 10.0.0.5-9 192.168.1.12-15 web.app.local; do
        assert_not_contains "$(_dry "$target")" 'alcance' "$target"
    done
    for target in 10.0.1.9 10.0.0.0/16 192.168.1.12-25 app.example; do
        out="$(_dry "$target")"; rc=$?
        assert_contains "$out" "$target está fuera del alcance"
        assert_contains "$out" 'Command  nmap'
        assert_eq "$rc" 0
    done
    assert_ok _ari alcance --hasta 2020-01-01
    assert_contains "$(_dry 10.0.0.9)" 'El permiso terminó el 2020-01-01'
    # Un mapa dañado no impide escanear, pero se dice
    printf '{roto' >"$(_LAB)/ariadna/campaign.json"
    out="$(_dry 10.0.0.9)"
    assert_contains "$out" 'No se ha podido comprobar el alcance'
    assert_contains "$out" 'Command  nmap'
}

# Como si gobuster no estuviera, aunque lo tenga el equipo
_no_gobuster() {
    mkdir -p "$HOME/sin"; ln -s /usr/bin/* "$HOME/sin/"; rm -f "$HOME/sin/gobuster"
    export PATH="$HOME/sin"
}

# gobuster de mentira: contesta como la 3.8 y apunta con qué lo llaman
_gobuster() {
    mkdir -p "$HOME/gb"; printf 'admin\nayuda\n' >"$HOME/lista.txt"
    cat >"$HOME/gb/gobuster" <<'G'
#!/usr/bin/env bash
printf '%s\n' "$*" >>"$HOME/gb/calls"
if [[ -f "$HOME/gb/comodin" && "$*" != *--exclude-length* ]]; then
    echo 'Error: the server returns a status code that matches the provided options for non existing urls. http://x/y => 200 (Length: 12). To continue please exclude the status code or the length' >&2; exit 1
fi
printf '.htaccess            (Status: 403) [Size: 218]\n'
printf '\e[32moculta\e[0m              (Status: 200) [Size: 26]\n'
printf '/secreto             (Status: 301) [Size: 235] [--> http://10.0.0.1/secreto/]\n'
printf 'privado              (Status: 403) [Size: 20]\nlogout               (Status: 200) [Size: 2]\n'
G
    chmod +x "$HOME/gb/gobuster"; export PATH="$HOME/gb:$PATH"
}

test_recon_web_also_tries_names_with_gobuster() {
    _newlab; _gobuster; _web '<a href="/login">x</a>'
    _scan 0 "127.0.0.1|tcp|${WEB_PORT}|open|http|Server|"
    local out; out="$(_URB red recon web --wordlist "$HOME/lista.txt" --threads 4 --dry-run)"
    assert_contains "$out" "gobuster dir -u http://127.0.0.1:${WEB_PORT}/ -w $HOME/lista.txt -t 4"
    assert_fail test -e "$HOME/gb/calls"
    mkdir -p "$HOME/.config/urb-tools"
    printf 'WEB_WORDLIST="%s"\nWEB_THREADS="3"\n' "$HOME/lista.txt" >>"$HOME/.config/urb-tools/urb.conf"
    out="$(_URB red recon web --rate 20)"
    # Enseña la orden exacta, con la lista y la velocidad de la configuración
    assert_contains "$out" "\$ gobuster dir -u http://127.0.0.1:${WEB_PORT}/ -w $HOME/lista.txt -t 3 -q --no-progress"
    assert_contains "$out" '301  /secreto  → /secreto/'
    assert_not_contains "$out" '.htaccess'
    out="$(_ari --texto)"
    assert_contains "$out" '/privado  pide permiso (403)'; assert_contains "$out" '/login  formulario'; assert_contains "$out" '/oculta'
    # Lo que parece cerrar la sesión no se vuelve a abrir
    assert_not_contains "$(cat "$HOME/hits")" 'logout'
    # Solo enlaces, si se pide
    : >"$HOME/gb/calls"; _URB red recon web --links --rate 20 >/dev/null; assert_eq "$(cat "$HOME/gb/calls")" ''
    assert_status 2 _URB red recon web --links --threads 3
    assert_status 1 _URB red recon web --wordlist /no/existe
    # Una web que contesta 200 a todo: se repite sin esas respuestas
    touch "$HOME/gb/comodin"; out="$(_URB red recon web --rate 20 2>&1)"
    assert_contains "$out" '--exclude-length 12'; assert_contains "$out" '/oculta'
    # Fuera del alcance no se lanza
    : >"$HOME/gb/calls"; _ari alcance --permitir 10.0.0.0/8 >/dev/null
    assert_status 1 _URB red recon web; assert_eq "$(cat "$HOME/gb/calls")" ''
    _web_stop
}

test_recon_web_says_when_little_was_found() {
    _newlab; _no_gobuster; _web 'nada que ver'
    _scan 0 "127.0.0.1|tcp|${WEB_PORT}|open|http|Server|"
    local out; out="$(_URB red recon web)"; _web_stop
    assert_contains "$out" 'W-001  1 página, 0 formularios, completo'
    assert_contains "$out" 'Ha salido poco'
    assert_contains "$out" 'sudo apt install gobuster'
}
