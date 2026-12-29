#!/usr/bin/env bash

test_tasks_cli_pending_scope_and_reopen() {
    local urb="$URB_HOME/bin/urb" id
    assert_ok "$urb" ws new Dev general
    assert_ok env URB_DESK=Dev "$urb" tasks add "Revisar el menú"
    assert_ok "$urb" tasks add "Preparar informe"
    assert_contains "$("$urb" tasks)" 'Revisar el menú'
    assert_not_contains "$("$urb" tasks --general)" 'Revisar'
    assert_not_contains "$("$urb" tasks -w Dev)" 'Preparar'
    id=$("$urb" tasks -w Dev | awk '{print $3}')
    assert_ok "$urb" tasks 'done' "$id"
    assert_eq "$("$urb" tasks -w Dev list)" ""
    assert_contains "$("$urb" tasks list --all)" "[x]  $id"
    assert_ok "$urb" tasks -w Dev reopen "$id"
    assert_contains "$("$urb" tasks -w Dev)" "[ ]  $id"
    assert_status 2 "$urb" tasks -w ../Dev add test
    assert_fail env URB_DESK=deleted "$urb" tasks add "do not redirect"
    assert_status 2 "$urb" tasks add $'bad\nline'
    assert_status 2 "$urb" tasks add '   '
    assert_status 2 "$urb" tasks 'done' ../bad
}

test_tasks_ambiguous_ids_and_stale_changes_are_safe() {
    load_urb
    source "$URB_HOME/modules/tasks.sh"
    local urb="$URB_HOME/bin/urb" root="$URB_DATA_DIR/productivity" file
    assert_ok "$urb" ws new Dev 2
    mkdir -p "$root/"{_general,Dev}/Tasks
    file="$root/Dev/Tasks/task.abc"
    printf 'Old\n' > "$file"
    printf 'Personal\n' > "$root/_general/Tasks/task.abc"
    assert_fail "$urb" tasks 'done' abc
    assert_ok _task_change "$file" Old edit New
    assert_fail _task_change "$file" Old delete
    assert_eq "$(cat "$file")" New
    assert_ok "$urb" tasks --workspace Dev 'done' abc
    assert_file "$root/Dev/Tasks/done.abc"
    assert_file "$root/_general/Tasks/task.abc"
    assert_eq "$(stat -c %a "$root/Dev/Tasks/done.abc")" 600
}

_task_board_keys() {
    sleep .8; printf 2
    sleep .5; printf 3
    sleep .4; printf ' revisada\n'
    sleep .5; printf 2
    sleep .4; printf 1
    sleep .5; printf q
}

test_tasks_board_edit_and_complete() {
    source "$URB_HOME/tests/test_dashboard.sh"
    _dhave_script || return 0
    local urb="$URB_HOME/bin/urb"
    assert_ok "$urb" ws new Dev 2
    assert_ok "$urb" tasks -w Dev add Original
    _dpty "$HOME/tasks.pty" 'tasks menu' _task_board_keys 24 80
    assert_eq "$(_drc "$HOME/tasks.pty")" 0
    assert_eq "$("$urb" tasks)" ""
    assert_contains "$("$urb" tasks list --all)" 'Original revisada'
    _dstty_same
    _dscreen_restored "$HOME/tasks.pty"
}

_task_group_keys() {
    sleep .8; printf 1
    sleep .4; printf q
    sleep .4; printf 1
    sleep .4; printf 2
    sleep .4; printf 'Nueva tarea\n'
    sleep .5; printf q
}

test_tasks_global_new_chooses_workspace_and_respects_cancel() {
    source "$URB_HOME/tests/test_dashboard.sh"
    _dhave_script || return 0
    local urb="$URB_HOME/bin/urb"
    assert_ok "$urb" ws new Dev 2
    _dpty "$HOME/new.pty" 'tasks menu' _task_group_keys 24 80
    assert_eq "$(_drc "$HOME/new.pty")" 0
    assert_eq "$("$urb" tasks --general)" ""
    assert_contains "$("$urb" tasks -w Dev)" 'Nueva tarea'
    _dstty_same
    _dscreen_restored "$HOME/new.pty"
}
