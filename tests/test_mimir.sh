#!/usr/bin/env bash
# MÍMIR y los nombres de herramienta. Las pruebas de pantalla usan un tmux real
# con un socket propio (urbtest-*): nunca tocan sesiones del usuario.

_mhave() { command -v zsh >/dev/null && command -v tmux >/dev/null; }
_mdir() { printf '%s/urb-tools/mimir' "$XDG_DATA_HOME"; }
_murb() { "$URB_HOME/bin/urb" --no-color "$@"; }

# _mlog MINUTOS_ATRÁS CÓDIGO CARPETA COMANDO → como lo escribe la Zsh de URB
_mlog() {
    mkdir -p "$(_mdir)"
    printf 'M1\0%s\0%s\0%s\0%s\0%s\0\n' "$(( ($(date +%s) - $1 * 60) * 1000 ))" 1500 "$2" "$3" "$4" >>"$(_mdir)/pendiente"
}

# _mzsh "líneas" → Zsh de GOD en una pseudo-terminal; se teclean y termina
_mzsh() {
    [[ -e "$HOME/.zshrc" ]] || : >"$HOME/.zshrc"
    printf '%s\nexit\n' "$1" | ( cd "$HOME" && ZDOTDIR="$URB_HOME/godmode/zsh" URB_GOD_DIR="$URB_HOME/godmode" \
        URB_PROFILE="${2:-god}" URB_PROFILE_TAG="${3:-GOD}" URB_GOD_GREETED=1 TERM=xterm \
        timeout 60 script -qfec "zsh -i" /dev/null )
}

_mtmux() { tmux -L "$MSOCK" "$@"; }
_mstart() {
    MSOCK="urbtest-mim-$$-$RANDOM"
    [[ -e "$HOME/.zshrc" ]] || : >"$HOME/.zshrc"
    _mtmux -f /dev/null new-session -d -x "${1:-80}" -y "${2:-24}" -c "$HOME" \
        env ZDOTDIR="$URB_HOME/godmode/zsh" URB_GOD_DIR="$URB_HOME/godmode" URB_HOME="$URB_HOME" \
        URB_PROFILE=god URB_PROFILE_TAG=GOD URB_GOD_GREETED=1 HOME="$HOME" XDG_DATA_HOME="$XDG_DATA_HOME" \
        XDG_CONFIG_HOME="$XDG_CONFIG_HOME" DISPLAY= WAYLAND_DISPLAY= LANG=C.UTF-8 LC_ALL=C.UTF-8 zsh -i
    _mwait '❯'
}
_mstop() { _mtmux kill-server 2>/dev/null; rm -f -- "${TMUX_TMPDIR:-/tmp}/tmux-$(id -u)/$MSOCK"; }
_mscreen() { _mtmux capture-pane -p; }
_mwait() {
    local i
    for (( i = 0; i < 100; i++ )); do [[ "$(_mscreen)" == *"$1"* ]] && return 0; sleep 0.1; done
    _fail "screen never showed [$1]: $(_mscreen)"
}
_mkeys() { _mtmux send-keys "$@"; }

# --- Nombres ----------------------------------------------------------------------
test_names_three_forms_open_the_same_tool() {
    _mlog 1 0 /tmp 'ffmpeg -i a.mkv'
    local want form; want="$(_murb mimir ffmpeg)"
    assert_contains "$want" 'ffmpeg -i a.mkv'
    for form in 'MIMIR' 'Mímir' 'MÍMIR' 'mim' 'mimi' 'god mimir' 'god mim' 'god recall'; do
        # shellcheck disable=SC2086  # separa entorno y nombre
        assert_eq "$(_murb $form ffmpeg)" "$want" "$form"
    done
    assert_status 2 _murb mi
    assert_status 2 _murb recall
    assert_contains "$(_murb help mim)" 'mimir pausa'
}

test_names_ambiguity_and_existing_commands_win() {
    load_urb
    source "$URB_HOME/lib/names.sh"
    printf '%s\n' '# x' 'odin|god|ask|ODÍN|a|b' 'odiseo|red|local|ODISEO|a|b' 'monitor|god|watch|M|a|b' \
        '$(touch pwned)|god|x|x|x|x' 'bad|other|role|x|x|x' >"$HOME/names"
    assert_ok names_load "$HOME/names"
    assert_eq "${NAME_IDS[*]}" 'odin odiseo monitor'
    names_resolve odi; assert_eq "$?:${NAME_HITS[*]}" '2:odin odiseo'
    assert_ok names_resolve ODÍ god; assert_eq "$NAME_ID" odin
    assert_ok names_resolve odis; assert_eq "$NAME_ID" odiseo
    assert_fail names_resolve ask
    assert_ok names_resolve ask god
    assert_fail names_resolve local god
    # Un nombre registrado nunca tapa un comando actual
    assert_contains "$(_murb mon --help)" 'monitor'
}

test_names_are_documented_and_complete() {
    source "$URB_HOME/lib/names.sh"
    names_load
    local i help pal; help="$(_murb help)"; pal="$(_murb palette)"
    for i in "${!NAME_IDS[@]}"; do
        assert_contains "$help" "${NAME_LABELS[i]}"
        assert_contains "$pal" "urb ${NAME_IDS[i]}"
        assert_ok grep -q "urb ${NAME_IDS[i]}" "$URB_HOME/docs/COMMANDS.md"
        assert_ok grep -q "urb ${NAME_ENVS[i]} ${NAME_ROLES[i]}" "$URB_HOME/docs/COMMANDS.md"
    done
}

# --- Apunte -------------------------------------------------------------------------

# --- Búsqueda ------------------------------------------------------------------------
test_mimir_order_repeats_and_words() {
    local out id
    _mlog 90 0 "$HOME/master" 'ffmpeg -i clase.mkv -vn audio.mp3'
    _mlog 80 1 "$HOME/otra" 'ffmpeg -i clase.mkv -vn audio.mp3'
    _mlog 5 1 "$HOME/master" 'ffmpeg -i clase.mkv audio.mp3'
    _mlog 3 130 "$HOME" 'ffmpeg -re canción.mp3'
    _mlog 60 0 "$HOME" 'ffmpeg -version'
    out="$(_murb mimir ffmpeg)"
    # Lo que funcionó va antes, con la carpeta donde funcionó
    assert_contains "$(sed -n 1p <<<"$out")" 'ffmpeg -version'
    assert_contains "$(sed -n 2p <<<"$out")" 'hace 1 h        ~/master  ffmpeg -i clase.mkv -vn'
    assert_contains "$(sed -n 3p <<<"$out")" ' int '
    assert_contains "$(sed -n 4p <<<"$out")" ' mal '
    assert_eq "$(wc -l <<<"$out")" 4
    assert_eq "$(_murb mimir CANCION FFmpeg | wc -l)" 1
    assert_eq "$(_murb mimir master vn | wc -l)" 1
    assert_eq "$(_murb mimir -n 1 ffmpeg 2>/dev/null | wc -l)" 1
    assert_status 1 _murb mimir ffmpeg inexistente
    # Los favoritos, primero
    id="$(_murb mimir 're canción' | awk '{print $1}')"
    assert_ok _murb mimir favorito "$id"
    assert_contains "$(_murb mimir ffmpeg | head -n 1)" 'canción'
    # Los comodines y las comillas son texto
    assert_status 1 _murb mimir "%' OR 1=1 --"
}

test_mimir_notes_and_tasks_are_read_live() {
    local root="$XDG_DATA_HOME/urb-tools" out id
    mkdir -p "$root/productivity/_general/Notes" "$root/workspaces/notes"
    printf '# Audio\ncon -vn quita el vídeo\n' >"$root/productivity/_general/Notes/audio.md"
    printf 'apunte del cuaderno\n' >"$root/workspaces/notes/Dev.md"
    ln -s /etc/passwd "$root/productivity/_general/Notes/enlace.md"
    assert_ok _murb tasks add 'convertir las sesiones a audio'
    out="$(_murb mimir audio)"
    assert_contains "$out" 'General/audio  # Audio'
    assert_contains "$out" 'convertir las sesiones a audio'
    assert_contains "$(_murb mimir video)" 'con -vn quita el vídeo'
    assert_contains "$(_murb mimir cuaderno)" 'Dev/notebook'
    assert_not_contains "$(_murb mimir 2>&1)" 'root:'
    id="$(_murb tasks list | awk '{print $3}')"
    _murb tasks 'done' "$id" >/dev/null
    assert_contains "$(_murb mimir sesiones)" 'hecha'
    assert_status 1 _murb mimir -- -vnx
}

test_mimir_terminal_controls_are_neutralised() {
    _mlog 1 0 "$HOME/"$'mal\e]0;x\a' $'printf \e[31mrojo\u202e'
    local out; out="$(_murb mimir rojo)"
    assert_contains "$out" 'printf ?[31mrojo?'
    assert_not_contains "$out" $'\e'
}

# --- Borrar y conservar -----------------------------------------------------------------
test_mimir_delete_and_wipe_leave_no_trace() {
    local id
    _mlog 2 0 /tmp 'echo zanahoria-privada'
    _mlog 1 0 /tmp 'echo otra'
    id="$(_murb mimir zanahoria | awk '{print $1}')"
    assert_ok _murb mimir borra "$id"
    assert_status 1 _murb mimir zanahoria
    assert_fail grep -rqa zanahoria "$(_mdir)"
    assert_status 1 _murb mimir borra "$id"
    assert_status 1 _murb mimir borra '1 OR 1=1'
    assert_contains "$(_murb mimir otra)" 'echo otra'
    assert_ok _murb -y mimir borra --todo
    assert_status 1 _murb mimir otra
    assert_fail grep -rqa 'echo otra' "$(_mdir)"
}

test_mimir_parallel_readers_lose_nothing() {
    local i
    for i in {1..40}; do _mlog 1 0 /tmp "echo n$i"; done
    for i in {1..6}; do _murb mimir >/dev/null 2>&1 & done
    for i in {41..80}; do _mlog 1 0 /tmp "echo n$i"; done
    wait
    assert_eq "$(_murb mimir -n 500 'echo n' | wc -l)" 80
    assert_eq "$(_murb mimir -n 500 'echo n' | sort -u | wc -l)" 80
}

test_mimir_broken_or_newer_store_keeps_notes() {
    local out
    assert_ok _murb tasks add 'tarea a salvo'
    mkdir -p "$(_mdir)"; printf 'esto no es sqlite, es texto largo de relleno\n' >"$(_mdir)/mimir.db"
    out="$(_murb mimir salvo 2>&1)"
    assert_contains "$out" 'No se pueden leer los comandos guardados'
    assert_contains "$out" 'tarea a salvo'
    assert_contains "$(cat "$(_mdir)/mimir.db")" 'esto no es sqlite'
    rm "$(_mdir)/mimir.db"
    python3 -c 'import sqlite3,sys; d=sqlite3.connect(sys.argv[1]); d.execute("PRAGMA user_version=99"); d.commit()' "$(_mdir)/mimir.db"
    assert_contains "$(_murb mimir salvo 2>&1)" 'versión más nueva'
    out="$(URB_PYTHON=/nonexistent _murb mimir salvo 2>&1)"
    assert_contains "$out" 'necesita python3'
}

# --- Pantalla -----------------------------------------------------------------------------
