#!/usr/bin/env bash
# Textos a 80 columnas: nada partido a mitad de palabra ni avisos sin final.

test_wrap_keeps_words_columns_and_colors() {
    load_urb
    assert_eq "$(ui_wrap 40 <<<'  mimir demo   Comprueba MÍMIR con datos inventados y te deja')" \
        $'  mimir demo   Comprueba MÍMIR con datos\n               inventados y te deja'
    assert_eq "$(ui_wrap 40 <<<'- Check partial, failed or missing XML and verify')" $'- Check partial, failed or missing XML\n  and verify'
    # Un color no ocupa sitio, y lo que ya cabe no cambia
    assert_eq "$(ui_wrap 30 <<<$'\e[31mrojo\e[0m que llega justo al borde')" $'\e[31mrojo\e[0m que llega justo al borde'
    assert_eq "$(printf 'a  b\n\n   \nfin' | ui_wrap 30)" $'a  b\n\n   \nfin'
    # Una ruta larga se parte, pero no se pierde nada
    local path; path="/tmp/$(printf 'carpeta%.0s' {1..20})"
    assert_eq "$(ui_wrap 40 <<<"$path" | tr -d '\n')" "$path"
    assert_eq "$(ui_wrap 40 <<<"$path" | awk 'length($0) > 40')" ''
    # Sin ancho y sin terminal delante no toca nada
    assert_eq "$(ui_wrap <<<"$path")" "$path"
}

test_wrap_notes_use_two_lines() {
    load_urb
    UI_BUF=""; ui_note 23 'Mapa guardado: /home/usuario/urb-labs/demo/reports/ariadna-20261231.md' 60
    local out; out="$(sed $'s/\e\\[[0-9;]*m//g' <<<"$UI_BUF")"
    assert_contains "$out" $'\e[22;2H'; assert_contains "$out" $'\e[23;2H'; assert_contains "$out" '20261231.md'
    UI_BUF=""; ui_note 23 'Guardado' 40
    assert_not_contains "$UI_BUF" $'\e[22;2H'
}

test_wrap_new_tools_fit_in_80_columns() {
    command -v script >/dev/null || return 0
    local tool out
    for tool in mimir odin ariadna jano demo; do
        out="$(script -qec "stty cols 80 rows 24; $URB_HOME/bin/urb --no-color $tool --help" /dev/null </dev/null | tr -d '\r')"
        assert_contains "$out" "urb $tool"
        assert_eq "$(python3 -c 'import sys; print(*[l for l in sys.stdin.read().splitlines() if len(l) > 80], sep="\n")' <<<"$out")" ''
    done
}
