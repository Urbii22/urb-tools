#!/usr/bin/env bash

_prod_keys() {
    sleep 1.5; printf t
    sleep .8; printf 2
    sleep .4; printf 1
    sleep .4; printf 2
    sleep .5; printf q
    sleep .4; printf 2
    sleep .4; printf 1
    sleep .4; printf 'Revisar informe\n'
    sleep .4; printf 2
    sleep .4; printf 1
    sleep .4; printf q
    sleep .4; printf 3
    sleep .4; printf 1
    sleep .4; printf 'Example\n'
    sleep .5; printf 2
    sleep .4; printf 2
    sleep .5; printf ' '
    sleep .4; printf q
    sleep .4; printf q
    sleep .4; printf q
    sleep 1; printf q
}

test_productivity_dashboard_notes_tasks_and_literal_copy() {
    source "$URB_HOME/tests/test_dashboard.sh"
    _dhave_script || return 0
    local data="$XDG_DATA_HOME/urb-tools" dir="$XDG_DATA_HOME/urb-tools/productivity/Demo"
    mkdir -p "$HOME/mock" "$data/workspaces/notes"
    printf 'Original\n' > "$data/workspaces/notes/Demo.md"
    cat > "$HOME/mock/nano" <<'SH'
#!/usr/bin/env bash
printf '%s\n' '$(touch injected)' >> "$2"
SH
    # shellcheck disable=SC2016
    printf '#!/usr/bin/env bash\ncat > "$HOME/clip"\n' > "$HOME/mock/wl-copy"
    chmod +x "$HOME/mock/"*
    export PATH="$HOME/mock:$PATH" WAYLAND_DISPLAY=test
    assert_ok "$URB_HOME/bin/urb" ws new Demo general
    _dpty "$HOME/prod.pty" dashboard _prod_keys
    assert_eq "$(_drc "$HOME/prod.pty")" 0
    assert_ok grep -aq '0 pending · 1 completed' "$HOME/prod.pty"
    assert_contains "$(cat "$data/workspaces/notes/Demo.md")" 'Original'
    assert_eq "$(wc -l < "$data/workspaces/notes/Demo.md")" 2
    assert_eq "$(cat "$dir"/Tasks/done.*)" 'Revisar informe'
    assert_ok cmp "$HOME/clip" "$dir/Snippets/Example.md"
    assert_fail test -e injected
    assert_fail test -e "$XDG_DATA_HOME/urb-tools/productivity/_general/Tasks"
    assert_status 2 "$URB_HOME/bin/urb" productivity ../Demo
    _dstty_same
    _dscreen_restored "$HOME/prod.pty"
}

test_productivity_theme_validated_and_shared() {
    local urb="$URB_HOME/bin/urb" name
    load_urb
    for name in matrix blood cyberpunk arctic retro minimal classic; do
        assert_ok "$urb" theme set "$name"
        assert_contains "$("$urb" theme list)" "Current: $name"
    done
    assert_status 2 "$urb" theme set ../file
    assert_ok "$urb" theme set matrix
    URB_COLOR_ON=1 URB_256=1
    ui_init_theme
    assert_contains "$T_TITLE" '38;5;82m'
    ui_init_theme retro
    assert_contains "$T_TITLE" '38;5;220m'
    assert_contains "$("$urb" theme list)" "Current: matrix"
    URB_COLOR_ON=0
    ui_init_theme
    assert_eq "$T_TITLE" ""
    if command -v zsh >/dev/null; then
        assert_eq "$(zsh -f -c 'source "$URB_HOME/lib/appearance.sh"; urb_appearance; echo "$URB_C_PRIMARY"')" 82
    fi
}
