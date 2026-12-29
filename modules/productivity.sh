#!/usr/bin/env bash
# Notas Markdown, tareas de una línea y fragmentos de texto. Ningún texto se ejecuta.
productivity_help() {
    cat <<'EOF'
urb productivity [WORKSPACE]   Notes, tasks and snippets (dashboard T)
  Choose General or a saved workspace. The first note opens its existing notebook.
  Tasks can be completed and reopened. Snippets are copied, never run.
  Editing uses nano. Clipboard: wl-copy, xclip or xsel.
EOF
}

_prod_copy() {
    if [[ -n "${WAYLAND_DISPLAY:-}" ]] && has_cmd wl-copy; then wl-copy < "$1"
    elif [[ -n "${DISPLAY:-}" ]] && has_cmd xclip; then xclip -selection clipboard -in < "$1"
    elif [[ -n "${DISPLAY:-}" ]] && has_cmd xsel; then xsel --clipboard --input < "$1"
    else msg_err "Clipboard unavailable. Install wl-clipboard, xclip or xsel."; return 1; fi
}

_prod_editor() {
    has_cmd nano || { msg_err "Install nano to edit text."; return 1; }
    [[ ! -L "$1" ]] || return 1
    ui_screen_leave
    nano -- "$1"
    local rc=$?
    ui_screen_enter
    ui_suspend
    return "$rc"
}

_prod_new() {
    local dir="$1" text path
    ui_prompt text "Name (letters, digits, - or _)" || return 0
    [[ -n "$text" ]] || return 0
    _ws_name "$text" || { msg_err "Invalid name."; return 1; }
    path="$dir/$text.md"
    [[ ! -e "$path" && ! -L "$path" ]] || { msg_err "Name already in use."; return 1; }
    _prod_editor "$path"
}

_prod_items() {
    local kind="$1" dir="$root/$1" path label file i
    local -a rows paths
    if [[ "$kind" == Tasks ]]; then _task_menu "${root##*/}" 1; return; fi
    mkdir -p -- "$dir" || return 1
    while :; do
        rows=("New|Add to $kind"); paths=("")
        if [[ "$kind" == Notes ]]; then
            rows+=("Notebook|Main Markdown file"); paths+=("$notebook")
        fi
        for file in "$dir"/*.md; do
            [[ -f "$file" && ! -L "$file" ]] || continue
            label="${file##*/}"
            _ws_name "${label%.md}" || continue
            rows+=("${label%.md}|Open"); paths+=("$file")
        done
        ui_menu "$kind · $scope" "Select an item" "${rows[@]}" || return 0
        i=$UI_CHOICE
        if (( i == 0 )); then _prod_new "$dir" || ui_pause; continue; fi
        path="${paths[i]}"
        if [[ "$path" == "$notebook" ]]; then _prod_editor "$path" || ui_pause; continue; fi
        [[ -f "$path" && ! -L "$path" ]] || continue
        label="${rows[i]%%|*}"
        ui_menu "$kind" "$label" "Open & edit" "Copy text" "Delete" || continue
        case "$UI_CHOICE" in
            0) _prod_editor "$path" || ui_pause ;;
            1) if _prod_copy "$path"; then msg_ok "Copied to clipboard."; fi; ui_pause ;;
            2) if confirm "Delete '$label'?"; then rm -- "$path" || ui_pause; fi ;;
        esac
    done
}

_prod_overview() {
    local -a notes pending completed snippets
    local restore=0
    shopt -q nullglob || restore=1
    shopt -s nullglob
    notes=("$root"/Notes/*.md)
    [[ -f "$notebook" ]] && notes+=("$notebook")
    pending=("$root"/Tasks/task.*)
    completed=("$root"/Tasks/done.*)
    snippets=("$root"/Snippets/*.md)
    (( restore )) && shopt -u nullglob
    ui_menu PRODUCTIVITY "$scope" "Notes|${#notes[@]} saved · Markdown notebook" \
        "Tasks|${#pending[@]} pending · ${#completed[@]} completed" "Snippets|${#snippets[@]} saved · edit and copy"
}

productivity_main() {
    local scope="${1:-}" root notebook kind
    local -a WS_NAMES WS_ITEMS WS_STARS
    if (( $# == 0 )) && _ws_name "${URB_DESK:-}" && _ws_read "$URB_DESK"; then
        scope="$URB_DESK"
        set -- "$scope"
    fi
    if [[ "$scope" == --help ]]; then productivity_help; return; fi
    if (( $# > 1 )) || { (( $# == 1 )) && { ! _ws_name "$scope" || ! _ws_read "$scope"; }; }; then
        msg_err "Choose a saved workspace from 'urb ws list'."; return 2
    fi
    [[ -t 0 && -t 1 ]] || { productivity_help; return 1; }
    umask 077
    ui_install_traps
    ui_screen_enter
    while :; do
        if (( $# == 0 )); then
            _ws_collect
            ui_menu PRODUCTIVITY "Choose a workspace" 'General|Personal items' "${WS_ITEMS[@]}" \
                'All tasks|Pending across every workspace' || break
            if (( UI_CHOICE > ${#WS_NAMES[@]} )); then _task_menu "" 0; continue; fi
            if (( UI_CHOICE == 0 )); then scope=""; else scope="${WS_NAMES[UI_CHOICE-1]}"; fi
        fi
        root="$URB_DATA_DIR/productivity/${scope:-_general}"
        notebook="$root/notebook.md"
        if [[ -n "$scope" ]]; then notebook="$WS_ROOT/notes/$scope.md"; else scope=General; fi
        mkdir -p -- "$root" "${notebook%/*}" || { ui_pause; break; }
        while _prod_overview; do
            case "$UI_CHOICE" in 0) kind=Notes ;; 1) kind=Tasks ;; 2) kind=Snippets ;; esac
            _prod_items "$kind" || ui_pause
        done
        (( $# == 0 )) || break
    done
    ui_screen_leave
    ui_remove_traps
}
