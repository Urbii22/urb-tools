#!/usr/bin/env bash
# Grupos de paneles QTerminal. Independientes de los casos de BLUE y de tmux.
WS_ROOT="$URB_DATA_DIR/workspaces"
_WS_MODES=(shell god red blue monitor network logs notes)
_WS_TEMPLATES=(general development laboratory soc system)

ws_help() {
    cat <<'EOF'
urb workspace (alias: urb ws) — QTerminal workspaces
  urb ws                              Dashboard W: open or manage workspaces
  urb ws new [NAME]                   Interactive wizard
  urb ws new NAME TEMPLATE [FOLDER]   Save a preset using one folder for all panes
  urb ws list | show NAME             Inspect saved workspaces
  urb ws check NAME                   Check folders, dependencies and QTerminal without opening
  urb ws open NAME                    Open a new QTerminal tab
  urb ws last                         Show the last successfully opened workspace
  urb ws reopen                       Rebuild its panes in a new tab
  urb ws edit NAME                    Change folders, modes or pane count
  urb ws duplicate NAME COPY          Make an independent copy
  urb ws favorite NAME                Toggle a favorite (also in Palette)
  urb ws delete NAME                  Delete only the definition, with confirmation

Templates: general, development, laboratory, soc, system or 1-9 shell panes.
Names: 1-40 letters (A-Z, a-z), digits, underscores or hyphens. Start with a letter or digit.
Example: urb ws new Dev development ~/projects
Opening needs QTerminal and busctl. Notes use nano. No processes are restored.
EOF
}

_ws_name() { [[ "$1" =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]{0,39}$ ]]; }

# The last launch is a shortcut, never an instruction to start anything at login.
_ws_last() {
    WS_LAST=""
    local file="$WS_ROOT/.last" name
    [[ -f "$file" && ! -L "$file" ]] || return 1
    IFS= read -r name < "$file" || return 1
    _ws_name "$name" || return 1
    [[ -f "$WS_ROOT/$name.ws" && ! -L "$WS_ROOT/$name.ws" ]] || return 1
    WS_LAST="$name"
}

_ws_remember() (
    local tmp
    umask 077
    tmp=$(mktemp "$WS_ROOT/.last.XXXXXXXX") || return 1
    trap 'rm -f -- "$tmp"' EXIT
    printf '%s\n' "$1" > "$tmp" && mv -fT -- "$tmp" "$WS_ROOT/.last"
)

_ws_count() {
    WS_COUNT="${#WS_MODES[@]} panes"
    if (( ${#WS_MODES[@]} == 1 )); then WS_COUNT="1 pane"; fi
}

_ws_folder() {
    local path="$1"
    case "$path" in
        '~') path="$HOME" ;;
        '~/'*) path="$HOME/${path:2}" ;;
    esac
    [[ -n "$path" && "$path" != *[[:cntrl:]]* && -d "$path" && -x "$path" ]] || {
        msg_err "Folder unavailable. Choose an existing directory." >&2; return 1;
    }
    (unset CDPATH; cd -L -- "$path" && [[ "$PWD" != *[[:cntrl:]]* ]] && printf '%s\n' "$PWD")
}

_ws_template() {
    local template="$1" dir="$2" i
    WS_STAR=0 WS_DIRS=() WS_MODES=()
    case "$template" in
        general)     WS_MODES=(god shell) ;;
        development) WS_MODES=(god shell monitor) ;;
        laboratory)  WS_MODES=(red shell notes monitor) ;;
        soc)         WS_MODES=(blue logs network monitor) ;;
        system)      WS_MODES=(monitor network logs) ;;
        [1-9])       for ((i=0; i<template; i++)); do WS_MODES+=(shell); done ;;
        *) msg_err "Unknown template. See 'urb help ws'."; return 2 ;;
    esac
    for i in "${!WS_MODES[@]}"; do WS_DIRS[i]="$dir"; done
}

# Primera línea: favorito. Cada fila contiene un modo fijo y una ruta absoluta.
# Nunca se interpreta como shell el contenido de un archivo guardado.
_ws_read() {
    local file="$WS_ROOT/$1.ws" line mode dir
    local -a rows
    [[ -f "$file" && ! -L "$file" && -r "$file" ]] || return 1
    mapfile -t -n 11 rows < "$file" || return 1
    (( ${#rows[@]} >= 2 && ${#rows[@]} <= 10 )) || return 1
    [[ "${rows[0]}" == [01] ]] || return 1
    WS_STAR="${rows[0]}" WS_MODES=() WS_DIRS=()
    for line in "${rows[@]:1}"; do
        mode="${line%% *}" dir="${line#* }"
        [[ "$mode" =~ ^[a-z]+$ && " ${_WS_MODES[*]} " == *" $mode "* &&
           "$dir" == /* && "$dir" != *[[:cntrl:]]* ]] || return 1
        WS_MODES+=("$mode"); WS_DIRS+=("$dir")
    done
    local IFS=$'\n'
    WS_ORIGINAL="${rows[*]}"
    _ws_count
}

_ws_load() {
    _ws_read "$1" || { msg_err "Cannot load workspace '$1'. Check 'urb ws list'."; return 1; }
}

_ws_write() (
    local name="$1" action="$2" file="$WS_ROOT/$1.ws" temp i
    umask 077
    has_cmd flock || { msg_err "Saving workspaces requires flock (util-linux)."; return 1; }
    mkdir -p -- "$WS_ROOT" || return 1
    exec 9< "$WS_ROOT" || return 1
    flock -x 9 || return 1
    if [[ "$action" == new ]]; then
        [[ ! -e "$file" && ! -L "$file" ]] || { msg_err "Workspace '$name' already exists."; return 1; }
    elif [[ ! -f "$file" || -L "$file" || "$(cat -- "$file")" != "$WS_ORIGINAL" ]]; then
        msg_err "Workspace changed. Reopen it before saving."
        return 1
    fi
    if [[ "$action" == delete ]]; then
        if _ws_last && [[ "$WS_LAST" == "$name" ]]; then rm -- "$WS_ROOT/.last" || return 1; fi
        rm -- "$file" && msg_ok "Deleted '$name'. Folders and notes kept."
        return
    fi
    temp="$(mktemp -- "$WS_ROOT/.save.XXXXXXXX")" || return 1
    trap 'rm -f -- "$temp"' EXIT
    {
        printf '%s\n' "$WS_STAR" || return 1
        for i in "${!WS_MODES[@]}"; do
            printf '%s %s\n' "${WS_MODES[i]}" "${WS_DIRS[i]}" || return 1
        done
    } > "$temp" && mv -fT -- "$temp" "$file" && _ws_count && msg_ok "Saved '$name' ($WS_COUNT)."
)

# Lista ordenada, compartida con PALETTE. No cambia el borrador del asistente.
_ws_collect() {
    local file name label WS_STAR WS_ORIGINAL WS_COUNT
    local -a WS_MODES WS_DIRS other=() descriptions=()
    WS_NAMES=() WS_ITEMS=() WS_STARS=()
    _ws_last || true
    for file in "$WS_ROOT"/*.ws; do
        name="${file##*/}"; name="${name%.ws}"
        _ws_name "$name" || continue
        _ws_read "$name" || continue
        label="$WS_COUNT · ${WS_MODES[*]}"
        if [[ "$name" == "$WS_LAST" ]]; then label="Last · $label"; fi
        if (( WS_STAR )); then
            WS_NAMES+=("$name"); WS_ITEMS+=("* $name|$label"); WS_STARS+=("$name")
        else
            other+=("$name"); descriptions+=("  $name|$label")
        fi
    done
    WS_NAMES+=("${other[@]}"); WS_ITEMS+=("${descriptions[@]}")
}

# The same local checks run before any tab is created and from the preview.
_ws_check_panes() {
    local name="$1" i tool profile=0 notes=0 rc=0
    for i in "${!WS_MODES[@]}"; do
        if [[ ! -d "${WS_DIRS[i]}" || ! -x "${WS_DIRS[i]}" ]]; then
            msg_err "Pane $((i+1)): folder unavailable. Run 'urb ws edit $name'."
            rc=1
        fi
        case "${WS_MODES[i]}" in
            god|red|blue) profile=1 ;;
            notes) notes=1 ;;
        esac
    done
    if (( profile )); then
        for tool in "${URB_GOD_TMUX:-tmux}" "${URB_GOD_ZSH:-zsh}"; do
            if ! has_cmd "$tool"; then
                msg_err "Missing $tool for the terminal profile. Check 'urb doctor'."
                rc=1
            fi
        done
    fi
    if (( notes )); then
        if ! has_cmd nano; then
            msg_err "Notes need nano. Install nano or choose another mode."
            rc=1
        fi
        local dir="$WS_ROOT/notes" note="$WS_ROOT/notes/$name.md"
        if [[ -L "$dir" || -L "$note" ||
              ( -e "$dir" && ( ! -d "$dir" || ! -x "$dir" || ! -w "$dir" ) ) ||
              ( -e "$note" && ( ! -f "$note" || ! -w "$note" ) ) ]]; then
            msg_err "Cannot edit this workspace notebook. Check permissions and links in $dir."
            rc=1
        fi
    fi
    has_cmd busctl || { msg_err "Opening workspaces needs QTerminal and busctl."; rc=1; }
    return "$rc"
}

_ws_check() {
    local name="$1" rc=0
    _ws_check_panes "$name" || rc=1
    if has_cmd busctl; then
        if ! _lq_find_service || ! _lq_window >/dev/null; then
            msg_err "No QTerminal window on the user D-Bus. Open QTerminal and try again."
            rc=1
        fi
    fi
    if (( ! rc )); then msg_ok "Ready. No tabs opened."; fi
    return "$rc"
}

_ws_open() {
    local name="$1" i mode cmd exe note
    local -A LAYOUT_DIR=() LAYOUT_CMD=()
    local -a positions=()
    _ws_name "$name" || return 2
    _ws_check_panes "$name" || return 1
    printf -v exe '%q' "$URB_HOME/bin/urb"
    for i in "${!WS_MODES[@]}"; do
        mode="${WS_MODES[i]}"
        case "$mode" in
            shell) cmd="" ;;
            god|red|blue|monitor) cmd="$exe $mode" ;;
            network|logs) cmd="$exe $mode summary" ;;
            notes)
                (umask 077; mkdir -p -- "$WS_ROOT/notes") || return 1
                printf -v note '%q' "$WS_ROOT/notes/$name.md"
                cmd="nano -- $note" ;;
            *) return 1 ;;
        esac
        positions+=("$i"); LAYOUT_DIR[$i]="${WS_DIRS[i]}"
        # A validated identifier, never the text of a command from a saved file.
        LAYOUT_CMD[$i]="export URB_DESK=$name${cmd:+ && $cmd}"
    done
    _layout_open_panes "${positions[@]}" || return 1
    _ws_remember "$name" || msg_warn "Could not remember the last workspace."
    return 0
}

_ws_action() {
    local action="$1" name="$2" dest="${3:-}" i
    _ws_load "$name" || return 1
    case "$action" in
        show|check)
            printf '%s (%s, favorite=%s)\n' "$name" "$WS_COUNT" "$WS_STAR"
            for i in "${!WS_MODES[@]}"; do
                printf '%d  %-8s  %s\n' "$((i+1))" "${WS_MODES[i]}" "${WS_DIRS[i]}"
            done
            if [[ "$action" == check ]]; then _ws_check "$name"; fi ;;
        open) _ws_open "$name" ;;
        favorite) WS_STAR=$((1-WS_STAR)); _ws_write "$name" edit ;;
        delete) confirm "Delete workspace '$name'? Keep folders and notes." || return 0
                _ws_write "$name" delete ;;
        duplicate) WS_STAR=0; _ws_write "$dest" new ;;
    esac
}

_ws_ask_name() {
    ui_prompt WS_INPUT "Name (letters, digits, - or _)" || return 1
    [[ -n "$WS_INPUT" ]] || return 1
    _ws_name "$WS_INPUT" || { msg_err "Invalid name. Example: Dev-1"; return 1; }
}

_ws_wizard() {
    local action="$1" name="$2" template dir i mode n choice
    local -a rows modes=('Shell|Normal terminal' 'GOD|Zsh with HUD' 'RED|Lab shell' 'BLUE|SOC shell'
        'Monitor|Live system resources' 'Network|Network summary' 'Logs|Login summary' 'Notes|Workspace notes in nano')
    if [[ "$action" == new ]]; then
        if [[ -z "$name" ]]; then _ws_ask_name || return 1; name="$WS_INPUT"; fi
        [[ ! -e "$WS_ROOT/$name.ws" ]] || { msg_err "Name already in use."; return 1; }
        ui_menu "NEW · $name" "Choose a template" \
            'General|GOD + shell' 'Development|GOD + shell + monitor' \
            'Laboratory|RED + shell + notes + monitor' 'SOC|BLUE + logs + network + monitor' \
            'System|Monitor + network + logs' 'Custom|1-9 panes' || return 0
        if (( UI_CHOICE == 5 )); then
            ui_prompt template "Number of panes (1-9)" 2 || return 0
            [[ "$template" == [1-9] ]] || { msg_err "Choose 1 to 9 panes."; return 2; }
        else
            template="${_WS_TEMPLATES[UI_CHOICE]}"
        fi
        ui_prompt dir "Starting folder for all panes" "$PWD" || return 0
        dir="$(_ws_folder "$dir")" || return 1
        _ws_template "$template" "$dir" || return 1
    else
        _ws_load "$name" || return 1
    fi
    while :; do
        n=${#WS_MODES[@]}
        rows=('Save & open|Open a new tab' 'Save only|Return without opening')
        for i in "${!WS_MODES[@]}"; do
            rows+=("Pane $((i+1)) · ${WS_MODES[i]}|${WS_DIRS[i]}")
        done
        (( n < 9 )) && rows+=('Add pane|Start with a shell')
        (( n > 1 )) && rows+=('Remove last|Drop the last pane from this draft')
        _ws_count
        ui_menu "$name · $WS_COUNT" 'Select a pane to edit · Esc cancels' "${rows[@]}" || return 0
        choice=$UI_CHOICE
        if (( choice < 2 )); then
            _ws_write "$name" "$action" || return 1
            if (( choice == 0 )); then _ws_open "$name" || return 1; fi
            return 0
        fi
        i=$((choice-2))
        if (( i < n )); then
            ui_menu "Pane $((i+1))" "Current: ${WS_MODES[i]}" "Keep mode|${WS_MODES[i]}" "${modes[@]}" || continue
            mode="${WS_MODES[i]}"
            (( UI_CHOICE > 0 )) && mode="${_WS_MODES[UI_CHOICE-1]}"
            ui_prompt dir "Folder for $mode" "${WS_DIRS[i]}" || continue
            dir="$(_ws_folder "$dir")" || { ui_pause; continue; }
            WS_MODES[i]="$mode"; WS_DIRS[i]="$dir"
        elif (( i == n && n < 9 )); then
            WS_MODES+=(shell); WS_DIRS+=("${WS_DIRS[0]}")
        else
            unset 'WS_MODES[n-1]' 'WS_DIRS[n-1]'
        fi
    done
}

# El selector mantiene Enter como apertura directa y permite actuar sobre la fila.
_ws_menu() {
    local sel=0 name action n
    local UI_MENU_HINT
    while :; do
        _ws_collect
        n=${#WS_NAMES[@]}
        (( sel < n )) || sel=0
        WS_ITEMS+=('New workspace|Choose a template or start from scratch')
        ui_resume
        while :; do
            ui_term_size
            UI_MENU_HINT="Enter open  I check  T productivity  Q back"
            [[ -n "$WS_LAST" ]] && UI_MENU_HINT+="  R reopen $WS_LAST"
            _ui_menu_draw WORKSPACES 'N new  E edit  C copy  F star  D delete' "$sel" "${WS_ITEMS[@]}"
            ui_read_menu_key 1
            case "$UI_KEY" in
                CLICK) sel=$UI_CLICK_INDEX; action=open; break ;;
                HOME|END|PAGE_UP|PAGE_DOWN) ui_page sel "$((n+1))" ;;
                UP|k|K) sel=$(((sel+n)%(n+1))) ;;
                DOWN|j|J) sel=$(((sel+1)%(n+1))) ;;
                ENTER|RIGHT|l) action=open; break ;;
                [1-9]) if (( UI_KEY <= n+1 )); then sel=$((UI_KEY-1)); action=open; break; fi ;;
                n|N) action=new; break ;;
                e|E) action=edit; break ;;
                c|C) action=duplicate; break ;;
                f|F) action=favorite; break ;;
                d|D) action=delete; break ;;
                t|T) action=productivity; break ;;
                i|I) action=show; break ;;
                r|R) if [[ -n "$WS_LAST" ]]; then action=reopen; break; fi ;;
                q|Q|ESC|LEFT|EOF|BACKSPACE) return 0 ;;
            esac
        done
        ui_suspend
        if [[ "$action" == reopen ]]; then
            _ws_action open "$WS_LAST" && return 0
            ui_pause; continue
        fi
        if (( sel == n )); then
            [[ "$action" == open || "$action" == new ]] || continue
            action=new
        fi
        name="${WS_NAMES[sel]:-}"
        case "$action" in
            new) _ws_wizard new "" || ui_pause ;;
            edit) _ws_wizard edit "$name" || ui_pause ;;
            duplicate) if _ws_ask_name; then _ws_action duplicate "$name" "$WS_INPUT" || ui_pause
                       else ui_pause; fi ;;
            open) _ws_action open "$name" && return 0; ui_pause ;;
            show) _ws_action check "$name"; ui_pause; continue ;;
            productivity)
                ui_screen_leave
                "$URB_HOME/bin/urb" productivity "$name"
                ui_screen_enter
                continue ;;
            favorite|delete) _ws_action "$action" "$name" || ui_pause ;;
        esac
        sel=0
    done
}

ws_main() {
    local action="${1:-menu}" name="${2:-}" dir item rc
    local WS_STAR WS_ORIGINAL WS_INPUT WS_COUNT
    local -a WS_MODES WS_DIRS WS_NAMES WS_ITEMS WS_STARS
    if (( $# >= 2 )) && ! _ws_name "$name"; then msg_err "Invalid workspace name."; return 2; fi
    case "$action:$#" in
        help:*|-h:*|--help:*) ws_help ;;
        last:1|reopen:1)
            _ws_last || { msg_err "No previous workspace. Open one from 'urb ws' first."; return 1; }
            if [[ "$action" == last ]]; then _ws_action show "$WS_LAST"
            else _ws_action open "$WS_LAST"; fi ;;
        list:1)
            _ws_collect
            for item in "${WS_ITEMS[@]}"; do printf '%s\n' "${item/|/  }"; done ;;
        new:3|new:4)
            dir="$(_ws_folder "${4-$PWD}")" || return 1
            _ws_template "${3,,}" "$dir" || return $?
            _ws_write "$name" new ;;
        duplicate:3)
            _ws_name "$3" || { msg_err "Invalid copy name."; return 2; }
            _ws_action duplicate "$name" "$3" ;;
        open:2|show:2|check:2|favorite:2|delete:2) _ws_action "$action" "$name" ;;
        menu:0|menu:1|new:1|new:2|edit:2)
            [[ -t 0 && -t 1 ]] || { msg_err "Interactive terminal required. Try 'urb ws list'."; return 1; }
            ui_install_traps
            ui_screen_enter
            ui_suspend
            if [[ "$action" == menu ]]; then _ws_menu; rc=$?
            else _ws_wizard "$action" "$name"; rc=$?; (( rc == 0 )) || ui_pause; fi
            ui_screen_leave
            ui_remove_traps
            return "$rc" ;;
        *) msg_err "Usage: see 'urb help ws'."; return 2 ;;
    esac
}
