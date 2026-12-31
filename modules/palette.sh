#!/usr/bin/env bash
# Catálogo cerrado. El estado guarda identificadores, nunca órdenes de shell.
palette_help() {
    cat <<'EOF'
urb palette [text]   Search actions (dashboard P). Try: urb palette cpu
  Type to filter in English or Spanish. Enter shows the command before running.
  Backspace edits the filter. Esc clears it or returns to the previous screen.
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
    'doctorlab|Lab check|doctor lab|todo listo laboratorio objetivo captura'
    'demo|Try the new tools|demo|probar demostracion comprobar herramientas nuevas'
    'keys|Shortcuts|manual atajos|teclado teclas'
    'examples|Examples|manual examples|ejemplos ayuda'
    'layout|Layout guide|help layout|paneles ventanas'
    'blue|BLUE guide|help blue|soc ayuda'
    'red|RED guide|help red|laboratorio ayuda'
    'help|All commands|help|comandos ayuda'
    'workspaces|Workspaces|ws|paneles espacios plantillas'
    'productivity|Productivity|productivity|notes notas tasks tareas snippets fragmentos'
    'tasks|All tasks|tasks menu|pendientes tareas lista completar'
    'quicktask|New task|tasks add|añadir tarea apuntar nueva'
    'themes|Themes|theme list|temas colores'
    'style|Style|theme style|estilo mitico sobrio adornos grecia roma nordico'
    'update|Check updates|update check|actualizaciones actualizar'
    'about|About URB|about|version rama copia instalacion instalación ruta git'
    'backups|Personal backups|backup list|copias respaldo restaurar archivos'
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
    ids=(); items=(); commands=(); search_text=()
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
    if [[ -n "$WS_LAST" ]]; then
        catalog+=("reopen|Reopen $WS_LAST|ws reopen|último ultimo reconstruir workspace")
    fi
    names_load
    for key in "${!NAME_IDS[@]}"; do
        id="${NAME_IDS[key]}"
        catalog+=("$id|${NAME_LABELS[key]}|$id|${NAME_WORDS[key]} ${NAME_ROLES[key]} ${NAME_DESCS[key]}")
    done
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
        search_text+=("${row,,}")
    done
}

# The catalog is built once. Typing never reopens files or executes a command.
_palette_pick() {
    local sel=0 n i match editing=0 redraw=1
    local -a shown positions
    local UI_MENU_HINT="Type to search  ${G_UP}${G_DOWN} move  Enter select  Esc back"
    if [[ "$(cfg MENU_ENGINE builtin)" == fzf ]] && has_cmd fzf; then
        ui_menu PALETTE '* favorites   + recent' 'Search|Type a word or clear filter' "${items[@]}"
        return $?
    fi
    ui_resume
    while :; do
        if (( redraw )); then
            match="${query,,}"
            shown=("Search|${query:-Type here to filter actions}")
            positions=(0)
            for i in "${!ids[@]}"; do
                [[ "${search_text[i]}" == *"$match"* ]] || continue
                shown+=("${items[i]}"); positions+=("$((i+1))")
            done
            n=${#shown[@]}
            sel=0
            if (( n == 1 )); then shown[0]="No matches|Backspace to edit, Esc to clear"
            elif [[ -n "$query" ]]; then sel=1; fi
            redraw=0; UI_NEED_CLEAR=1
        fi
        ui_term_size
        _ui_menu_draw PALETTE "$((n-1)) matches   * favorite   + recent" "$sel" "${shown[@]}"
        ui_read_menu_key 1
        case "$UI_KEY" in
            CLICK) if (( n > 1 )); then UI_CHOICE=${positions[UI_CLICK_INDEX]}; return 0; fi ;;
            HOME|END|PAGE_UP|PAGE_DOWN) ui_page sel "$n" ;;
            UP) sel=$(((sel+n-1)%n)) ;;
            DOWN) sel=$(((sel+1)%n)) ;;
            ENTER|RIGHT)
                (( n > 1 )) || continue
                UI_CHOICE=${positions[sel]}; return 0 ;;
            ESC|LEFT|EOF) return 1 ;;
            BACKSPACE|$'\025')
                if [[ "$UI_KEY" == BACKSPACE ]]; then query="${query%?}"; else query=""; fi
                editing=1; redraw=1 ;;
            [[:print:]])
                if (( ! editing )); then
                    case "$UI_KEY" in
                        q|Q) return 1 ;;
                        /) editing=1; query=""; redraw=1; continue ;;
                        [1-9]) if (( UI_KEY <= n )); then UI_CHOICE=${positions[UI_KEY-1]}; return 0; fi ;;
                    esac
                fi
                (( ${#query} < 80 )) || continue
                query+="$UI_KEY"; editing=1; redraw=1 ;;
        esac
    done
}

palette_main() {
    local favorites="$URB_DATA_DIR/palette/favorites" recent="$URB_DATA_DIR/palette/recent"
    local query="$*" selected cmd toggle index item mode
    local -a ids items commands args search_text
    case "${1:-}" in -h|--help) palette_help; return ;; esac
    if [[ ! -t 0 || ! -t 1 ]]; then
        _palette_rows "$query"
        for item in "${items[@]}"; do printf '%s\n' "${item/|/  }"; done
        return 0
    fi
    # Solo las herramientas pueden entregar un comando a la Zsh de URB
    local pick="${URB_PICK_OUT:-}" rc
    unset URB_PICK_OUT
    ui_install_traps
    ui_screen_enter
    query="${query//[[:cntrl:]]/}"
    while :; do
        ui_suspend
        if [[ "$(cfg MENU_ENGINE builtin)" == fzf ]] && has_cmd fzf; then _palette_rows "$query"
        else _palette_rows ""; fi
        if (( ! ${#ids[@]} )); then
            msg_warn "No matches. Showing all actions."
            ui_pause
            query=""
            continue
        fi
        _palette_pick || {
            if [[ -n "$query" ]]; then query=""; continue; fi
            break
        }
        ui_suspend
        if (( UI_CHOICE == 0 )); then
            ui_prompt query "Search (cpu, red, atajos)" || query=""
            query="${query//[[:cntrl:]]/}"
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
            _palette_save "$favorites" "$selected" "$(( ${#_PALETTE[@]} + ${#NAME_IDS[@]} ))" "$mode" || { msg_warn "Cannot save favorites"; ui_pause; }
            continue
        fi
        read -r -a args <<< "$cmd"
        if [[ " ${NAME_IDS[*]} " == *" $selected "* ]]; then
            ui_screen_leave
            URB_PICK_OUT="$pick" "${URB_HOME}/bin/urb" "${args[@]}"; rc=$?
            # Ha dejado un comando elegido: se vuelve a la terminal para verlo
            [[ -n "$pick" && -s "$pick" ]] && break
            # ODÍN y los errores escriben en la terminal: que dé tiempo a leerlos
            if (( rc )) || [[ "$selected" == odin ]]; then ui_pause; fi
            ui_screen_enter
            continue
        fi
        if [[ "$selected" == workspaces || "$selected" == productivity || "$selected" == tasks ]]; then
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
