#!/usr/bin/env bash

test_monitor_visible_window_and_bounded_history() {
    load_urb
    local -a series=()
    local i W=60 x0=1
    for ((i=0;i<120;i++)); do _mon_append series 100; done
    for ((i=0;i<48;i++)); do _mon_append series 25; done
    assert_ok _mon_append series 74
    assert_fail _mon_append series 101
    assert_eq "${#series[@]}" 120
    ui_buf_begin
    _mon_chart series CPU 1 7 ""
    assert_contains "$UI_BUF" "Now 74%    Avg 26%    Peak 74%    49 samples"
    G_FULL='#'
    ui_buf_begin
    _mon_chart series CPU 1 7 ""
    assert_contains "$UI_BUF" '@@@@'
}

_mon_keys() {
    sleep 2.8; printf ' '
    sleep .5; printf h
    sleep .5; printf h
    sleep .5; printf ' '
    sleep 1; printf q
}

test_monitor_pause_switch_view_and_resume() {
    source "$URB_HOME/tests/test_dashboard.sh"
    _dhave_script || return 0
    _dpty "$HOME/monitor.pty" 'monitor --history --interval 1' _mon_keys 24 80
    assert_eq "$(_drc "$HOME/monitor.pty")" 0
    assert_ok grep -aq 'PAUSED' "$HOME/monitor.pty"
    assert_ok grep -aq 'Peak ' "$HOME/monitor.pty"
    assert_ok grep -aq 'PROCESSES' "$HOME/monitor.pty"
    _dstty_same
    _dscreen_restored "$HOME/monitor.pty"
}

# A 80 columnas, la memoria cabe en su recuadro
test_monitor_memory_fits_in_80_columns() {
    command -v zsh >/dev/null && command -v tmux >/dev/null || return 0
    source "$URB_HOME/tests/test_mimir.sh"
    _mstart 80 24; _mkeys 'urb monitor' Enter; _mwait 'MEMORY'; sleep .5
    local out; out="$(_mscreen)"; _mkeys q; _mstop
    assert_ok grep -Eq '^[│┇] RAM .*[0-9.]+[KMG]/[0-9.]+[KMG] +[│┇]$' <<<"$out"
    assert_ok grep -Eq '^[│┇] available' <<<"$out"
    assert_ok grep -Eq ' [0-9]{2}:[0-9]{2}:[0-9]{2}' <<<"$(head -1 <<<"$out")"
}
