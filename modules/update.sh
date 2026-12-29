#!/usr/bin/env bash
# Detect the running tree independently from the caller's current directory.
# In a copied installation the Git HEAD may have moved since install.sh ran.
urb_build_info() {
    local marker="$URB_HOME/.urb-install" key value
    BUILD_MODE=portable BUILD_ROOT="$URB_HOME" BUILD_REV="" BUILD_HEAD="" BUILD_BRANCH="" BUILD_MODIFIED=0
    if [[ -f "$marker" ]]; then
        BUILD_MODE=installed BUILD_ROOT=
        while IFS='=' read -r key value; do
            case "$key" in
                source) [[ "$value" == /* ]] && BUILD_ROOT="$value" ;;
                revision) [[ "$value" =~ ^[0-9a-f]{40,64}$ ]] && BUILD_REV="$value" ;;
                modified) [[ "$value" == 1 ]] && BUILD_MODIFIED=1 ;;
            esac
        done < "$marker"
    fi
    if [[ -n "$BUILD_ROOT" && -e "$BUILD_ROOT/.git" ]] && has_cmd git; then
        BUILD_HEAD=$(git -C "$BUILD_ROOT" rev-parse --verify HEAD 2>/dev/null) || BUILD_HEAD=
        BUILD_BRANCH=$(git -C "$BUILD_ROOT" symbolic-ref --short -q HEAD 2>/dev/null) || BUILD_BRANCH=detached
        if [[ "$BUILD_MODE" != installed && -n "$BUILD_HEAD" ]]; then
            BUILD_MODE=checkout BUILD_REV=$BUILD_HEAD
            if [[ -n "$(GIT_OPTIONAL_LOCKS=0 git -C "$BUILD_ROOT" status --porcelain -- bin lib modules config godmode commands docs README.md LICENSE install.sh uninstall.sh 2>/dev/null)" ]]; then
                BUILD_MODIFIED=1
            fi
        fi
    fi
    BUILD_LABEL="$BUILD_MODE"
    if [[ "$BUILD_MODE" == checkout ]]; then BUILD_LABEL="$BUILD_BRANCH"; fi
    if [[ -n "$BUILD_REV" ]]; then BUILD_LABEL+=" · ${BUILD_REV:0:8}"; fi
    if (( BUILD_MODIFIED )); then BUILD_LABEL+=" +local"; fi
}

urb_about() {
    local launcher
    urb_build_info
    msg_section "URB-TOOLS $URB_VERSION"
    printf '  %-14s %s\n' "Running" "$BUILD_LABEL" "Location" "$URB_HOME/bin/urb" \
        "User data" "$URB_DATA_DIR" "Theme" "$URB_APPEARANCE"
    if (( BUILD_MODIFIED )); then msg_warn "Local changes included. The revision alone does not identify this copy."; fi
    if [[ "$BUILD_MODE" == installed ]]; then
        printf '  %-14s %s\n' "Source" "${BUILD_ROOT:-unknown}" "Source HEAD" "${BUILD_HEAD:0:8} $BUILD_BRANCH"
        if [[ -z "$BUILD_REV" || -z "$BUILD_HEAD" ]]; then
            msg_warn "Cannot verify the installed revision. Check the original Git clone."
        elif [[ "$BUILD_REV" != "$BUILD_HEAD" ]]; then
            msg_warn "Installed copy and source differ. Run 'urb update check' before switching."
        fi
    fi
    launcher=$(type -P urb 2>/dev/null || true)
    if [[ -n "$launcher" && ! "$launcher" -ef "$URB_HOME/bin/urb" ]]; then
        msg_warn "PATH points to a different copy: $launcher"
        msg_dim "    Run 'urb about' and './bin/urb about' to compare."
    fi
    return 0
}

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
    urb_build_info
    if [[ "$BUILD_MODE" == installed ]]; then
        installed=1
        src=$BUILD_ROOT
        current=$BUILD_REV
        [[ -n "$current" ]] || { msg_err "Reinstall once from your Git clone to record the revision."; return 1; }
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
