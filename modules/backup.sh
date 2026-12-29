#!/usr/bin/env bash

backup_help() {
    cat <<'EOF'
urb backup create [FILE.zip]  Save a private ZIP, by default in the URB data folder
urb backup list               List local archives (newest name first)
urb backup show FILE.zip      Check all entries and preview missing files
urb backup restore FILE.zip   Confirm and add only missing files

Includes workspaces, notes, tasks, snippets, palette history, favorites and theme.
Excludes shell commands from layout files, urb.conf, labs, scans and BLUE cases.
Backups are not encrypted. Restore only your own trusted ZIP files.
EOF
}

_backup_run() {
    has_cmd python3 || { msg_err "Personal backups need Python 3."; return 1; }
    python3 -I "$URB_HOME/lib/personal_backup.py" "$URB_DATA_DIR" "$URB_CONFIG_DIR" "$@"
}

backup_main() {
    case "${1:-}:$#" in
        :0|help:1|--help:1|-h:1) backup_help ;;
        list:1|create:1|create:2|show:2) _backup_run "$@" ;;
        restore:2)
            _backup_run show "$2" || return 1
            confirm "Restore missing files from this trusted backup?" || return 0
            _backup_run restore "$2" ;;
        *) backup_help >&2; return 2 ;;
    esac
}

backup_menu() {
    local file name
    local -a paths items
    while :; do
        items=('Create backup|Private ZIP · not encrypted' 'What is saved?|Coverage and commands')
        paths=()
        while IFS= read -r file; do
            name="${file##*/}"
            [[ "$name" =~ ^urb-[0-9]{8}-[0-9]{6}-[0-9]{6}\.zip$ ]] || continue
            paths+=("$file")
            items+=("${name:4:4}-${name:8:2}-${name:10:2}  ${name:13:2}:${name:15:2}:${name:17:2}|Preview or restore")
        done < <(_backup_run list)
        ui_menu "PERSONAL BACKUPS" "Restore adds missing files only" "${items[@]}" || return 0
        case "$UI_CHOICE" in
            0) backup_main create ;;
            1) backup_help ;;
            *) backup_main restore "${paths[UI_CHOICE-2]}" ;;
        esac
        ui_pause
    done
}
