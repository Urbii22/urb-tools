#!/usr/bin/env bash

test_backup_personal_roundtrip_preserves_edits() {
    local urb="$URB_HOME/bin/urb" data="$XDG_DATA_HOME/urb-tools" items zip other
    items="$data/productivity/Dev"
    other="$HOME/New profile"
    mkdir -p "$items/Tasks" "$items/Snippets" "$data/workspaces/notes" "$data/palette" "$data/scans" "$data/productivity/_general/Notes"
    assert_ok "$urb" ws new Dev development
    assert_ok "$urb" ws favorite Dev
    assert_ok "$urb" theme set matrix
    printf 'project\n' > "$data/workspaces/notes/Dev.md"
    printf 'personal\n' > "$data/productivity/_general/Notes/Plan.md"
    printf 'first\n' > "$items/Tasks/task.abc"
    printf 'second\n' > "$items/Tasks/done.def"
    printf 'code\n' > "$items/Snippets/My_code.md"
    printf 'monitor\n' > "$data/palette/favorites"
    printf 'private\n' > "$data/scans/private.txt"
    printf 'custom command\n' > "$XDG_CONFIG_HOME/urb-tools/layout.conf"
    assert_ok "$urb" backup create
    zip=$("$urb" backup list)
    assert_file "$zip"
    assert_eq "$(stat -c %a "$zip")" 600
    assert_fail "$urb" backup create "$zip"
    assert_contains "$("$urb" backup show "$zip")" "Existing (kept): 8"
    export XDG_DATA_HOME="$other/data" XDG_CONFIG_HOME="$other/config"
    data="$XDG_DATA_HOME/urb-tools"
    assert_contains "$("$urb" backup show "$zip")" 'Missing: 8'
    assert_fail test -e "$data"
    assert_ok "$urb" theme set retro
    assert_ok "$urb" --yes backup restore "$zip"
    assert_contains "$("$urb" theme list)" 'Current: retro'
    assert_contains "$("$urb" ws list)" '* Dev'
    assert_eq "$(cat "$data/productivity/_general/Notes/Plan.md")" personal
    assert_eq "$(cat "$data/workspaces/notes/Dev.md")" project
    assert_ok cmp "$data/productivity/Dev/Snippets/My_code.md" "$items/Snippets/My_code.md"
    assert_fail test -e "$data/scans/private.txt"
    assert_fail test -e "$XDG_CONFIG_HOME/urb-tools/layout.conf"
    mv "$data/productivity/Dev/Tasks/task.abc" "$data/productivity/Dev/Tasks/done.abc"
    assert_contains "$("$urb" --yes backup restore "$zip")" "Restored 0 files"
    assert_fail test -e "$data/productivity/Dev/Tasks/task.abc"
}

test_backup_invalid_archives_and_links_leave_destinations_alone() {
    local urb="$URB_HOME/bin/urb" data="$XDG_DATA_HOME/urb-tools"
    assert_fail "$urb" backup create "$HOME/empty.zip"
    assert_fail test -e "$HOME/empty.zip"
    python3 - <<'PY'
import zipfile
for i, key in enumerate(["data/../outside", "config/urb.conf", "/tmp/bad", "config/theme"]):
    with zipfile.ZipFile(str(i)+".zip","w") as archive:
        archive.comment = b"URB personal files v1"
        archive.writestr("data/palette/favorites", "monitor")
        archive.writestr(key, "retro")
PY
    local i
    for i in 0 1 2; do assert_fail "$urb" --yes backup restore "$i.zip"; done
    assert_fail test -e "$data/palette/favorites"
    mkdir -p "$data" "$HOME/other"
    ln -s "$HOME/other" "$data/palette"
    assert_fail "$urb" --yes backup restore 3.zip
    assert_fail test -e "$HOME/other/favorites"
    assert_fail test -e "$XDG_CONFIG_HOME/urb-tools/theme"
}
