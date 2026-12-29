#!/usr/bin/env bash
# El doble de Git redirige únicamente el fetch a un repositorio local.
test_update_checks_backup_install_and_refusals() {
    local src="$HOME/clone" remote="$HOME/upstream" old tip app="$HOME/.local/lib/urb-tools"
    mkdir "$src" "$HOME/mock"
    cp -R "$URB_HOME"/{bin,lib,modules,config,godmode,commands,docs,README.md,LICENSE,install.sh,uninstall.sh} "$src/"
    cd "$src" || return 1
    export GIT_AUTHOR_NAME=Test GIT_AUTHOR_EMAIL=test@example.org GIT_COMMITTER_NAME=Test GIT_COMMITTER_EMAIL=test@example.org
    export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_ALLOW_PROTOCOL=file
    git init -q -b main
    git config core.filemode true
    chmod 644 modules/workspace.sh
    git add .
    git commit -qm initial
    old=$(git rev-parse HEAD)
    git clone -q "$src" "$remote"
    printf '\nUpdate\n' >> "$remote/README.md"
    git -C "$remote" commit -qam 'New release'
    tip=$(git -C "$remote" rev-parse HEAD)
    git remote add origin https://github.com/Urbii22/urb-tools.git
    export REAL_GIT
    REAL_GIT=$(command -v git)
    cat > "$HOME/mock/git" <<'SH'
#!/usr/bin/env bash
if [[ "$1" == fetch ]]; then
    exec "$REAL_GIT" fetch --no-tags "$HOME/upstream" refs/heads/main:refs/remotes/origin/main
fi
exec "$REAL_GIT" "$@"
SH
    chmod +x "$HOME/mock/git"
    export PATH="$HOME/mock:$PATH"
    assert_ok bash install.sh --no-deps --yes --link
    assert_eq "$(git status --porcelain)" ""
    printf '\nlocal copy\n' >> README.md
    assert_contains "$(bin/urb about 2>&1)" '+local'
    assert_ok bash install.sh --no-deps --yes
    git restore -- README.md
    assert_contains "$("$app/bin/urb" about 2>&1)" '+local'
    assert_not_contains "$(bin/urb about 2>&1)" '+local'
    assert_ok bash install.sh --no-deps --yes
    assert_contains "$(bin/urb about)" "main · ${old:0:8}"
    assert_contains "$("$app/bin/urb" about)" "installed · ${old:0:8}"
    assert_contains "$(PATH="$HOME/.local/bin:$PATH" bin/urb about 2>&1)" 'different copy'
    assert_contains "$("$app/bin/urb" update check 2>&1)" 'New release'
    assert_eq "$(git rev-parse HEAD)" "$old"
    touch pending
    assert_fail "$app/bin/urb" --yes update apply
    rm pending
    touch "$app/custom"
    assert_fail "$app/bin/urb" --yes update apply
    rm "$app/custom"
    git switch -qc other
    assert_fail bin/urb --yes update apply
    git switch -q main
    assert_eq "$(git rev-parse HEAD)" "$old"
    assert_ok "$app/bin/urb" --yes update apply
    assert_eq "$(git rev-parse HEAD)" "$tip"
    assert_eq "$(git for-each-ref --format='%(objectname)' refs/heads/urb-backup/)" "$old"
    assert_ok cmp "$app/README.md" "$remote/README.md"
    assert_contains "$("$app/bin/urb" about)" "installed · ${tip:0:8}"
    assert_contains "$(bin/urb update check 2>&1)" 'Already up to date'
    git remote set-url origin https://example.org/other
    assert_fail bin/urb update check
}
