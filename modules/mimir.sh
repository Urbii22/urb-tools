#!/usr/bin/env bash
# MÍMIR: buscador de lo que ya hiciste. Los datos los lleva lib/mimir.py; aquí
# solo están la orden y la pantalla. Ningún comando guardado se ejecuta.
[[ -n "${_URB_MIMIR_LOADED:-}" ]] && return 0
_URB_MIMIR_LOADED=1

mimir_help() {
    ui_wrap <<'EOF'
urb mimir [texto] — MÍMIR · Memoria (también: urb god recall, urb mim)

  Busca en los comandos que lanzaste dentro de GOD, RED o BLUE, en tus notas
  y en tus tareas. También encuentra hallazgos de RED y casos de BLUE, con las
  IP exactas; lo sensible solo sale estando dentro. Sin texto enseña lo más
  reciente. Dentro de GOD, RED o BLUE basta con: mimir [texto]

  mimir ffmpeg            Abre la pantalla con los resultados
  mimir --texto ffmpeg    Lista en texto, sin pantalla (-n N: cuántos, 50)
  mimir -- pausa          Busca una palabra que también es una orden

  mimir favorito M-12     Marca o desmarca un favorito
  mimir borra M-12        Borra un comando guardado
  mimir borra --todo      Vacía la memoria de comandos (pide confirmación)
  mimir pausa | reanuda   Deja de apuntar, o vuelve a hacerlo
  mimir estado            Si está apuntando, cuántos comandos hay y dónde
  mimir demo              Compruébalo con datos inventados

En pantalla: ↑↓ mover · Enter dejar escrito · i ir a la carpeta · f favorito
             x borrar · / buscar · ? ayuda · q salir

Enter nunca lanza el comando. No se apunta lo que empieza por un espacio ni lo
que parece llevar una clave. El filtro puede fallar: usa x para borrarlo.
Todo se queda en este equipo. Necesita python3.
EOF
}

_mim_py() {
    local py
    py="$(svc_python)" || { msg_err "MÍMIR necesita python3 (sudo apt install python3)."; return 127; }
    URB_LABS_ROOT="$(urb_labs_dir)" URB_BLUE_ROOT="$(cfg BLUE_DIR '~/urb-blue')" "$py" -B "$URB_HOME/lib/mimir.py" "$@"
}

_mim_load() {
    local out line
    local -a lines
    MIM_REF=() MIM_KIND=() MIM_FAV=() MIM_STATE=() MIM_TEXT=() MIM_PLACE=() MIM_WHEN=() MIM_INFO=()
    out="$(_mim_py rows --limit=300 --query="$MIM_QUERY" 2>&1)" || { MIM_NOTE="${out//[[:cntrl:]]/ }"; MIM_TOTAL=0; return 1; }
    mapfile -t lines <<<"$out"
    [[ -n "${lines[0]}" ]] && MIM_NOTE="${lines[0]}"
    MIM_TOTAL="${lines[1]}"
    local ref kind fav state text place when info
    for line in "${lines[@]:2}"; do
        IFS=$'\x1f' read -r ref kind fav state text place when info <<<"$line"
        MIM_REF+=("$ref"); MIM_KIND+=("$kind"); MIM_FAV+=("$fav"); MIM_STATE+=("$state")
        MIM_TEXT+=("$text"); MIM_PLACE+=("$place"); MIM_WHEN+=("$when"); MIM_INFO+=("$info")
    done
}

_mim_draw() {
    local n=${#MIM_REF[@]} w inner h visible first=0 i row line mark col textw placew=0 whenw=0 part count
    ui_buf_begin
    if (( UI_COLS < 40 || UI_ROWS < 10 )); then
        ui_at 1 1 "${T_WARN}Terminal pequeña (${UI_COLS}x${UI_ROWS}). Amplía o pulsa q.${C_RESET}"
        ui_flush; return 0
    fi
    w=$(( UI_COLS - 2 )); (( w > 120 )) && w=120
    inner=$(( w - 4 )); h=$(( UI_ROWS - 5 )); visible=$(( h - 2 ))
    (( w >= 60 )) && whenw=16
    (( w >= 76 )) && placew=$(( w / 5 ))
    textw=$(( inner - 14 - whenw - placew ))
    (( MIM_SEL >= visible )) && first=$(( MIM_SEL - visible + 1 ))
    count="${MIM_TOTAL} resultados"; (( MIM_TOTAL == 1 )) && count="1 resultado"
    (( MIM_TOTAL > n )) && count="${n} de ${MIM_TOTAL}: concreta la búsqueda"
    ui_head 1 2 "$w" "${G_DIAM} URB ${G_ARROW} MÍMIR ${G_SEP} Memoria" "MÍMISBRUNNR"
    ui_box 2 2 "$w" "$h" "${MIM_QUERY:-Lo más reciente} ${G_SEP} ${count}"
    if (( n == 0 )); then
        ui_fit line "Sin resultados. Pulsa / para buscar otra cosa." "$inner"
        ui_at 4 4 "${T_DIM}${line}${C_RESET}"
    fi
    count=$(( n - first < visible ? n - first : visible ))
    ui_mouse_region 3 4 "$inner" "$count" "$first"
    for (( i = first; i < first + count; i++ )); do
        row=$(( 3 + i - first ))
        case "${MIM_STATE[i]}" in
            ok) mark="$G_OK" col="$T_OK" ;;
            mal) mark="$G_BAD" col="$T_BAD" ;;
            int) mark="-" col="$T_WARN" ;;
            *) mark=" " col="$T_DIM" ;;
        esac
        line=" "; [[ "${MIM_FAV[i]}" == 1 ]] && line="*"
        ui_fit part "${MIM_KIND[i]}" 9; line+=" $part"
        ui_fit part "${MIM_TEXT[i]}" "$textw"; line+="$part "
        if (( placew )); then ui_fit part "${MIM_PLACE[i]}" $(( placew - 1 )); line+="$part "; fi
        if (( whenw )); then ui_fit part "${MIM_WHEN[i]}" $(( whenw - 1 )); line+="$part "; fi
        if (( i == MIM_SEL )); then ui_at "$row" 4 "${T_SEL}${mark}${line}${C_RESET}"
        else ui_at "$row" 4 "${col}${mark}${C_RESET}${T_VALUE}${line}${C_RESET}"; fi
    done
    # Detalle de lo seleccionado: el texto entero, hasta donde quepa
    if (( n )); then
        ui_fit line "${MIM_TEXT[MIM_SEL]}" "$w"
        ui_at $(( UI_ROWS - 2 )) 2 "${T_ACCENT}${line}${C_RESET}"
        ui_fit line "${MIM_REF[MIM_SEL]%%:*} ${G_SEP} ${MIM_PLACE[MIM_SEL]} ${G_SEP} ${MIM_WHEN[MIM_SEL]} ${G_SEP} ${MIM_INFO[MIM_SEL]}" "$w"
        ui_at $(( UI_ROWS - 1 )) 2 "${T_DIM}${line}${C_RESET}"
    fi
    if [[ -n "$MIM_NOTE" ]]; then
        ui_note "$UI_ROWS" "$MIM_NOTE" "$w"
    else
        ui_fit line "Enter dejar escrito  i ir a la carpeta  f favorito  x borrar  / buscar  ? ayuda  q salir" "$w"
        (( w < 88 )) && ui_fit line "Enter escribir  i carpeta  f favorito  x borrar  / buscar  ? ayuda  q salir" "$w"
        ui_at "$UI_ROWS" 2 "${T_DIM}${line}${C_RESET}"
    fi
    ui_flush
}

# Entrega lo elegido a la Zsh de URB. 0 = cerrar la pantalla.
_mim_deliver() {
    local action="$1" ref="$2" value tmp
    local -a opt=()
    [[ "$action" == cd ]] && opt=(--folder)
    # El punto final conserva los saltos de línea que $(...) recortaría
    value="$(_mim_py take "$ref" "${opt[@]}" 2>&1 && printf .)" || { MIM_NOTE="${value//[[:cntrl:]]/ }"; return 1; }
    value="${value%.}"
    if [[ "$action" == cd && ! -d "$value" ]]; then MIM_NOTE="Esa carpeta ya no existe."; return 1; fi
    tool_deliver "$action" "$value" && return 0
    # Fuera de la Zsh de URB nadie puede escribirlo por ti: se enseña y se copia
    ui_suspend
    printf '%s\n\n' "${value//[^[:print:][:space:]]/?}"
    if tmp="$(mktemp)"; then
        printf '%s' "$value" >"$tmp"
        if _prod_copy "$tmp" 2>/dev/null; then msg_ok "Copiado al portapapeles."; fi
        rm -f -- "$tmp"
    fi
    msg_dim "Para que quede escrito, usa 'mimir' en la terminal de GOD, RED o BLUE."
    ui_pause "Pulsa una tecla para volver"
    ui_resume
    return 1
}

_mim_show() {
    local out rc
    out="$(_mim_py show "$1" 2>&1)"; rc=$?
    if (( rc )); then MIM_NOTE="${out//[[:cntrl:]]/ }"; return; fi
    ui_suspend; ui_read <<<"$out"; ui_resume
}

_mim_screen() {
    local MIM_QUERY="$1" MIM_NOTE="" MIM_TOTAL=0 MIM_SEL=0 n out ref
    local -a MIM_REF MIM_KIND MIM_FAV MIM_STATE MIM_TEXT MIM_PLACE MIM_WHEN MIM_INFO
    svc_python >/dev/null || { _mim_py; return 127; }
    ui_install_traps
    ui_screen_enter
    _mim_load
    while :; do
        n=${#MIM_REF[@]}
        (( MIM_SEL >= n )) && MIM_SEL=$(( n ? n - 1 : 0 ))
        ui_term_size
        _mim_draw
        ui_read_menu_key 1
        [[ "$UI_KEY" == TIMEOUT || "$UI_KEY" == OTHER ]] && continue
        MIM_NOTE=""
        case "$UI_KEY" in
            q|Q|ESC|EOF) break ;;
            /)  ui_suspend
                if ui_prompt out "Buscar" "" "$MIM_QUERY"; then MIM_QUERY="${out//[[:cntrl:]]/}"; MIM_SEL=0; fi
                ui_resume; _mim_load; continue ;;
            '?') ui_suspend; mimir_help | ui_read; ui_resume; continue ;;
        esac
        (( n )) || continue
        [[ "$UI_KEY" == CLICK ]] && { MIM_SEL=$UI_CLICK_INDEX; continue; }
        ref="${MIM_REF[MIM_SEL]}"
        case "$UI_KEY" in
            UP|k|K)   MIM_SEL=$(( (MIM_SEL - 1 + n) % n )) ;;
            DOWN|j|J) MIM_SEL=$(( (MIM_SEL + 1) % n )) ;;
            HOME|END|PAGE_UP|PAGE_DOWN) ui_page MIM_SEL "$n" ;;
            ENTER)
                if [[ "$ref" == M-* ]]; then _mim_deliver cmd "$ref" && break
                else _mim_show "$ref"; fi ;;
            i|I|f|F|x|X)
                if [[ "$ref" != M-* ]]; then
                    MIM_NOTE="Eso vale para comandos. Lo demás se cambia en su sitio: PRODUCTIVITY, RED o BLUE."
                    continue
                fi
                case "$UI_KEY" in
                    i|I) _mim_deliver cd "$ref" && break ;;
                    f|F) out="$(_mim_py favorite "$ref" 2>&1)"; _mim_load; MIM_NOTE="${MIM_NOTE:-$out}"
                         # El favorito cambia de sitio: la selección lo sigue
                         for n in "${!MIM_REF[@]}"; do [[ "${MIM_REF[n]}" == "$ref" ]] && MIM_SEL=$n; done ;;
                    x|X) ui_suspend
                         printf '%s\n\n' "${MIM_TEXT[MIM_SEL]}"
                         out=""
                         if confirm "¿Borrar este comando de la memoria?"; then out="$(_mim_py delete "$ref" 2>&1)"; fi
                         ui_resume; _mim_load; MIM_NOTE="${MIM_NOTE:-$out}" ;;
                esac ;;
        esac
    done
    ui_screen_leave
    ui_remove_traps
    return 0
}

mimir_main() {
    ui_tool god '≋'      # el pozo
    local text=0 limit=50
    case "${1:-}" in
        -h|--help|help|ayuda) mimir_help; return 0 ;;
        # Sola o con opciones; para buscar la palabra: mimir -- demo
        demo) if (( $# == 1 )) || [[ "$2" == -* ]]; then shift; demo_main mimir "$@"; return $?; fi ;;
        pausa|pause|reanuda|resume|estado|status)
            (( $# == 1 )) || { msg_err "'$1' no lleva más texto. Para buscarlo: mimir -- $*"; return 2; }
            case "$1" in pausa|pause) _mim_py pause ;; reanuda|resume) _mim_py resume ;; *) _mim_py status ;; esac
            return $? ;;
        favorito|favorite|borra|delete)
            (( $# == 2 )) || { msg_err "Uso: mimir $1 M-12"; return 2; }
            if [[ "$1" == fav* ]]; then _mim_py favorite "$2"; return $?; fi
            if [[ "$2" == --todo || "$2" == --all ]]; then
                confirm "¿Borrar todos los comandos guardados, también los favoritos? No se puede deshacer." || {
                    msg_info "No se ha borrado nada."; return 1; }
                _mim_py wipe; return $?
            fi
            _mim_py delete "$2"; return $? ;;
    esac
    while (( $# )); do
        case "$1" in
            -t|--texto|--text) text=1; shift ;;
            -n) [[ "${2:-}" =~ ^[1-9][0-9]{0,5}$ ]] || { msg_err "-n necesita un número"; return 2; }
                limit="$2" text=1; shift 2 ;;
            --) shift; break ;;
            -*) msg_err "Opción desconocida: $1 (para buscarla: mimir -- $1)"; return 2 ;;
            *) break ;;
        esac
    done
    if (( text )) || [[ ! -t 0 || ! -t 1 ]]; then _mim_py list --limit="$limit" --query="$*"
    else _mim_screen "$*"; fi
}
