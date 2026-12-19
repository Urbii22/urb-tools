#!/usr/bin/env bash

_ws_cli() { "$URB_HOME/bin/urb" --no-color ws "$@"; }

test_ws_crud_favorites_palette_and_isolation() {
    local dir="$XDG_DATA_HOME/urb-tools/workspaces" out
    assert_ok _ws_cli new Alpha general
    assert_ok _ws_cli new Dev-2 development
    assert_fail _ws_cli new Dev-2 soc
    assert_ok _ws_cli favorite Dev-2
    assert_ok _ws_cli duplicate Dev-2 Copy
    assert_fail _ws_cli duplicate Dev-2 Alpha
    assert_contains "$(_ws_cli show Copy)" '3 panes, favorite=0'
    assert_contains "$(_ws_cli show Copy)" 'monitor'
    out=$("$URB_HOME/bin/urb" workspace list)
    assert_contains "${out%%$'\n'*}" '* Dev-2'
    assert_contains "$("$URB_HOME/bin/urb" palette dev-2)" '* Dev-2  urb ws open Dev-2'
    assert_eq "$(stat -c %a "$dir/Dev-2.ws")" 600
    mkdir -p "$dir/notes"
    printf 'keep me\n' > "$dir/notes/Dev-2.md"
    assert_ok "$URB_HOME/bin/urb" --yes ws delete Dev-2
    assert_file "$dir/notes/Dev-2.md"
    assert_file "$dir/Copy.ws"
    assert_not_contains "$("$URB_HOME/bin/urb" palette)" 'ws open Dev-2'
    assert_fail test -e "$XDG_CONFIG_HOME/urb-tools/layout.conf"
    assert_fail test -e "$HOME/urb-blue"
}

test_ws_validates_before_open_and_never_runs_saved_text() {
    source "$URB_HOME/tests/test_layout.sh"
    _fake_busctl
    local dir="$XDG_DATA_HOME/urb-tools/workspaces" bad
    export PATH="$HOME/fakebin:$PATH"
    # shellcheck disable=SC2016
    for bad in '../outside' '-bad' 'a b' 'foo;id' '$(touch injected)' ''; do
        assert_status 2 _ws_cli new "$bad" general
    done
    assert_status 2 _ws_cli new Nine 10
    assert_fail _ws_cli new Missing general "$HOME/no-folder"
    mkdir "$HOME/gone"
    assert_ok _ws_cli new Test 2 "$HOME/gone"
    rmdir "$HOME/gone"
    assert_fail _ws_cli open Test
    printf '0\nshell /\nrun touch injected\n' > "$dir/Test.ws"
    assert_fail _ws_cli open Test
    printf '0\nshell /\nmonitor /tmp\\ninvalid\n' > "$dir/Test.ws"
    assert_fail _ws_cli open Test
    printf '0\nshell /\n' > "$HOME/outside"
    ln -s "$HOME/outside" "$dir/Link.ws"
    assert_fail _ws_cli open Link
    assert_fail _ws_cli new Link 1
    assert_fail test -e "$HOME/injected"
    assert_fail test -e "$HOME/bus.log"
}

test_ws_every_template_and_size_in_qterminal() {
    source "$URB_HOME/tests/test_layout.sh"
    _fake_busctl
    local spec template n log folder="$HOME/work dir; test"
    mkdir "$folder"
    export PATH="$HOME/fakebin:$PATH"
    ln -s /bin/true "$HOME/fakebin/nano"
    for spec in general:2 development:3 laboratory:4 soc:4 system:3 {1..9}; do
        template="${spec%:*}"; n="${spec##*:}"
        : > "$HOME/bus.log"
        assert_ok _ws_cli new "W$template" "$template" "$folder"
        assert_ok _ws_cli open "W$template"
        log="$(cat "$HOME/bus.log")"
        assert_eq "$(grep -c '|newTab|' <<< "$log")" 1
        assert_eq "$(grep -c '|sendText|' <<< "$log")" "$n"
        assert_eq "$(grep -c '|split' <<< "$log")" "$((n-1))"
        assert_contains "$log" 'work\ dir\;\ test'
        case "$template" in
            laboratory) assert_contains "$log" '/bin/urb red'; assert_contains "$log" 'notes/Wlaboratory.md' ;;
            soc) assert_contains "$log" '/bin/urb blue'; assert_contains "$log" '/bin/urb logs summary' ;;
            development) assert_contains "$log" '/bin/urb god'; assert_contains "$log" '/bin/urb monitor' ;;
        esac
    done
    assert_fail env PATH="$PATH" LAYOUT_TEST_FAIL_SPLIT='/terminals/a:splitHorizontal' "$URB_HOME/bin/urb" ws open W3
}

test_ws_stale_edits_do_not_overwrite_changes() {
    load_urb
    source "$URB_HOME/modules/workspace.sh"
    assert_ok _ws_cli new Demo general
    assert_ok _ws_load Demo
    assert_ok _ws_cli favorite Demo
    assert_fail _ws_write Demo edit
    assert_fail _ws_write Demo delete
    assert_contains "$(_ws_cli show Demo)" 'favorite=1'
}

_ws_keys() {
    sleep 1.5; printf w
    sleep 0.8; printf n
    sleep 0.4; printf 'Studio\n'
    sleep 0.4; printf 6
    sleep 0.4; printf '1\n'
    sleep 0.4; printf '\n'
    sleep 0.4; printf 2
    sleep 0.6; printf f
    sleep 0.5; printf e
    sleep 0.4; printf 3
    sleep 0.4; printf 3
    sleep 0.4; printf 'my project\n'
    sleep 0.4; printf 2
    sleep 0.5; printf '\n'
    sleep 1; printf q
    sleep 1; printf q
}

test_ws_dashboard_wizard_edit_favorite_open_and_return() {
    source "$URB_HOME/tests/test_dashboard.sh"
    source "$URB_HOME/tests/test_layout.sh"
    _dhave_script || return 0
    _fake_busctl
    export PATH="$HOME/fakebin:$PATH"
    mkdir 'my project'
    _dpty "$HOME/ws.pty" dashboard _ws_keys
    assert_eq "$(_drc "$HOME/ws.pty")" 0
    assert_contains "$(_ws_cli show Studio)" '1 pane, favorite=1'
    assert_contains "$(_ws_cli show Studio)" "$HOME/my project"
    assert_contains "$(cat "$HOME/bus.log")" 'my\ project && '
    assert_contains "$(cat "$HOME/bus.log")" '/bin/urb god'
    _dstty_same
    _dscreen_restored "$HOME/ws.pty"
}

_ws_palette_keys() {
    sleep 1; printf 2
    sleep 0.4; printf 2
    sleep 0.6; printf 2
    sleep 0.4; printf 3
    sleep 0.6; printf q
    sleep 0.6; printf 2
    sleep 0.4; printf 1
    sleep 1; printf ' '
    sleep 0.5; printf q
    sleep 0.5; printf q
}

test_ws_palette_favorite_cancel_edit_and_open() {
    source "$URB_HOME/tests/test_dashboard.sh"
    source "$URB_HOME/tests/test_layout.sh"
    _dhave_script || return 0
    _fake_busctl
    export PATH="$HOME/fakebin:$PATH"
    assert_ok _ws_cli new MyProject 1
    _dpty "$HOME/p.pty" 'palette myproject' _ws_palette_keys
    assert_eq "$(_drc "$HOME/p.pty")" 0
    assert_contains "$(_ws_cli list)" '* MyProject'
    assert_eq "$(grep -c '|newTab|' "$HOME/bus.log")" 1
    assert_eq "$(cat "$XDG_DATA_HOME/urb-tools/palette/recent")" ws-MyProject
    _dstty_same
    _dscreen_restored "$HOME/p.pty"
}
