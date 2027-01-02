#!/usr/bin/env bash

test_guide_destinations_and_noninteractive_reference() {
    load_urb
    source "$URB_HOME/lib/dashboard.sh"
    _dash_parse
    local entry key title detail hint example reference
    reference=$("$URB_HOME/bin/urb" guide </dev/null)
    assert_eq "$reference" "$("$URB_HOME/bin/urb" help guide)"
    assert_status 2 "$URB_HOME/bin/urb" guide missing
    for entry in "${_GUIDE_TOPICS[@]}"; do
        IFS='|' read -r key title detail hint example <<< "$entry"
        dash_key_index "$key" && dash_selectable "$DASH_KIDX" || _fail "$key is not available"
        assert_contains "$reference" "[$key] $title"
        assert_contains "$reference" "$example"
        assert_contains "$reference" "$hint"
    done
    assert_not_contains "$reference" $'\e[?1049'
}

_guide_keys() {
    sleep 1.4; printf '?'
    sleep .5; printf '\033[F'
    sleep .3; printf '\r'
    sleep .4; printf '2'
    sleep .4; printf '9'
    sleep .4; printf '1'
    sleep .7; printf q
    sleep .6; printf q
}

test_guide_preview_back_and_open_settings_in_small_terminal() {
    source "$URB_HOME/tests/test_dashboard.sh"
    _dhave_script || return 0
    _dpty "$HOME/guide.log" '--no-anim dashboard' _guide_keys 14 64
    local cap
    cap=$(cat "$HOME/guide.log")
    assert_eq "$(_drc "$HOME/guide.log")" 0
    assert_contains "$cap" 'GUÍA RÁPIDA'
    assert_contains "$cap" '2-9/9'
    assert_contains "$cap" 'Abrir [6]'
    assert_contains "$cap" 'Configuration'
    _dstty_same
    _dscreen_restored "$HOME/guide.log"
}

test_menu_page_navigation_clamps_to_entries() {
    load_urb
    local UI_ROWS=12 pos=1
    UI_KEY=PAGE_DOWN; ui_page pos 9; assert_eq "$pos" 7
    UI_KEY=PAGE_DOWN; ui_page pos 9; assert_eq "$pos" 8
    UI_KEY=PAGE_UP; ui_page pos 9; assert_eq "$pos" 2
    UI_KEY=PAGE_UP; ui_page pos 9; assert_eq "$pos" 0
    UI_KEY=END; ui_page pos 9; assert_eq "$pos" 8
    UI_KEY=HOME; ui_page pos 9; assert_eq "$pos" 0
}

# «urb guide» abierta suelta: q sale del todo, sin dejarte en el panel
_guide_quit() { sleep 1.4; printf q; sleep 1; }
test_guide_q_leaves_when_opened_alone() {
    source "$URB_HOME/tests/test_dashboard.sh"
    _dhave_script || return 0
    _dpty "$HOME/solo.log" '--no-anim guide' _guide_quit 24 80
    assert_eq "$(_drc "$HOME/solo.log")" 0
    assert_contains "$(cat "$HOME/solo.log")" 'GUÍA RÁPIDA'
    assert_not_contains "$(cat "$HOME/solo.log")" 'Stay ethical'
    _dscreen_restored "$HOME/solo.log"
}
