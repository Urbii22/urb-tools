#!/usr/bin/env bash
update_help() {
    cat <<'EOF'
urb update check   Check origin/main and list changes (default)
urb update apply   Confirm a fast-forward with a local backup
Requires a clean main checkout of Urbii22/urb-tools. Restart URB after updating.
EOF
}

_update_clean() {
    local state
    [[ "$(git symbolic-ref --short HEAD)" == main && "$(git rev-parse HEAD)" == "$before" ]] || {
        msg_err "Update requires the original main branch. Check git status."; return 1;
    }
    state="$(git status --porcelain --untracked-files=all)" || return 1
    [[ -z "$state" ]] || { msg_err "Local changes found. Review git status first."; return 1; }
    if (( installed )); then
        local tmp
        tmp=$(mktemp -d) || return 1
        if ! git archive "$current" bin lib modules config godmode commands docs README.md LICENSE install.sh uninstall.sh |
            tar -xf - -C "$tmp" || ! diff -qr --exclude=.urb-install --exclude=__pycache__ "$tmp" "$URB_HOME" >/dev/null; then
            rm -rf -- "$tmp"
            msg_err "Installed files differ from their revision. Review the installation before updating."
            return 1
        fi
        rm -rf -- "$tmp"
    fi
}

update_main() (
    local mode="${1:-check}" src="$URB_HOME" installed=0 current before target url backup
    case "$mode" in help|--help|-h) update_help; return 0 ;; check|apply) ;; *) update_help; return 2 ;; esac
    (( $# <= 1 )) || { update_help; return 2; }
    umask 077
    export GIT_TERMINAL_PROMPT=0
    if [[ -f "$URB_HOME/.urb-install" ]]; then
        installed=1
        src=$(sed -n 's/^source=//p' "$URB_HOME/.urb-install")
        current=$(sed -n 's/^revision=//p' "$URB_HOME/.urb-install")
        [[ "$current" =~ ^[0-9a-f]{40}$ ]] || { msg_err "Reinstall once from your Git clone to record the revision."; return 1; }
    fi
    if [[ "$src" != /* || ! -d "$src" ]] || ! cd -P -- "$src"; then
        msg_err "Git source folder unavailable."; return 1
    fi
    [[ "$(git rev-parse --show-toplevel)" == "$PWD" ]] || { msg_err "Update requires a Git clone."; return 1; }
    url=$(git remote get-url origin) || return 1
    case "${url%.git}" in https://github.com/Urbii22/urb-tools|git@github.com:Urbii22/urb-tools) ;;
        *) msg_err "Expected origin: github.com/Urbii22/urb-tools"; return 1 ;;
    esac
    before=$(git rev-parse HEAD) || return 1
    current="${current:-$before}"
    _update_clean || return 1
    git fetch --no-tags origin refs/heads/main:refs/remotes/origin/main || return 1
    target=$(git rev-parse refs/remotes/origin/main) || return 1
    if ! git merge-base --is-ancestor "$before" "$target" || ! git merge-base --is-ancestor "$current" "$target"; then
        msg_err "History diverged. Nothing updated."; return 1;
    fi
    printf 'Current: %.10s   GitHub main: %.10s\n' "$current" "$target"
    if [[ "$current" == "$target" && "$before" == "$target" ]]; then msg_ok "Already up to date."; return 0; fi
    git --no-pager log --oneline -12 "$current..$target" || return 1
    [[ "$mode" == apply ]] || return 0
    confirm "Back up and update main?" || return 0
    _update_clean || return 1
    backup="urb-backup/$(date +%Y%m%d-%H%M%S)-${current:0:8}"
    git branch "$backup" "$current" || return 1
    msg_ok "Backup branch: $backup"
    git merge --ff-only --no-overwrite-ignore "$target" || return 1
    if (( installed )); then
        URB_APP_DIR="$URB_HOME" bash ./install.sh --no-deps || {
            msg_err "Installation failed. Review the installer output and retry 'urb update apply'."; return 1;
        }
    fi
    msg_ok "Updated. Exit and restart URB."
)
