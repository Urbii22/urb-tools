#!/usr/bin/env bash
# urb demo: comprueba las herramientas sin tocar los datos del usuario.
# El tmux de las pruebas usa un socket propio (urbtest-*).
_URB() { "$URB_HOME/bin/urb" --no-color "$@"; }
# Todo lo que hay en el HOME de la prueba, con su contenido
_foto() { find "$HOME" -path "$HOME/tmp" -prune -o -type f -exec sha256sum {} + | sort; }
_limpio() { assert_eq "$(find "$TMPDIR" -mindepth 1 | head -3)" '' "restos de la demo"; }

# Con datos propios y carpetas cambiadas en la configuración: no se tocan
_demo_mine() {
    export TMPDIR="$HOME/tmp"; mkdir -p "$TMPDIR" "$XDG_CONFIG_HOME/urb-tools" "$HOME/mis-casos"
    printf 'LABS_DIR="%s"\nBLUE_DIR="%s"\n' "$HOME/mis-labs" "$HOME/mis-casos" >"$XDG_CONFIG_HOME/urb-tools/config.conf"
    _URB tasks add 'tarea mía' >/dev/null
    local before out rc; before="$(_foto)"
    out="$(_URB "$@")"; rc=$?
    assert_eq "$rc" 0 "$out"
    assert_contains "$out" '✔'
    assert_not_contains "$out" '✘'
    assert_contains "$out" ' 0 mal '
    assert_eq "$(_foto)" "$before" "la demo ha tocado datos del usuario"
    _limpio
}
test_demo_mimir_passes_and_touches_nothing() { _demo_mine mimir demo; }
test_demo_odin_passes_and_touches_nothing() { _demo_mine god ask demo --comprobar; }
test_demo_ariadna_passes_and_touches_nothing() { _demo_mine demo ariadna; }
test_demo_jano_passes_and_touches_nothing() { _demo_mine blue timeline demo; }

test_demo_reports_a_broken_tool() {
    export TMPDIR="$HOME/tmp"; mkdir "$TMPDIR"
    local copy="$HOME/copia" out rc; mkdir "$copy"
    cp -r "$URB_HOME"/{bin,lib,modules,godmode,commands,config,docs} "$copy/"
    printf 'raise SystemExit("roto a propósito")\n' >"$copy/lib/odin.py"
    out="$("$copy/bin/urb" --no-color demo odin)"; rc=$?
    assert_eq "$rc" 1
    assert_contains "$out" '✘ «comparar dos escaneos»'
    assert_contains "$out" 'roto a propósito'
    assert_contains "$out" 'mal'
    _limpio
}

test_demo_options_and_missing_programs() {
    export TMPDIR="$HOME/tmp"; mkdir "$TMPDIR"
    assert_contains "$(_URB help demo)" 'urb jano demo'
    assert_status 2 _URB demo nada
    assert_status 2 _URB demo --nada
    assert_status 2 env URB_DEMO=1 "$URB_HOME/bin/urb" demo jano
    assert_status 127 env URB_PYTHON=/nonexistent "$URB_HOME/bin/urb" demo jano
    # «demo» dentro de una búsqueda o una pregunta sigue siendo una palabra
    assert_status 1 _URB mimir -- demo
    assert_status 1 _URB mimir demo cualquiera
    assert_not_contains "$(_URB odin demo asdf qwerty 2>&1)" 'carpeta temporal'
    # Lo que falta por instalar se dice y no cuenta como fallo
    local out bin="$HOME/bin" p; mkdir "$bin"
    for p in /usr/bin/* /bin/*; do [[ "${p##*/}" == @(tshark|wireshark) ]] || ln -sf "$p" "$bin/${p##*/}"; done
    out="$(env -u URB_TSHARK PATH="$bin" "$URB_HOME/bin/urb" --no-color demo jano)"; assert_eq "$?" 0
    assert_contains "$out" 'falta tshark: sudo apt install tshark'
    assert_contains "$out" '0 mal'
    _limpio
}

test_demo_opens_a_shell_with_the_first_command_written() {
    command -v zsh >/dev/null && command -v tmux >/dev/null || return 0
    export TMPDIR="$HOME/tmp"; mkdir "$TMPDIR"
    printf 'export SOY_REAL=1\n' >"$HOME/.zshrc"
    local sock="urbtest-demo-$$-$RANDOM" i
    _dw() { for (( i = 0; i < 300; i++ )); do [[ "$(tmux -L "$sock" capture-pane -p)" == *"$1"* ]] && return 0; sleep 0.1; done; _fail "no sale [$1]: $(tmux -L "$sock" capture-pane -p)"; }
    _dk() { tmux -L "$sock" send-keys "$@"; }
    tmux -L "$sock" -f /dev/null new-session -d -x 80 -y 24 -c "$HOME" \
        env HOME="$HOME" XDG_CONFIG_HOME="$XDG_CONFIG_HOME" XDG_DATA_HOME="$XDG_DATA_HOME" TMPDIR="$TMPDIR" LANG=C.UTF-8 LC_ALL=C.UTF-8 \
        bash -c "'$URB_HOME/bin/urb' --no-color demo odin; echo salida=\$?; exec sleep 60"
    # Las teclas pulsadas durante las comprobaciones no cuentan como respuesta
    _dw 'ODÍN'; _dk -l 'zz'; _dk Down Down Enter
    _dw 'probar ODÍN a mano'; assert_not_contains "$(tmux -L "$sock" capture-pane -p)" 'Escribe un número'; _dk Enter
    _dw '➤ odin comparar dos escaneos'; _dk Enter
    _dw 'dejar escrito'; _dk 1
    _dw '➤ urb red scans diff'; _dk C-u; _dk 'echo real=$SOY_REAL casa=$HOME' Enter
    _dw "real= casa=$TMPDIR/urb-demo."
    # No se puede abrir una demo dentro de otra
    _dk 'clear; urb demo jano' Enter; _dw 'Ya estás dentro de una demo'
    _dk 'clear; exit' Enter; _dw 'q: salir'; _dk q Enter; _dw 'salida=0'
    _limpio
    tmux -L "$sock" kill-server 2>/dev/null
}

test_demo_interrupted_leaves_nothing() {
    export TMPDIR="$HOME/tmp"; mkdir "$TMPDIR"
    local pid i
    setsid "$URB_HOME/bin/urb" --no-color demo ariadna >"$HOME/out" 2>&1 </dev/null & pid=$!
    for (( i = 0; i < 100; i++ )); do compgen -G "$TMPDIR/urb-demo.*/puerto" >/dev/null && break; sleep 0.1; done
    compgen -G "$TMPDIR/urb-demo.*/puerto" >/dev/null || _fail "la demo no ha empezado: $(<"$HOME/out")"
    pkill -TERM -s "$(ps -o sid= -p "$pid" | tr -d ' ')"
    wait "$pid"
    for (( i = 0; i < 40; i++ )); do [[ -z "$(ls "$TMPDIR")" ]] && break; sleep 0.1; done
    _limpio
}
