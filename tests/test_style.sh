#!/usr/bin/env bash
# shellcheck shell=bash
# Estilo mítico o sobrio: preferencia, adornos, escenas, portada y herramientas.

_world() { URB_PROFILE="$1" urb_appearance; REPLY="$URB_STYLE|$URB_ORNAMENT|$URB_BORDER|$URB_SIGIL"; }

test_style_is_mythic_until_you_choose() {
    load_urb
    local urb="$URB_HOME/bin/urb"
    _world red;  assert_eq "$REPLY" 'mitico|greek|greek|Ω'
    _world blue; assert_eq "$REPLY" 'mitico|roman|roman|⌂'
    _world god;  assert_eq "$REPLY" 'mitico|norse|norse|╳'
    _world '';   assert_eq "$REPLY" 'mitico|none||◆'
    assert_ok "$urb" theme style sobrio
    for e in red blue god; do _world $e; assert_eq "$REPLY$URB_MARKER" 'sobrio|none||◆▶'; done
    # Uno distinto para un entorno, y volver al común
    assert_ok "$urb" theme style mítico --en red
    assert_eq "$("$urb" theme style)" $'RED   mitico\nBLUE  sobrio\nGOD   sobrio'
    assert_ok "$urb" theme style comun --en red
    assert_contains "$("$urb" theme style)" 'RED   sobrio'
    assert_status 2 "$urb" theme style otro
    assert_status 2 "$urb" theme style comun
    assert_status 2 "$urb" theme style sobrio --en otro
    # Un fichero estropeado no rompe nada: el de serie
    printf '$(touch /tmp/x)\n' >"$XDG_CONFIG_HOME/urb-tools/style"
    _world red; assert_eq "$URB_STYLE" mitico
}

test_style_and_theme_together() {
    load_urb
    mkdir -p "$XDG_CONFIG_HOME/urb-tools/themes"
    printf 'border=thin\nmarker=●\nornament=norse\n' >"$XDG_CONFIG_HOME/urb-tools/themes/mio.theme"
    printf 'mio\n' >"$XDG_CONFIG_HOME/urb-tools/theme"
    _world red; assert_eq "$REPLY$URB_MARKER" 'mitico|norse|thin|╳●'
    # Sobrio quita el adorno aunque el tema lo pida, y respeta lo demás
    printf 'sobrio\n' >"$XDG_CONFIG_HOME/urb-tools/style"
    _world red; assert_eq "$REPLY$URB_MARKER" 'sobrio|none|thin|◆●'
}

test_style_emblems_fit_and_only_use_allowed_runes() {
    load_urb
    local e line n
    for e in greek roman norse; do
        n=0
        while IFS= read -r line; do n=$((n+1)); (( ${#line} <= 27 )) || _fail "$e: línea de ${#line}"; done < <(urb_emblem $e)
        (( n >= 7 && n <= 9 )) || _fail "$e: $n líneas"
    done
    # Hay runas que usan grupos extremistas: solo ᚢ, ᚱ y ᛒ
    assert_eq "$(python3 - "$URB_HOME" <<'P'
import pathlib, sys
found = set()
for folder in ("bin", "lib", "modules", "godmode", "commands"):
    for path in pathlib.Path(sys.argv[1], folder).rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts:
            found |= {c for c in path.read_text(encoding="utf-8", errors="ignore") if 0x16A0 <= ord(c) <= 0x16FF}
print("".join(sorted(found - set("ᚢᚱᛒ"))))
P
)" ''
}

test_style_scenes_fit_and_fall_back() {
    load_urb
    source "$URB_HOME/godmode/animations/fx.sh"
    local e line row
    ui_init_theme; ui_load_logo
    for e in greek roman norse; do
        URB_ORNAMENT=$e UI_COLS=80 UI_ROWS=24; _fx_name
        _fx_scene 8 || _fail "$e no cabe en 80x24"
        for line in "${FX_SC[@]}"; do assert_eq "${#line}" "$FX_W"; done
        while read -r row; do (( row >= 1 && row <= 24 )) || _fail "$e: fila $row"; done < <(for s in 1 4 8; do _fx_frame $s 8; done | grep -oP '\e\[\K[0-9]+(?=;[0-9]+H)')
        # En una ventana pequeña no se usa la escena
        UI_COLS=40 UI_ROWS=10; if _fx_scene 8; then _fail "$e en 40x10"; fi
    done
    UI_COLS=80 UI_ROWS=24 URB_ORNAMENT=none
    if _fx_scene 8; then _fail "escena con el estilo sobrio"; fi
    # Las runas ocupan lo mismo que el logo al que se transforman
    for line in "${FX_RUNES[@]}"; do assert_eq "${#line}" "${#UI_LOGO[0]}"; done
}

test_style_boxes_keep_their_width() {
    load_urb
    local e w line
    for e in red blue god; do
        URB_PROFILE=$e ui_init_theme
        for w in 20 40 60 78; do
            UI_BUF=""; ui_box 1 1 "$w" 3 "TÍTULO"
            _ui_plain line "$(sed 's/\x1b\[[0-9;]*H/\n/g' <<<"$UI_BUF" | sed -n 2p)"
            assert_eq "${#line}" "$w"
        done
    done
}

_cover() {
    command -v zsh >/dev/null || skip "sin zsh"
    command -v script >/dev/null || skip "sin script"
    touch "$HOME/.zshrc"
    env -u NO_COLOR ZDOTDIR="$URB_HOME/godmode/zsh" URB_USER_ZDOTDIR="$HOME" URB_GOD_DIR="$URB_HOME/godmode" URB_PROFILE="$1" URB_PROFILE_TAG="${1^^}" \
        URB_PROFILE_THEME="$1" TERM=xterm timeout 20 script -qfec "stty rows $2 cols $3; zsh -i -c true" /dev/null </dev/null
}

test_style_cover_shows_the_emblem_when_it_fits() {
    local out line
    out="$(_cover red 24 80)"
    assert_contains "$out" 'ΑΧΙΛΛΕΥΣ'; assert_contains "$out" '▟█▛▗▟██████▙▖▜█▙'
    while IFS= read -r line; do
        line="$(sed 's/\x1b\[[0-9;]*m//g; s/\r//g' <<<"$line")"
        (( ${#line} <= 80 )) || _fail "línea de ${#line} columnas: $line"
    done <<<"$out"
    assert_contains "$(_cover blue 24 80)" 'IANVS'
    # Los siete renglones de los cuervos no se comen la última orden
    assert_contains "$(_cover god 24 80)" 'Cerrar'
    # Un panel pequeño se queda con la línea de adorno
    out="$(_cover red 12 60)"
    assert_not_contains "$out" 'ΑΧΙΛΛΕΥΣ'; assert_contains "$out" 'URB RED'
}

test_style_sober_cover_has_no_trace_of_myth() {
    mkdir -p "$XDG_CONFIG_HOME/urb-tools"; printf 'sobrio\n' >"$XDG_CONFIG_HOME/urb-tools/style"
    local out w
    out="$(_cover red 24 80)"
    assert_contains "$out" '◆ URB RED'
    for w in ΑΧΙΛΛΕΥΣ '╔╗╚╝' 'Ω' '▟██'; do assert_not_contains "$out" "$w"; done
}

test_style_each_tool_keeps_its_world() {
    load_urb
    ui_init_theme
    # ODÍN es nórdico también si lo abres desde RED
    URB_PROFILE=red ui_tool god '◉'
    assert_eq "$URB_ORNAMENT|$G_DIAM" 'norse|◉'
    printf 'sobrio\n' >"$XDG_CONFIG_HOME/urb-tools/style" 2>/dev/null || { mkdir -p "$XDG_CONFIG_HOME/urb-tools"; printf 'sobrio\n' >"$XDG_CONFIG_HOME/urb-tools/style"; }
    ui_init_theme; ui_tool god '◉'
    assert_eq "$URB_ORNAMENT|$G_DIAM" 'none|◆'
    # JANO y VULCANO no comparten nombre antiguo
    assert_eq "$(LANG=C.UTF-8 URB_ORNAMENT=roman python3 - "$URB_HOME" <<'P'
import sys; sys.path.insert(0, sys.argv[1] + "/lib")
import tui
class Fake(tui.Canvas):
    def paint(self): pass
for name in ("JANO", "VULCANO"):
    Fake.NAME = name; c = Fake(None); print(c.label, c.ancient)
P
)" $'◐◑ JANO IANVS\n▟▙ VULCANO VVLCANVS'
}

test_style_travels_in_the_personal_backup() {
    mkdir -p "$XDG_CONFIG_HOME/urb-tools"; printf 'sobrio\n' | tee "$XDG_CONFIG_HOME/urb-tools/style" >"$XDG_CONFIG_HOME/urb-tools/style-red"
    assert_contains "$(python3 - "$URB_HOME" "$XDG_CONFIG_HOME/urb-tools" "$HOME" <<'P'
import sys, pathlib
sys.path.insert(0, sys.argv[1] + "/lib")
import personal_backup as b
print([k for k, _ in b.files({"config": pathlib.Path(sys.argv[2]), "data": pathlib.Path(sys.argv[3])})])
P
)" "'config/style', 'config/style-red'"
}
