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

# --- Apunte -------------------------------------------------------------------------

# --- Búsqueda ------------------------------------------------------------------------

# --- Borrar y conservar -----------------------------------------------------------------

# --- Pantalla -----------------------------------------------------------------------------
