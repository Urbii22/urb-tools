#!/usr/bin/env bash

test_palette_search_is_literal_and_read_only() {
    local urb="$URB_HOME/bin/urb" out
    out=$("$urb" palette CPU)
    assert_contains "$out" "urb monitor --once"
    assert_not_contains "$out" "urb doctor"
    assert_contains "$("$urb" palette rutas)" "urb network routes"
    assert_eq "$("$urb" palette '*')" ""
    assert_fail test -e "$XDG_DATA_HOME/urb-tools/palette"
}

test_palette_order_limit_and_untrusted_state() {
    source "$URB_HOME/modules/palette.sh"
    local dir="$XDG_DATA_HOME/urb-tools/palette" id out
    for id in monitor logs doctor routes keys errors doctor; do
        assert_ok _palette_save "$dir/recent" "$id" 5
    done
    assert_eq "$(cat "$dir/recent")" $'doctor\nerrors\nkeys\nroutes\nlogs'
    assert_ok _palette_save "$dir/favorites" keys 15
    # shellcheck disable=SC2016
    printf '%s\n' '$(touch injected)' 'bogus' >> "$dir/favorites"
    out=$("$URB_HOME/bin/urb" palette)
    assert_eq "$(head -n 2 <<< "$out")" $'* Shortcuts  urb manual atajos\n+ Diagnostics  urb doctor'
    assert_eq "$(grep -c 'urb manual atajos' <<< "$out")" 1
    assert_not_contains "$out" 'bogus'
    assert_fail test -e injected
    assert_ok _palette_save "$dir/favorites" keys 15 remove
    assert_contains "$("$URB_HOME/bin/urb" palette atajos)" '+ Shortcuts'
}

_palette_keys() {
    sleep 1; printf p
    sleep 1; printf 1
    sleep 0.4; printf 'comandos\n'
    sleep 0.5; printf 2
    sleep 0.4; printf 2
    sleep 0.5; printf 2
    sleep 0.4; printf 1
    sleep 1; printf ' '
    sleep 0.5; printf q
    sleep 0.5; printf q
    sleep 1; printf q
}

test_palette_dashboard_roundtrip() {
    source "$URB_HOME/tests/test_dashboard.sh"
    _dhave_script || return 0
    local dir="$XDG_DATA_HOME/urb-tools/palette" capture="$HOME/pty"
    _dpty "$capture" dashboard _palette_keys
    assert_eq "$(_drc "$capture")" 0
    assert_eq "$(cat "$dir/favorites")" help
    assert_eq "$(cat "$dir/recent")" help
    assert_ok grep -aq USAGE "$capture"
    _dstty_same
    _dscreen_restored "$capture"
}

_palette_live_keys() {
    sleep .8; printf 'inexistent'
    sleep .4; printf '\025cpuX\177'
    sleep .4; printf '\n'
    sleep .4; printf 2
    sleep .5; printf q
    sleep .4; printf q
}

test_palette_live_search_and_backspace_never_auto_runs() {
    source "$URB_HOME/tests/test_dashboard.sh"
    _dhave_script || return 0
    local dir="$XDG_DATA_HOME/urb-tools/palette"
    _dpty "$HOME/live" palette _palette_live_keys 24 80
    assert_eq "$(_drc "$HOME/live")" 0
    assert_ok grep -aq 'No matches' "$HOME/live"
    assert_eq "$(cat "$dir/favorites")" monitor
    assert_fail test -e "$dir/recent"
    _dstty_same
    _dscreen_restored "$HOME/live"
}
