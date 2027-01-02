#!/usr/bin/env bash
# ARIADNA: el mapa de una auditoría. Los datos los lleva lib/ariadna.py; aquí
# están la orden y la pantalla. No ataca ni lanza nada contra el objetivo.
[[ -n "${_URB_ARIADNA_LOADED:-}" ]] && return 0
_URB_ARIADNA_LOADED=1

ariadna_help() {
    ui_wrap <<'EOF'
urb ariadna — ARIADNA · Campaña (también: urb red campaign, urb ari)

  El mapa de tu auditoría: equipos y puertos de nmap, páginas de recon web,
  hallazgos y lo que apuntas a mano. Usa el laboratorio activo. No ataca nada.

  ariadna                      Abre el mapa
  ariadna F-003                Va al paso que dio ese hallazgo (o 80, 80/login, P-002)
  ariadna --texto [--todo]     El mapa en texto (--todo: también lo descartado)
  ariadna caminos              Lo que queda por probar, lo último primero
  ariadna rastro               Qué pasos dejaron rastro en JANO y cuáles vio VULCANO

  ariadna paso "texto" [--en 80] [--resultado funciona|falla|pendiente]
          [--nota "…"] [--hallazgo F-003] [--acceso "admin"]
  ariadna resultado 80/login funciona|falla|pendiente ["nota"]
          [--acceso "admin"]
  ariadna descarta 22 "motivo"     Quita un camino y guarda por qué
  ariadna recupera 22              Lo devuelve al mapa

  ariadna alcance              Qué está permitido, quién autoriza y hasta cuándo
  ariadna alcance --permitir "10.0.0.0/24, app.local" --autoriza "…"
          --hasta 2027-01-31
  ariadna exporta [--output f.md]  Guarda el mapa en Markdown
  ariadna demo                 Compruébala con datos inventados

En pantalla: ↑↓ mover · ←→ plegar · Enter ver y apuntar · n paso · x descartar
             c solo caminos · t todo · r rastro · v visto · a alcance · e exportar
             q salir

● funcionó o visto   ○ no funcionó   ◌ sin probar
Si apuntas un acceso nuevo, vuelve a proponer lo que falló antes en ese equipo.
Lo que está fuera del alcance se ve, pero no se puede tocar. Necesita python3.
EOF
}

_ari_py() {
    local py command="$1"; shift
    py="$(svc_python)" || { msg_err "ARIADNA necesita python3 (sudo apt install python3)."; return 127; }
    URB_LABS_ROOT="$(urb_labs_dir)" URB_BLUE_ROOT="$(cfg BLUE_DIR '~/urb-blue')" "$py" -B "$URB_HOME/lib/ariadna.py" "$command" "$LAB_ROOT" "$@"
}

# Pone al día el inventario de nmap. En un subproceso: el bloqueo del
# laboratorio usa sus propios traps y quitaría los de la pantalla.
_ari_refresh() { ( svc_refresh "$LAB_ROOT" >/dev/null 2>&1 || { printf '%s' "$SVC_ERR"; exit 1; } ); }

# Cambia al terminar un escaneo o al tocar hallazgos o el mapa desde otro panel
_ari_stamp() {
    stat -c '%n %Y %s' -- "$LAB_ROOT/scans/.index" "$LAB_ROOT/scans/web" "$LAB_ROOT/findings" \
        "$LAB_ROOT/ariadna/campaign.json" "$LAB_ROOT/.urb-lab" 2>/dev/null
}

_ari_load() {
    local out line i keep="${ARI_ID[ARI_SEL]:-}" fresh
    local -a lines opt=()
    urb_is_utf8 || opt+=(--ascii)
    (( ARI_PATHS )) && opt+=(--paths)
    (( ARI_ALL )) && opt+=(--all)
    (( ARI_TRACE )) && opt+=(--trace)
    for i in "${!ARI_TOGGLE[@]}"; do opt+=("--toggle=$i"); done
    fresh="$(_ari_refresh)" || ARI_NOTE="$fresh"
    ARI_STAMP="$(_ari_stamp)"
    ARI_ID=() ARI_KIND=() ARI_COLOR=() ARI_PREFIX=() ARI_MARK=() ARI_LABEL=() ARI_DESC=() ARI_FROM=() ARI_FOLD=()
    out="$(_ari_py rows "${opt[@]}" 2>&1)" || { ARI_NOTE="${out//[[:cntrl:]]/ }"; ARI_HEAD="error"; return 1; }
    mapfile -t lines <<<"$out"
    ARI_HEAD="${lines[0]}" ARI_WARN="${lines[1]:-}"
    local id kind color prefix mark label desc from fold
    for line in "${lines[@]:2}"; do
        IFS=$'\x1f' read -r id kind color prefix mark label desc from fold <<<"$line"
        [[ -n "$id" ]] || continue
        # La selección sigue al mismo nodo aunque cambie de fila
        [[ "$id" == "$keep" ]] && ARI_SEL=${#ARI_ID[@]}
        ARI_ID+=("$id"); ARI_KIND+=("$kind"); ARI_COLOR+=("$color"); ARI_PREFIX+=("$prefix"); ARI_MARK+=("$mark")
        ARI_LABEL+=("$label"); ARI_DESC+=("$desc"); ARI_FROM+=("$from"); ARI_FOLD+=("$fold")
    done
}

_ari_draw() {
    local n=${#ARI_ID[@]} w inner h visible first=0 i row line part count fromw=0 textw col
    ui_buf_begin
    if (( UI_COLS < 40 || UI_ROWS < 10 )); then
        ui_at 1 1 "${T_WARN}Terminal pequeña (${UI_COLS}x${UI_ROWS}). Amplía o pulsa q.${C_RESET}"
        ui_flush; return 0
    fi
    w=$(( UI_COLS - 2 )); (( w > 140 )) && w=140
    inner=$(( w - 4 )); h=$(( UI_ROWS - 5 )); visible=$(( h - 2 ))
    (( w >= 70 )) && fromw=19
    textw=$(( inner - fromw ))
    (( ARI_SEL >= visible )) && first=$(( ARI_SEL - visible + 1 ))
    ui_head 1 2 "$w" "${G_DIAM} URB ${G_ARROW} ARIADNA ${G_SEP} ${ARI_LAB} ${G_SEP} ${ARI_HEAD}" "ΑΡΙΑΔΝΗ"
    part="Mapa"; (( ARI_TRACE )) && part="Mapa con el rastro en BLUE"; (( ARI_PATHS )) && part="Caminos abiertos"; (( ARI_ALL && !ARI_PATHS )) && part="Mapa con lo descartado"
    ui_box 2 2 "$w" "$h" "$part"
    if (( n == 0 )); then
        line="El mapa está vacío. Sal y lanza: urb red recon initial"
        (( ARI_PATHS )) && line="No queda ningún camino abierto. Pulsa c para ver el mapa."
        ui_fit line "$line" "$inner"
        ui_at 4 4 "${T_DIM}${line}${C_RESET}"
    fi
    count=$(( n - first < visible ? n - first : visible ))
    ui_mouse_region 3 4 "$inner" "$count" "$first"
    for (( i = first; i < first + count; i++ )); do
        row=$(( 3 + i - first ))
        case "${ARI_COLOR[i]}" in ok) col="$T_OK" ;; no) col="$T_BAD" ;; open) col="$T_WARN" ;; *) col="$T_DIM" ;; esac
        line="${ARI_LABEL[i]}"
        [[ "${ARI_KIND[i]}" == step ]] && line="${ARI_ID[i]} ${line}"
        [[ -n "${ARI_DESC[i]}" ]] && line+="  ${ARI_DESC[i]}"
        ui_fit line "$line" $(( textw - ${#ARI_PREFIX[i]} - 2 ))
        part=""; (( fromw )) && { ui_fit part "${ARI_FROM[i]}" $(( fromw - 1 )); part=" $part"; }
        if (( i == ARI_SEL )); then ui_at "$row" 4 "${T_SEL}${ARI_PREFIX[i]}${ARI_MARK[i]} ${line}${part}${C_RESET}"
        elif [[ "${ARI_COLOR[i]}" == dim ]]; then
            ui_at "$row" 4 "${T_DIM}${ARI_PREFIX[i]}${ARI_MARK[i]} ${line}${part}${C_RESET}"
        else
            ui_at "$row" 4 "${T_DIM}${ARI_PREFIX[i]}${C_RESET}${col}${ARI_MARK[i]}${C_RESET} ${T_VALUE}${line}${C_RESET}${T_DIM}${part}${C_RESET}"
        fi
    done
    if (( n )); then
        ui_fit line "${ARI_LABEL[ARI_SEL]}  ${ARI_DESC[ARI_SEL]}" "$w"
        ui_at $(( UI_ROWS - 2 )) 2 "${T_ACCENT}${line}${C_RESET}"
    fi
    if [[ -n "$ARI_NOTE" ]]; then ui_note $(( UI_ROWS - 1 )) "$ARI_NOTE" "$w"
    elif [[ -n "$ARI_WARN" ]]; then ui_note $(( UI_ROWS - 1 )) "$ARI_WARN" "$w"
    else ui_fit line "" "$w"; ui_at $(( UI_ROWS - 1 )) 2 "$line"; fi
    line="Enter ver y apuntar  n paso  x descartar  c caminos  r rastro  ? ayuda  q salir"
    (( w >= 110 )) && line="↑↓ mover  ←→ plegar  Enter ver y apuntar  n paso  x descartar  c caminos  t todo  r rastro  v visto  ? ayuda  q salir"
    ui_fit line "$line" "$w"
    ui_at "$UI_ROWS" 2 "${T_DIM}${line}${C_RESET}"
    ui_flush
}

# Ejecuta una orden del mapa y deja su respuesta en la línea de avisos
_ari_do() {
    local out rc
    out="$(_ari_py "$@" 2>&1)"; rc=$?
    ARI_NOTE="${out//[[:cntrl:]]/ }"
    ARI_NOTE="${ARI_NOTE//"$HOME/"/\~/}"
    return "$rc"
}

# Pregunta el resultado → ARI_RESULT ARI_ACCESS. 1 = cancelado.
_ari_ask_result() {
    ARI_RESULT="" ARI_ACCESS=""
    printf '\n  %s1%s funcionó   %s2%s no funcionó   %s3%s sin probar   %sEsc cancelar%s ' \
        "$T_KEY" "$C_RESET" "$T_KEY" "$C_RESET" "$T_KEY" "$C_RESET" "$T_DIM" "$C_RESET"
    while :; do
        ui_read_key
        case "$UI_KEY" in
            1) ARI_RESULT=funciona ;; 2) ARI_RESULT=falla ;; 3) ARI_RESULT=pendiente ;;
            q|Q|ESC|EOF) printf '\n'; return 1 ;;
            *) continue ;;
        esac
        break
    done
    printf '%s\n' "$ARI_RESULT"
    if [[ "$ARI_RESULT" == funciona ]]; then
        ui_prompt ARI_ACCESS "¿Te da un acceso nuevo? Escribe cuál, por ejemplo admin (Enter: no)" || return 1
    fi
    return 0
}

_ari_open() {
    local id="$1" kind="$2" out note
    ui_suspend
    if ! out="$(_ari_py show --id="$id" 2>&1)"; then ARI_NOTE="${out//[[:cntrl:]]/ }"; ui_resume; return; fi
    _ari_py seen --id="$id" >/dev/null 2>&1
    out="$(ui_wrap "$UI_COLS" <<<"$out")"
    if (( $(wc -l <<<"$out") > UI_ROWS - 6 )) && has_cmd less; then LESSSECURE=1 less -+F -P "q volver" <<<"$out"
    else printf '%s\n' "$out"; fi
    if [[ "$kind" == finding || "$out" == *$'\n'"Fuera del alcance:"* ]]; then
        ui_pause "Pulsa una tecla para volver"
    elif _ari_ask_result && ui_prompt note "Nota (Enter: ninguna)"; then
        _ari_do mark --id="$id" --result="$ARI_RESULT" --note="$note" --access="$ARI_ACCESS"
    fi
    ui_resume
}

_ari_new_step() {
    local parent="$1" where="$2" text finding=""
    ui_suspend
    printf '%s\n\n' "Paso nuevo${where:+ en ${where}}"
    if ui_prompt text "Qué has hecho o qué queda por hacer" && [[ -n "${text//[[:space:]]/}" ]] && _ari_ask_result; then
        ui_prompt finding "¿Dio un hallazgo? F-001 (Enter: no)" || finding=""
        _ari_do step --id="$parent" --text="$text" --result="$ARI_RESULT" --access="$ARI_ACCESS" --finding="$finding"
    fi
    ui_resume
}

# Pregunta el alcance. 1 = cancelado o no válido (no se guarda nada).
_ari_ask_scope() {
    local allow by until target
    target="$(lab_target_get "$LAB_ROOT" 2>/dev/null)" || target=""
    printf '%sAlcance de %s%s\n\n' "$T_TITLE" "$ARI_LAB" "$C_RESET"
    printf 'Lo que quede fuera se verá en gris y no se podrá tocar desde el mapa.\n\n'
    ui_prompt allow "IP, redes o dominios permitidos" "$target" || return 1
    ui_prompt by "Quién lo autoriza" "laboratorio propio" || return 1
    ui_prompt until "Hasta cuándo, AAAA-MM-DD (Enter: sin fecha)" || return 1
    _ari_py scope --allow="$allow" --by="$by" --until="$until"
}

_ari_screen() {
    local ref="$1" ARI_LAB ARI_NOTE="" ARI_WARN="" ARI_HEAD="" ARI_STAMP="" ARI_SEL=0 ARI_PATHS="${2:-0}" ARI_ALL=0 ARI_TRACE="${3:-0}"
    local ARI_RESULT ARI_ACCESS n out id tick=0 found=""
    local -a ARI_ID=() ARI_KIND ARI_COLOR ARI_PREFIX ARI_MARK ARI_LABEL ARI_DESC ARI_FROM ARI_FOLD
    local -A ARI_TOGGLE=()
    ARI_LAB="$(lab_name "$LAB_ROOT")"
    _ari_refresh >/dev/null
    if [[ ! -f "$LAB_ROOT/ariadna/campaign.json" ]]; then
        _ari_ask_scope || { msg_info "No se ha creado el mapa. El laboratorio sigue igual."; return 1; }
    fi
    if [[ -n "$ref" ]]; then
        found="$(_ari_py find --id="$ref" 2>&1)" || { msg_err "$found"; return 1; }
        while IFS= read -r id; do ARI_TOGGLE[$id]=1; done < <(tail -n +2 <<<"$found")
    fi
    ui_install_traps
    ui_screen_enter
    _ari_load
    if [[ -n "$found" ]]; then
        for n in "${!ARI_ID[@]}"; do [[ "${ARI_ID[n]}" == "${found%%$'\n'*}" ]] && ARI_SEL=$n; done
    fi
    while :; do
        n=${#ARI_ID[@]}
        (( ARI_SEL >= n )) && ARI_SEL=$(( n ? n - 1 : 0 ))
        ui_term_size
        _ari_draw
        ui_read_menu_key 1
        if [[ "$UI_KEY" == TIMEOUT || "$UI_KEY" == OTHER ]]; then
            # Con el mapa abierto en un panel, se refresca al acabar un escaneo
            if (( ++tick % 2 == 0 )) && [[ "$(_ari_stamp)" != "$ARI_STAMP" ]]; then _ari_load; fi
            continue
        fi
        ARI_NOTE=""
        case "$UI_KEY" in
            q|Q|ESC|EOF) break ;;
            '?') ui_suspend; ariadna_help | ui_read; ui_resume; continue ;;
            c|C) ARI_PATHS=$(( !ARI_PATHS )); _ari_load; continue ;;
            t|T) ARI_ALL=$(( !ARI_ALL )); _ari_load; continue ;;
            r|R) ARI_TRACE=$(( !ARI_TRACE )); _ari_load; continue ;;
            v|V) _ari_do seen; _ari_load; continue ;;
            e|E) _ari_do export; continue ;;
            a|A) ui_suspend
                 _ari_ask_scope || ui_pause "No se ha cambiado. Pulsa una tecla para volver"
                 ui_resume; _ari_load; continue ;;
            n|N) if (( n )); then _ari_new_step "${ARI_ID[ARI_SEL]}" "${ARI_LABEL[ARI_SEL]}"; else _ari_new_step "" ""; fi
                 _ari_load; continue ;;
        esac
        (( n )) || continue
        [[ "$UI_KEY" == CLICK ]] && { ARI_SEL=$UI_CLICK_INDEX; continue; }
        id="${ARI_ID[ARI_SEL]}"
        case "$UI_KEY" in
            UP|k|K)   ARI_SEL=$(( (ARI_SEL - 1 + n) % n )) ;;
            DOWN|j|J) ARI_SEL=$(( (ARI_SEL + 1) % n )) ;;
            HOME|END|PAGE_UP|PAGE_DOWN) ui_page ARI_SEL "$n" ;;
            LEFT|RIGHT)
                (( ARI_PATHS )) && continue
                # → abre una rama plegada; ← la vuelve a plegar
                if [[ "$UI_KEY" == RIGHT ]] && (( ARI_FOLD[ARI_SEL] == 0 )); then continue; fi
                if [[ "$UI_KEY" == LEFT ]] && (( ARI_FOLD[ARI_SEL] )); then continue; fi
                if [[ -n "${ARI_TOGGLE[$id]:-}" ]]; then unset "ARI_TOGGLE[\$id]"; else ARI_TOGGLE[$id]=1; fi
                _ari_load ;;
            ENTER) _ari_open "$id" "${ARI_KIND[ARI_SEL]}"; _ari_load ;;
            x|X)
                if _ari_do restore --id="$id"; then _ari_load; continue; fi
                ui_suspend
                printf '%s\n\n' "${ARI_LABEL[ARI_SEL]}"
                if ui_prompt out "Por qué lo descartas (Enter: cancelar)" && [[ -n "${out//[[:space:]]/}" ]]; then
                    _ari_do discard --id="$id" --text="$out"
                else ARI_NOTE="No se ha descartado nada."; fi
                ui_resume; _ari_load ;;
        esac
    done
    ui_screen_leave
    ui_remove_traps
    return 0
}

_ari_result_word() {
    case "${1,,}" in
        funciona|funcionó|funciono|ok|sí|si) ARI_RESULT=funciona ;;
        falla|falló|fallo|no) ARI_RESULT=falla ;;
        pendiente|"sin probar") ARI_RESULT=pendiente ;;
        *) msg_err "El resultado es funciona, falla o pendiente (no '$1')."; return 2 ;;
    esac
}

ariadna_main() {
    ui_tool red '▣'      # el laberinto
    local action="${1:-}" text=0 paths=0 trace=0 ref="" ARI_RESULT
    local -a opt=()
    case "$action" in -h|--help|help|ayuda) ariadna_help; return 0 ;; demo) shift; demo_main ariadna "$@"; return $? ;; esac
    _red_require_lab || return 1
    case "$action" in
        paso|step)
            shift
            [[ -n "${1:-}" && "$1" != --* ]] || { msg_err "Uso: urb ariadna paso \"texto\" [--en 80] [--resultado funciona]"; return 2; }
            opt=("--text=$1"); shift
            while (( $# )); do
                [[ $# -ge 2 ]] || { msg_err "Falta el valor de $1"; return 2; }
                case "$1" in
                    --en) opt+=("--id=$2") ;;
                    --resultado) _ari_result_word "$2" || return 2; opt+=("--result=$ARI_RESULT") ;;
                    --nota) opt+=("--note=$2") ;;
                    --hallazgo) opt+=("--finding=$2") ;;
                    # Conseguir un acceso implica que funcionó
                    --acceso) opt+=("--result=funciona" "--access=$2") ;;
                    *) msg_err "Opción desconocida: $1"; return 2 ;;
                esac
                shift 2
            done
            _ari_refresh >/dev/null; _ari_py step "${opt[@]}"; return $? ;;
        resultado|result)
            (( $# >= 3 )) || { msg_err "Uso: urb ariadna resultado <qué> funciona|falla|pendiente [\"nota\"] [--acceso \"admin\"]"; return 2; }
            _ari_result_word "$3" || return 2
            opt=("--id=$2" "--result=$ARI_RESULT"); shift 3
            if (( $# )) && [[ "$1" != --* ]]; then opt+=("--note=$1"); shift; fi
            if [[ $# -eq 2 && "$1" == --acceso ]]; then opt+=("--access=$2")
            elif (( $# )); then msg_err "No entiendo: $*"; return 2; fi
            _ari_refresh >/dev/null; _ari_py mark "${opt[@]}"; return $? ;;
        descarta|discard)
            [[ $# -eq 3 ]] || { msg_err "Uso: urb ariadna descarta <qué> \"motivo\""; return 2; }
            _ari_refresh >/dev/null; _ari_py discard "--id=$2" "--text=$3"; return $? ;;
        recupera|restore)
            [[ $# -eq 2 ]] || { msg_err "Uso: urb ariadna recupera <qué>"; return 2; }
            _ari_refresh >/dev/null; _ari_py restore "--id=$2"; return $? ;;
        alcance|scope)
            shift
            while (( $# )); do
                [[ $# -ge 2 ]] || { msg_err "Falta el valor de $1"; return 2; }
                case "$1" in
                    --permitir) opt+=("--allow=$2") ;;
                    --autoriza) opt+=("--by=$2") ;;
                    --hasta) opt+=("--until=$2") ;;
                    *) msg_err "Opción desconocida: $1"; return 2 ;;
                esac
                shift 2
            done
            _ari_py scope "${opt[@]}"; return $? ;;
        exporta|export)
            shift
            if [[ $# -eq 2 && "$1" == --output ]]; then opt=("--output=$2")
            elif (( $# )); then msg_err "Uso: urb ariadna exporta [--output <fichero.md>]"; return 2; fi
            _ari_refresh >/dev/null; _ari_py export "${opt[@]}"; return $? ;;
        caminos|paths) paths=1; shift ;;
        rastro|trace) trace=1; shift ;;
    esac
    while (( $# )); do
        case "$1" in
            -t|--texto|--text) text=1 ;;
            --todo|--all) opt+=(--all); text=1 ;;
            -*) msg_err "Opción desconocida: $1"; return 2 ;;
            *) [[ -z "$ref" ]] || { msg_err "Sobra: $1"; return 2; }; ref="$1" ;;
        esac
        shift
    done
    if (( ! text )) && [[ -t 0 && -t 1 ]]; then
        svc_python >/dev/null || { _ari_py show; return 127; }
        _ari_screen "$ref" "$paths" "$trace"; return $?
    fi
    _ari_refresh >/dev/null
    if [[ -n "$ref" ]]; then _ari_py show "--id=$ref" | ui_wrap; return "${PIPESTATUS[0]}"; fi
    urb_is_utf8 || opt+=(--ascii)
    (( paths )) && opt+=(--paths)
    (( trace )) && opt+=(--trace)
    _ari_py text "${opt[@]}" | ui_wrap
    return "${PIPESTATUS[0]}"
}

# urb red recon web: páginas de los servicios web del objetivo, enlazadas o de una lista
red_recon_web() {
    local py rc links=0 words="" threads=""
    local -a opt=()
    while (( $# )); do
        case "$1" in
            --port|--pages|--rate|--threads)
                [[ "${2:-}" =~ ^[1-9][0-9]{0,4}$ ]] || { msg_err "$1 necesita un número"; return 2; }
                case "$1" in
                    --port)  (( $2 <= 65535 )) || { msg_err "Puerto no válido: $2"; return 2; } ;;
                    --pages) (( $2 <= 200 )) || { msg_err "--pages admite hasta 200"; return 2; } ;;
                    --threads) (( $2 <= 50 )) || { msg_err "--threads admite hasta 50"; return 2; }; threads="$2" ;;
                    --rate)  (( $2 <= 20 )) || { msg_err "--rate admite hasta 20 por segundo"; return 2; } ;;
                esac
                [[ "$1" == --threads ]] || opt+=("$1=$2")
                shift 2 ;;
            --wordlist) [[ -n "${2:-}" ]] || { msg_err "--wordlist necesita un fichero"; return 2; }; words="$2"; shift 2 ;;
            --links) links=1; opt+=(--links); shift ;;
            --dry-run) opt+=(--dry-run); shift ;;
            *) msg_err "Unknown option: $1"; msg_dim "    Usage: urb red recon web [--port N] [--links] [--wordlist FILE] [--threads N] [--pages N] [--rate N] [--dry-run]"; return 2 ;;
        esac
    done
    (( links )) && [[ -n "$words$threads" ]] && { msg_err "--links no usa ninguna lista: quita --wordlist y --threads"; return 2; }
    words="${words:-$(cfg WEB_WORDLIST "")}"; threads="${threads:-$(cfg WEB_THREADS 10)}"
    [[ "$threads" =~ ^[1-9][0-9]?$ ]] && (( threads <= 50 )) || { msg_err "WEB_THREADS va de 1 a 50: ${threads}"; return 2; }
    opt+=("--threads=$threads"); [[ -n "$words" ]] && opt+=("--wordlist=$words")
    _red_require_lab || return 1
    py="$(svc_python)" || { msg_err "python3 is required for recon web (sudo apt install python3)"; return 127; }
    lab_target_read "$LAB_ROOT" || { msg_err "${LAB_ERR}"; return 1; }
    msg_section "URB RED ${G_SEP} RECON WEB"
    _red_kv "Lab" "$(lab_name "$LAB_ROOT")  ${T_DIM}($(_red_lab_source_txt): ${LAB_ROOT})${C_RESET}" | ui_wrap
    _red_kv "Target" "${LAB_TARGET:-not set}"
    _ari_refresh >/dev/null
    "$py" -u -B "$URB_HOME/lib/recon_web.py" "$LAB_ROOT" "${opt[@]}" | ui_wrap; rc="${PIPESTATUS[0]}"
    (( rc == 0 )) && msg_dim "  Míralo en el mapa: urb ariadna"
    return "$rc"
}
