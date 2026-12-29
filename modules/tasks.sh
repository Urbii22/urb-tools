#!/usr/bin/env bash
# One store for Productivity, the global task list and quick capture.
tasks_help() {
    cat <<'EOF'
urb tasks [--workspace NAME | --general] [action]
  list [--all]    Show pending tasks, or include completed ones
  menu            Manage tasks with the keyboard
  add [TEXT]      Quick capture (prompt when TEXT is omitted)
  done ID         Complete a task
  reopen ID       Move a completed task back to pending

Inside a workspace, new tasks belong to it. Otherwise they go to General.
With no scope, list and menu cover all saved workspaces and General.
EOF
}

_task_text() {
    if [[ "$1" != *[![:space:]]* || "$1" == *[[:cntrl:]]* ]] || (( ${#1} > 500 )); then
        msg_err "Use one nonempty line of up to 500 characters."
        return 2
    fi
}

_task_create() (
    local dir="$1" text="$2" tmp id
    _task_text "$text" || return 2
    umask 077
    mkdir -p -- "$dir" || return 1
    tmp=$(mktemp "$dir/.new.XXXXXXXX") || return 1
    trap 'rm -f -- "$tmp"' EXIT
    id="${tmp##*.}"
    printf '%s\n' "$text" > "$tmp" && [[ ! -e "$dir/done.$id" ]] && ln -T -- "$tmp" "$dir/task.$id" || return 1
    msg_ok "Task added [$id]"
)

_task_read() {
    local file="$1"
    [[ -f "$file" && ! -L "$file" && "${file##*/}" =~ ^(task|done)\.[a-zA-Z0-9]+$ ]] || return 1
    IFS= read -r TASK_TEXT < "$file" || return 1
    [[ "$TASK_TEXT" != *[[:cntrl:]]* ]]
}

# Check the version the user saw after taking the lock. A stale selection must
# never overwrite a task edited or completed in another terminal.
_task_change() (
    local path="$1" expected="$2" action="$3" replacement="${4:-}" dir="${1%/*}" id="${1##*.}" tmp other
    umask 077
    exec 9< "$dir" || return 1
    flock -x 9 || return 1
    if ! _task_read "$path" || [[ "$TASK_TEXT" != "$expected" ]]; then
        msg_warn "Task changed. Refresh and try again."
        return 1
    fi
    case "$action" in
        done|reopen)
            if [[ "$action" == 'done' ]]; then other="$dir/done.$id"; else other="$dir/task.$id"; fi
            if [[ "$path" == "$other" ]]; then msg_info "Task already in that state."; return 0; fi
            [[ ! -e "$other" && ! -L "$other" ]] || { msg_err "Task ID conflict. No change made."; return 1; }
            mv -nT -- "$path" "$other" && [[ ! -e "$path" ]] ;;
        edit)
            _task_text "$replacement" || return 2
            tmp=$(mktemp "$dir/.edit.XXXXXXXX") || return 1
            trap 'rm -f -- "$tmp"' EXIT
            printf '%s\n' "$replacement" > "$tmp" && mv -fT -- "$tmp" "$path" ;;
        delete) rm -- "$path" ;;
        *) return 2 ;;
    esac
)

_task_collect() {
    local group file state folder label TASK_TEXT
    local -a WS_NAMES WS_STARS WS_ITEMS groups states=(task)
    TASK_PATHS=(); TASK_LINES=(); TASK_GROUPS=(); TASK_MARKS=()
    if [[ -n "$1" ]]; then groups=("$1")
    else _ws_collect; groups=(_general "${WS_NAMES[@]}"); fi
    if (( $2 )); then states+=('done'); fi
    for state in "${states[@]}"; do
        for group in "${groups[@]}"; do
            folder="$URB_DATA_DIR/productivity/$group/Tasks"
            case "$group" in _general) label=General ;; General) label='WS: General' ;; *) label="$group" ;; esac
            for file in "$folder/$state".*; do
                _task_read "$file" || continue
                TASK_PATHS+=("$file"); TASK_LINES+=("$TASK_TEXT"); TASK_GROUPS+=("$label")
                if [[ "$state" == task ]]; then TASK_MARKS+=('[ ]'); else TASK_MARKS+=('[x]'); fi
            done
        done
    done
}

_task_prompt() {
    local group="$1" entry="" label
    label="$group"; [[ "$group" == _general ]] && label=General
    ui_prompt entry "New task in $label (Enter cancels)" || return 0
    [[ -n "$entry" ]] || return 0
    _task_create "$URB_DATA_DIR/productivity/$group/Tasks" "$entry"
}

_task_pick_group() {
    local -a WS_NAMES WS_STARS WS_ITEMS
    _ws_collect
    TASK_NEW_GROUP=_general
    (( ${#WS_NAMES[@]} )) || return 0
    ui_menu "NEW TASK" "Where should this task go?" 'General|Personal items' "${WS_ITEMS[@]}" || return 1
    if (( UI_CHOICE > 0 )); then TASK_NEW_GROUP="${WS_NAMES[UI_CHOICE-1]}"; fi
}

_task_menu() {
    local group="$1" all="$2" i title action path text changed label filter TASK_NEW_GROUP
    local -a TASK_PATHS TASK_LINES TASK_GROUPS TASK_MARKS rows
    title="${group:-All workspaces}"
    [[ "$title" == _general ]] && title=General
    while :; do
        _task_collect "$group" "$all"
        filter="Show completed"; (( all )) && filter="Hide completed"
        rows=("New|Add to $title")
        [[ -n "$group" ]] || rows=('New|Choose a workspace or General')
        for i in "${!TASK_PATHS[@]}"; do
            label="${TASK_MARKS[i]}"
            if [[ -z "$group" ]]; then label+=" ${TASK_GROUPS[i]:0:14}"; fi
            rows+=("$label|${TASK_LINES[i]}")
        done
        rows+=("$filter|Switch view")
        ui_menu "TASKS · $title" "${#TASK_PATHS[@]} tasks · select to manage" "${rows[@]}" || return 0
        if (( UI_CHOICE == 0 )); then
            TASK_NEW_GROUP=$group
            [[ -n "$group" ]] || _task_pick_group || continue
            _task_prompt "$TASK_NEW_GROUP" || ui_pause
            continue
        fi
        if (( UI_CHOICE == ${#rows[@]}-1 )); then all=$((1-all)); continue; fi
        i=$((UI_CHOICE-1))
        path="${TASK_PATHS[i]}"; text="${TASK_LINES[i]}"
        if [[ "${TASK_MARKS[i]}" == '[ ]' ]]; then action='done'; label=Complete; else action=reopen; label=Reopen; fi
        ui_menu "TASK · ${TASK_GROUPS[i]}" "$text" "$label" "View full task" "Edit" "Delete" || continue
        case "$UI_CHOICE" in
            0) _task_change "$path" "$text" "$action" || ui_pause ;;
            1) printf '%s\n\n%s\n' "${TASK_GROUPS[i]} · ${path##*.}" "$text"; ui_pause ;;
            2) ui_prompt changed "Edit (clear to cancel)" "" "$text" || continue
               [[ -n "$changed" && "$changed" != "$text" ]] || continue
               _task_change "$path" "$text" edit "$changed" || ui_pause ;;
            3) printf '%s\n' "$text"
               if confirm "Delete this task?"; then _task_change "$path" "$text" delete || ui_pause; fi ;;
        esac
    done
}

tasks_main() {
    local group="" action all=0 i pick=-1
    local -a TASK_PATHS TASK_LINES TASK_GROUPS TASK_MARKS
    case "${1:-}" in
        --workspace|-w)
            group="${2:-}"
            if ! _ws_name "$group" || ! _ws_read "$group"; then msg_err "Unknown workspace."; return 2; fi
            shift 2 ;;
        --general) group=_general; shift ;;
    esac
    action="${1:-list}"; (( $# )) && shift
    case "$action" in
        -h|--help|help) tasks_help; return 0 ;;
        add)
            if [[ -z "$group" && -n "${URB_DESK:-}" ]]; then
                group=$URB_DESK
                if ! _ws_name "$group" || ! _ws_read "$group"; then
                    msg_err "The active workspace is unavailable. Use --general or --workspace NAME."
                    return 1
                fi
            fi
            if (( $# )); then _task_create "$URB_DATA_DIR/productivity/${group:-_general}/Tasks" "$*"
            elif [[ -t 0 && -t 1 ]]; then _task_prompt "${group:-_general}"
            else msg_err "Supply task text or run from a terminal."; return 2; fi
            return ;;
        menu|list)
            if [[ "${1:-}" == --all ]]; then all=1; shift; fi
            (( $# == 0 )) || { tasks_help; return 2; }
            if [[ "$action" == menu ]]; then
                [[ -t 0 && -t 1 ]] || { msg_err "Use 'urb tasks list' without a terminal."; return 1; }
                ui_install_traps; ui_screen_enter
                _task_menu "$group" "$all"
                ui_screen_leave; ui_remove_traps; return 0
            fi ;;
        done|reopen)
            if (( $# != 1 )) || [[ ! "$1" =~ ^[a-zA-Z0-9]+$ ]]; then msg_err "Specify a task ID."; return 2; fi
            all=1 ;;
        *) tasks_help; return 2 ;;
    esac
    _task_collect "$group" "$all"
    for i in "${!TASK_PATHS[@]}"; do
        if [[ "$action" == list ]]; then
            printf '%s  %s  %-12s  %s\n' "${TASK_MARKS[i]}" "${TASK_PATHS[i]##*.}" "${TASK_GROUPS[i]}" "${TASK_LINES[i]}"
        elif [[ "${TASK_PATHS[i]##*.}" == "$1" ]]; then
            (( pick == -1 )) || { msg_err "Several matches. Choose --workspace NAME or --general."; return 1; }
            pick=$i
        fi
    done
    [[ "$action" == list ]] && return 0
    (( pick >= 0 )) || { msg_err "Task ID not found."; return 1; }
    _task_change "${TASK_PATHS[pick]}" "${TASK_LINES[pick]}" "$action"
}
