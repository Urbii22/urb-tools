#!/usr/bin/env bash
# shellcheck shell=bash
# Temas propios: formato, valores no válidos, bordes, editor y adorno por entorno.

_theme_file() { mkdir -p "$XDG_CONFIG_HOME/urb-tools/themes"; printf '%s\n' "$@" >"$XDG_CONFIG_HOME/urb-tools/themes/mio.theme"; }

test_theme_own_file_changes_only_what_it_says() {
    load_urb
    _theme_file 'base=red' 'primary=203   # rojo claro' 'border=double' 'density=compact' 'marker=▸'
    assert_ok "$URB_HOME/bin/urb" theme set mio
    URB_COLOR_ON=1 URB_256=1
    ui_init_theme
    assert_eq "$URB_APPEARANCE|$URB_C_PRIMARY|$URB_C_ELECTRIC|$G_TL$G_H|$G_ARROW|$URB_DENSITY|$URB_APPEARANCE_BAD" 'mio|203|160|╔═|▸|compact|'
    # Los estados no cambian de color ni pierden su símbolo
    assert_eq "$G_OK$G_BAD" '✔✘'
    assert_contains "$T_BAD" '196m'
    if command -v zsh >/dev/null; then
        assert_eq "$(zsh -f -c 'source "$URB_HOME/lib/appearance.sh"; urb_appearance; echo "$URB_C_PRIMARY $URB_BORDER $URB_MARKER"')" '203 double ▸'
    fi
}

test_theme_bad_values_fall_back_and_warn() {
    load_urb
    _theme_file 'base=nada' 'primary=300' 'deep=$(touch /tmp/x)' 'border=redondo' 'marker=🔥' 'cosa=1' 'accent=9'
    "$URB_HOME/bin/urb" theme set mio >/dev/null
    ui_init_theme
    assert_eq "$URB_C_PRIMARY|$URB_C_DEEP|$URB_C_GREEN|$URB_BORDER|$G_ARROW" '51|27|9||▶'
    assert_eq "$URB_APPEARANCE_BAD" ' base primary deep border marker ?'
    assert_contains "$("$URB_HOME/bin/urb" theme list 2>&1)" 'Se usa el de fábrica'
    # Un tema que ya no está no deja a URB sin colores
    rm "$XDG_CONFIG_HOME/urb-tools/themes/mio.theme"
    ui_init_theme
    assert_eq "$URB_APPEARANCE" classic
    assert_ok "$URB_HOME/bin/urb" about
}

test_theme_gradient_is_checked_and_filled() {
    load_urb
    _theme_file 'gradient=196 160'
    urb_appearance mio; assert_eq "$URB_LOGO_GRADIENT" '196 160 160 160 160 160'
    _theme_file 'gradient=1 2 3 4 5 6 7'
    urb_appearance mio; assert_eq "$URB_APPEARANCE_BAD" ' gradient'
    _theme_file 'gradient=1 x'
    urb_appearance mio; assert_eq "$URB_APPEARANCE_BAD" ' gradient'
}

test_theme_one_for_each_environment() {
    load_urb
    local urb="$URB_HOME/bin/urb"
    assert_ok "$urb" theme set matrix
    assert_ok "$urb" theme set arctic --en red
    URB_PROFILE=red urb_appearance;  assert_eq "$URB_APPEARANCE|$URB_ORNAMENT|$URB_MARKER" 'arctic|greek|❯'
    URB_PROFILE=blue urb_appearance; assert_eq "$URB_APPEARANCE|$URB_ORNAMENT" 'matrix|roman'
    URB_PROFILE=god urb_appearance;  assert_eq "$URB_APPEARANCE|$URB_ORNAMENT|$URB_MARKER" 'matrix|norse|➤'
    assert_contains "$("$urb" theme list)" 'Solo en RED: arctic'
    assert_ok "$urb" theme set classic --en red
    URB_PROFILE=red urb_appearance;  assert_eq "$URB_APPEARANCE" matrix
    assert_status 2 "$urb" theme set matrix --en otro
}

test_theme_new_validates_the_name() {
    local urb="$URB_HOME/bin/urb" n
    for n in ../x Mio matrix red 'a b' -x; do assert_status 2 "$urb" theme new "$n" </dev/null; done
    assert_ok "$urb" theme new mio cyberpunk </dev/null
    assert_eq "$(cat "$XDG_CONFIG_HOME/urb-tools/themes/mio.theme")" base=cyberpunk
    assert_status 1 "$urb" theme new mio </dev/null
    assert_status 2 "$urb" theme new otro inventada </dev/null
}

test_theme_every_border_and_density_draws_80x24() {
    load_urb
    local b d row
    UI_COLS=80 UI_ROWS=24
    for b in thin rounded double heavy ascii none; do
        for d in compact normal wide; do
            _theme_file "border=$b" "density=$d"; ui_init_theme mio
            _ui_menu_draw PRUEBA "sub" 1 'uno|a' 'dos|b' 'tres|c' >"$HOME/menu"
            assert_contains "$(cat "$HOME/menu")" 'dos'
            # Ninguna fila se sale de la pantalla
            while read -r row; do (( row <= 24 )) || _fail "fila $row con $b y $d"; done < <(grep -oP '\e\[\K[0-9]+(?=;[0-9]+H)' "$HOME/menu")
        done
    done
    # Con densidad amplia, el ratón sigue acertando en cada opción
    _UI_MOUSE=1; _ui_mouse_event "0;$((_UI_HIT_X+1));$((_UI_HIT_Y+2))M"; _ui_mouse_event "0;$((_UI_HIT_X+1));$((_UI_HIT_Y+2))m"
    assert_eq "$UI_KEY$UI_CLICK_INDEX" CLICK1
}

test_theme_ornament_fits_and_can_be_removed() {
    load_urb
    local e band
    ui_init_theme
    for e in greek roman norse; do URB_ORNAMENT=$e; ui_ornament band 30; assert_eq "${#band}" 28; done
    URB_ORNAMENT=none; ui_ornament band 30; assert_eq "$band" ''
    _theme_file 'ornament=none'
    URB_PROFILE=red urb_appearance mio; assert_eq "$URB_ORNAMENT" none
}

test_theme_own_logo_without_controls() {
    load_urb
    _theme_file 'logo=own'
    printf 'HOLA\e[31m\n%0100d\n' 0 >"$XDG_CONFIG_HOME/urb-tools/themes/mio.logo"
    ui_init_theme mio; ui_load_logo
    assert_eq "${UI_LOGO[0]}|${#UI_LOGO[1]}|${#UI_LOGO[@]}" 'HOLA[31m|60|2'
    # Sin fichero de logo, el de URB
    rm "$XDG_CONFIG_HOME/urb-tools/themes/mio.logo"; ui_load_logo
    assert_eq "${#UI_LOGO[@]}" 6
}

test_theme_editor_previews_saves_and_discards() {
    command -v script >/dev/null || skip "sin script"
    local f="$XDG_CONFIG_HOME/urb-tools/themes/mio.theme" out
    _theme_file 'base=red'
    # Baja a «Borde» (7) y lo cambia dos veces; sale sin guardar
    out="$( (sleep 1; printf 'jjjjjjj'; sleep .5; printf '\e[C'; sleep .4; printf '\e[C'; sleep .4; printf q; sleep .3; printf s; sleep .3) |
        TERM=xterm-256color timeout 20 script -qfec "stty rows 24 cols 80; '$URB_HOME/bin/urb' theme edit mio" /dev/null)"
    assert_contains "$out" 'VISTA PREVIA'; assert_contains "$out" '╔'; assert_contains "$out" $'\e[?1049l'
    assert_eq "$(cat "$f")" base=red
    (sleep 1; printf 'jjjjjjj'; sleep .5; printf '\e[C'; sleep .4; printf g; sleep .4; printf q; sleep .3) |
        TERM=xterm-256color timeout 20 script -qfec "stty rows 24 cols 80; '$URB_HOME/bin/urb' theme edit mio" /dev/null >/dev/null
    assert_eq "$(cat "$f")" $'base=red\nborder=double'
}

test_theme_travels_in_the_personal_backup() {
    command -v python3 >/dev/null || skip "sin python3"
    _theme_file 'base=red'; printf 'mio\n' >"$XDG_CONFIG_HOME/urb-tools/theme-red"
    assert_contains "$(python3 - "$URB_HOME" "$XDG_CONFIG_HOME/urb-tools" "$HOME" <<'P'
import sys, pathlib
sys.path.insert(0, sys.argv[1] + "/lib")
import personal_backup as b
print([k for k, _ in b.files({"config": pathlib.Path(sys.argv[2]), "data": pathlib.Path(sys.argv[3])})])
P
)" "'config/theme-red', 'config/themes/mio.theme'"
}

test_theme_highlight_uses_the_theme_colours() {
    command -v zsh >/dev/null || skip "sin zsh"
    printf 'typeset -gA ZSH_HIGHLIGHT_STYLES; ZSH_HIGHLIGHT_HIGHLIGHTERS=(main)\n' >"$HOME/.zshrc"
    local home="$URB_HOME"
    assert_eq "$(env -u NO_COLOR ZDOTDIR="$home/godmode/zsh" URB_USER_ZDOTDIR="$HOME" URB_GOD_DIR="$home/godmode" URB_PROFILE=red URB_PROFILE_TAG=RED \
        URB_PROFILE_THEME=red URB_GOD_GREETED=1 TERM=xterm zsh -i -c 'print "$ZSH_HIGHLIGHT_STYLES[function] $ZSH_HIGHLIGHT_STYLES[unknown-token] $ZSH_HIGHLIGHT_HIGHLIGHTERS"' 2>/dev/null)" \
        'fg=160 fg=196,bold,underline main regexp'
}

test_theme_highlight_tells_urb_from_a_typo_in_every_environment() {
    command -v zsh >/dev/null || skip "sin zsh"
    printf 'typeset -gA ZSH_HIGHLIGHT_STYLES; ZSH_HIGHLIGHT_HIGHLIGHTERS=(main)\n' >"$HOME/.zshrc"
    local e out
    for e in red blue god; do
        out="$(env -u NO_COLOR ZDOTDIR="$URB_HOME/godmode/zsh" URB_USER_ZDOTDIR="$HOME" URB_GOD_DIR="$URB_HOME/godmode" URB_PROFILE=$e URB_PROFILE_TAG=${e^^} \
            URB_PROFILE_THEME=$e URB_GOD_GREETED=1 TERM=xterm zsh -i -c '
                for w in urb jano ls urbano; do
                    s=normal
                    for k v in "${(@kv)ZSH_HIGHLIGHT_REGEXP}"; do [[ "$w" =~ "$k" ]] && s=$v; done
                    print -r -- "$w=$s"
                done
                print -r -- "typo=$ZSH_HIGHLIGHT_STYLES[unknown-token]"' 2>/dev/null)"
        assert_contains "$out" 'urb=fg='; assert_contains "$out" 'jano=fg='
        assert_contains "$out" 'ls=normal'; assert_contains "$out" 'urbano=normal'
        [[ "$(sed -n 's/^urb=//p' <<<"$out")" != "$(sed -n 's/^typo=//p' <<<"$out")" ]] || _fail "$e: urb y una errata se ven igual"
    done
}

test_theme_broken_warns_when_chosen_and_when_opening() {
    _theme_file 'base=red' 'primary=999'
    local out; out="$("$URB_HOME/bin/urb" theme set mio --en blue 2>&1)"
    assert_contains "$out" 'primary'; assert_contains "$out" 'Se usa el de fábrica'
    # También si se pone solo en otro entorno distinto del actual
    assert_not_contains "$(URB_PROFILE=red "$URB_HOME/bin/urb" theme set matrix --en red 2>&1)" 'no válidos'
    command -v zsh >/dev/null || return 0
    touch "$HOME/.zshrc"
    assert_contains "$(ZDOTDIR="$URB_HOME/godmode/zsh" URB_USER_ZDOTDIR="$HOME" URB_GOD_DIR="$URB_HOME/godmode" URB_PROFILE=blue URB_PROFILE_TAG=BLUE \
        URB_PROFILE_THEME=blue TERM=xterm zsh -i -c true 2>/dev/null)" 'no válidos o que falta: primary'
}
