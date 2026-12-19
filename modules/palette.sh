#!/usr/bin/env bash
# Catálogo cerrado. El estado guarda identificadores, nunca órdenes de shell.
palette_help() {
    cat <<'EOF'
urb palette [text]   Search actions (dashboard P). Try: urb palette cpu
  Search in English or Spanish. Select an action to run it or toggle a favorite.
  * favorite    + recent (last five successful actions)    q back
  Without a terminal, print matching commands only.
EOF
}

# ID | etiqueta | argumentos fijos | palabras de búsqueda
_PALETTE=(
    'monitor|System snapshot|monitor --once|cpu ram disk memoria disco sistema'
    'network|Network overview|network summary|red ip vpn dns'
    'interfaces|Interfaces|network interfaces|red ip mac'
    'routes|Routes|network routes|red rutas gateway'
    'connections|Connections|network connections|red conexiones puertos'
    'logs|Login summary|logs summary|accesos autenticación registros'
    'errors|System errors|logs errors|errores sistema registros'
    'sessions|Sessions|sessions list|sesiones tmux'
    'doctor|Diagnostics|doctor|diagnóstico dependencias'
    'keys|Shortcuts|manual atajos|teclado teclas'
    'examples|Examples|manual examples|ejemplos ayuda'
    'layout|Layout guide|help layout|paneles ventanas'
    'blue|BLUE guide|help blue|soc ayuda'
    'red|RED guide|help red|laboratorio ayuda'
    'help|All commands|help|comandos ayuda'
    'workspaces|Workspaces|ws|paneles espacios plantillas'
    'productivity|Productivity|productivity|notes notas tasks tareas snippets fragmentos'
    'themes|Themes|theme list|temas colores'
    'update|Check updates|update check|actualizaciones actualizar'
)

_palette_save() (
    local file="$1" id="$2" limit="$3" mode="${4:-add}" tmp old
    umask 077
    mkdir -p -- "${file%/*}" || return 1
    tmp=$(mktemp -- "$file.XXXXXX") || return 1
    trap 'rm -f -- "$tmp"' EXIT
    {
        if [[ "$mode" == add ]]; then
            printf '%s\n' "$id" || return 1
            limit=$(( limit - 1 ))
        fi
        if [[ -f "$file" ]]; then
            while IFS= read -r old; do
                (( limit > 0 )) || break
                [[ "$old" != "$id" ]] && _palette_id "$old" || continue
                printf '%s\n' "$old" || return 1
                limit=$(( limit - 1 ))
            done < "$file"
        fi
    } > "$tmp" && mv -fT -- "$tmp" "$file"
)

_palette_id() {
    [[ "$1" =~ ^[a-z]+$ ]] || { [[ "$1" == ws-* ]] && _ws_name "${1#ws-}"; }
}

_palette_rows() {
    local query="${1,,}" row id label cmd key mark
    local -a order=() catalog=("${_PALETTE[@]}") WS_NAMES WS_ITEMS WS_STARS
    local -A seen=() stars=() last=() by_id=()
    ids=(); items=(); commands=()
    if [[ -f "$favorites" ]]; then
        while IFS= read -r key; do
            [[ "$key" =~ ^[a-z]+$ ]] || continue
            stars[$key]=1; order+=("$key")
        done < "$favorites"
    fi
    if [[ -f "$recent" ]]; then
        while IFS= read -r key; do
            _palette_id "$key" || continue
            last[$key]=1; order+=("$key")
        done < "$recent"
    fi
    _ws_collect
    for key in "${WS_NAMES[@]}"; do
        catalog+=("ws-$key|$key|ws open $key|workspace espacio")
    done
    for key in "${WS_STARS[@]}"; do stars[ws-$key]=1; done
    order=("${WS_STARS[@]/#/ws-}" "${order[@]}")
    for row in "${catalog[@]}"; do
        id="${row%%|*}"; by_id[$id]="$row"; order+=("$id")
    done
    for key in "${order[@]}"; do
        [[ -z "${seen[$key]:-}" ]] || continue
        seen[$key]=1
        row="${by_id[$key]:-}"
        [[ -n "$row" && "${row,,}" == *"$query"* ]] || continue
        IFS='|' read -r id label cmd _ <<< "$row"
        mark=' '
        [[ -n "${last[$id]:-}" ]] && mark='+'
        [[ -n "${stars[$id]:-}" ]] && mark='*'
        ids+=("$id"); items+=("$mark $label|urb $cmd"); commands+=("$cmd")
    done
}

palette_main() {
    local favorites="$URB_DATA_DIR/palette/favorites" recent="$URB_DATA_DIR/palette/recent"
    local query="$*" selected cmd toggle index item mode
    local -a ids items commands args
    case "${1:-}" in -h|--help) palette_help; return ;; esac
    if [[ ! -t 0 || ! -t 1 ]]; then
        _palette_rows "$query"
        for item in "${items[@]}"; do printf '%s\n' "${item/|/  }"; done
        return 0
    fi
    ui_install_traps
    ui_screen_enter
    while :; do
        ui_suspend
        _palette_rows "$query"
        if (( ! ${#ids[@]} )); then
            msg_warn "No matches. Showing all actions."
            ui_pause
            query=""
            continue
        fi
        ui_menu PALETTE '* favorites   + recent' 'Search|Type a word or clear filter' "${items[@]}" || {
            if [[ -n "$query" ]]; then query=""; continue; fi
            break
        }
        ui_suspend
        if (( UI_CHOICE == 0 )); then
            ui_prompt query "Search (cpu, red, atajos)" || query=""
            continue
        fi
        index=$(( UI_CHOICE - 1 ))
        selected="${ids[index]}"
        cmd="${commands[index]}"
        toggle="Add favorite"; mode=add
        if [[ "${items[index]}" == '*'* ]]; then toggle="Remove favorite"; mode=remove; fi
        local -a actions=("Run|urb $cmd" "$toggle|${selected#ws-}")
        [[ "$selected" == ws-* ]] && actions+=("Edit workspace|urb ws edit ${selected#ws-}" "Productivity|Notes, tasks and snippets")
        ui_menu PALETTE "urb $cmd" "${actions[@]}" || continue
        ui_suspend
        if [[ "$selected" == ws-* && "$UI_CHOICE" != 0 ]]; then
            if (( UI_CHOICE == 1 )); then
                "${URB_HOME}/bin/urb" ws favorite "${selected#ws-}" || ui_pause
            else
                ui_screen_leave
                if (( UI_CHOICE == 2 )); then "${URB_HOME}/bin/urb" ws edit "${selected#ws-}"
                else "${URB_HOME}/bin/urb" productivity "${selected#ws-}"; fi
                ui_screen_enter
            fi
            continue
        fi
        if (( UI_CHOICE == 1 )); then
            _palette_save "$favorites" "$selected" "${#_PALETTE[@]}" "$mode" || { msg_warn "Cannot save favorites"; ui_pause; }
            continue
        fi
        read -r -a args <<< "$cmd"
        if [[ "$selected" == workspaces || "$selected" == productivity ]]; then
            ui_screen_leave
            "${URB_HOME}/bin/urb" "${args[@]}"
            ui_screen_enter
            continue
        fi
        if "${URB_HOME}/bin/urb" "${args[@]}"; then
            _palette_save "$recent" "$selected" 5 || msg_warn "Cannot save recent actions"
        fi
        ui_pause
    done
    ui_screen_leave
    ui_remove_traps
}
