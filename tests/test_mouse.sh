#!/usr/bin/env bash

test_mouse_validates_coordinates_drag_and_scroll_offset() {
    load_urb
    _UI_MOUSE=1
    ui_mouse_region 4 3 55 6 9
    _ui_mouse_event '0;8;5M'
    assert_eq "$UI_KEY" OTHER
    _ui_mouse_event '0;8;5m'
    assert_eq "$UI_KEY" CLICK
    assert_eq "$UI_CLICK_INDEX" 10
    _ui_mouse_event '0;8;4M'
    _ui_mouse_event '0;8;6m'
    assert_eq "$UI_KEY" OTHER
    _ui_mouse_event '0;1;4M'
    _ui_mouse_event '0;1;4m'
    assert_eq "$UI_KEY" OTHER
    _ui_mouse_event '64;08;06M'
    assert_eq "$UI_KEY" UP
    _ui_mouse_event '65;08;06M'
    assert_eq "$UI_KEY" DOWN
    _ui_mouse_event '0;bad;5m'
    assert_eq "$UI_KEY" OTHER
    _UI_MOUSE=0
    _ui_mouse_event '64;8;6M'
    assert_eq "$UI_KEY" OTHER
}

_mouse_keys() {
    sleep 1.5; printf m
    sleep .5; printf '\033[<65;10;12M'
    sleep .4; printf '\033[<0;10;15M\033[<0;10;15m'
    sleep .7; printf '\033[<0;12;14M\033[<0;12;14m'
    sleep .7; printf ' '
    sleep .5; printf q
    sleep .5; printf q
}

test_mouse_opt_in_click_settings_and_restore_terminal() {
    source "$URB_HOME/tests/test_dashboard.sh"
    _dhave_script || return 0
    assert_status 2 _URB config set MENU_MOUSE invalid
    _dpty "$HOME/mouse.log" '--no-anim dashboard' _mouse_keys 24 80
    local cap
    cap=$(cat "$HOME/mouse.log")
    assert_eq "$(_drc "$HOME/mouse.log")" 0
    assert_contains "$cap" 'Mouse on.'
    assert_contains "$cap" 'urb red   '
    assert_contains "$cap" 'About URB'
    assert_contains "$cap" 'User data'
    assert_contains "$cap" $'\e[?1006h\e[?1000h'
    assert_contains "${cap##*$'\e[?1000h'}" $'\e[?1000l\e[?1006l'
    _dstty_same
    _dscreen_restored "$HOME/mouse.log"
}
