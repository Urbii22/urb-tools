#!/usr/bin/env bash
# shellcheck shell=bash
# =============================================================================
#  godmode/animations/fx.sh — Animaciones de entrada y salida de God Mode
#  Breves (< 1 s), se saltan pulsando cualquier tecla y se desactivan con
#  --no-anim o ANIMATIONS="0". Se dibujan en la pantalla alternativa, así que
#  no dejan rastro en el historial de tu terminal.
#  Requiere: lib/utils.sh y lib/ui.sh (logo, glifos) y themes/urb.theme.
# =============================================================================

[[ -n "${_URB_GOD_FX_LOADED:-}" ]] && return 0
_URB_GOD_FX_LOADED=1

FX_SKIP=0

# Pausa interrumpible: una tecla salta el resto de la animación
_fx_sleep() {
    (( FX_SKIP )) && return 0
    if IFS= read -rsn1 -t "$1" _ </dev/tty 2>/dev/null; then FX_SKIP=1; fi
    return 0
}

_fx_c() { if (( URB_COLOR_ON )); then printf '\e[38;5;%sm' "$1"; fi; }
_fx_at() { printf '\e[%d;%dH' "$1" "$2"; }

# Geometría común: logo centrado en la pantalla de animación
_fx_geometry() {
    ui_term_size
    FX_LW="$(ui_logo_width)"
    FX_ROW=$(( UI_ROWS / 2 - 6 )); (( FX_ROW < 1 )) && FX_ROW=1
    FX_COL=$(( (UI_COLS - FX_LW) / 2 + 1 )); (( FX_COL < 1 )) && FX_COL=1
}

# --- Escenas de cada civilización ------------------------------------------------------
# La greca de RED avanza desde los lados y se cierra; en BLUE se levanta un templo de
# abajo arriba; en GOD la trenza se abre desde el centro y las runas pasan a ser URB.
# El marco completo se prepara una vez en FX_SC y cada paso enseña un trozo.
FX_SC=() FX_W=0 FX_X=1 FX_TOP=2 FX_PAD=0

# Runas ᚢ ᚱ ᛒ dibujadas a bloques: no dependen de que la fuente las traiga
FX_RUNES=(
    '██▄      ██▀▄    ██▀▄    '
    '██ ▀▄    ██  █▌  ██  ▀▄  '
    '██   ██  ██▄▀    ██▄▄▀   '
    '██   ██  ██▀▄    ██▀▀▄   '
    '██   ██  ██  ▀▄  ██  ▄▀  '
    '██   ██  ██    ▀ ██▄▀    '
)

# El nombre de cada civilización, en su alfabeto
_fx_name() {
    FX_NAME=""
    urb_is_utf8 || return 0
    case "${URB_ORNAMENT:-none}" in greek) FX_NAME='ΑΧΙΛΛΕΥΣ' ;; roman) FX_NAME='IANVS' ;; norse) FX_NAME='ᚢᚱᛒ' ;; esac
}

# _fx_scene FILAS_DE_TEXTO → prepara FX_SC (marco), FX_ROW y FX_COL (logo).
# 1 = no hay adorno o no cabe: se usa la animación sobria
_fx_scene() {
    local lh=${#UI_LOGO[@]} inner i d half level line mid blocks=' ▁▂▃▄▅▆▇█'
    FX_SC=() FX_TOP=2
    urb_is_utf8 || return 1
    case "${URB_ORNAMENT:-none}" in greek|roman|norse) ;; *) return 1 ;; esac
    FX_LW="$(ui_logo_width)"
    # 4k+3 columnas: la greca cierra justo en las dos esquinas
    FX_W=$(( (FX_LW + 16) / 4 * 4 + 3 )); (( FX_W < 39 )) && FX_W=39
    inner=$(( FX_W - 6 ))
    (( FX_W + 2 <= UI_COLS && lh + 6 + $1 <= UI_ROWS )) || return 1
    printf -v mid '%*s' "$inner" ''
    case "$URB_ORNAMENT" in
        greek)
            ui_repeat line '╔═╗ ' $(( FX_W / 4 )); FX_SC+=("${line}╔═╗")
            ui_repeat line '╚═╝ ' $(( FX_W / 4 )); FX_SC+=("║ ${line}║")
            for (( i = 0; i < lh; i++ )); do FX_SC+=("║  ${mid}  ║"); done
            ui_repeat line '╔═╗ ' $(( FX_W / 4 )); FX_SC+=("║ ${line}║")
            ui_repeat line '╚═╝ ' $(( FX_W / 4 )); FX_SC+=("${line}╚═╝") ;;
        roman)
            # Frontón: dos filas que suben hacia el centro en octavos de bloque
            FX_TOP=3 half=$(( FX_W / 2 ))
            local up="" low=""
            for (( i = 0; i < FX_W; i++ )); do
                d=$(( i <= half ? i : FX_W - 1 - i )); level=$(( d * 16 / half ))
                low+="${blocks:level > 8 ? 8 : level:1}"; up+="${blocks:level > 8 ? level - 8 : 0:1}"
            done
            ui_repeat line '═' $(( (FX_W - 8 - ${#FX_NAME}) / 2 - 1 ))
            printf -v line '╒╤╤%s %s %s' "$line" "$FX_NAME" "$line"
            while (( ${#line} < FX_W - 3 )); do line+='═'; done
            FX_SC+=("$up" "$low" "${line}╤╤╕")
            for (( i = 0; i < lh; i++ )); do FX_SC+=(" ││${mid}││ "); done
            ui_repeat line '═' "$inner"; FX_SC+=("╘╧╧${line}╧╧╛") ;;
        norse)
            local a='╲╱' b='╱╲'
            for (( i = 0; i < lh + 4; i++ )); do
                d="$a"; (( i % 2 )) && d="$b"
                if (( i < 2 || i >= lh + 2 )); then
                    ui_repeat line "$d" $(( FX_W / 2 )); FX_SC+=("$line ")
                else FX_SC+=("${d}  ${mid:0:FX_W - 9}  ${d} "); fi
            done ;;
    esac
    FX_X=$(( (UI_COLS - FX_W) / 2 + 1 ))
    FX_PAD=$(( (FX_W - FX_LW) / 2 ))
    FX_ROW=$(( (UI_ROWS - lh - 5 - $1) / 2 + 1 + FX_TOP )); (( FX_ROW <= FX_TOP )) && FX_ROW=$(( FX_TOP + 1 ))
    FX_COL=$(( FX_X + FX_PAD ))
}

# _fx_frame PASO TOTAL [color] → el marco a medio hacer (PASO=TOTAL: entero)
_fx_frame() {
    local step=$1 total=$2 col="${3:-${URB_C_PRIMARY:-51}}" n=${#FX_SC[@]} i line len r out="" gap half paint
    r=$(( FX_ROW - FX_TOP ))
    printf -v paint '\e[38;5;%sm' "$col"; (( URB_COLOR_ON )) || paint=""
    for (( i = 0; i < n; i++ )); do
        line="${FX_SC[i]}"
        case "$URB_ORNAMENT" in
            greek)  # desde los dos lados hacia el centro
                len=$(( FX_W * step / total / 2 )); (( step >= total )) || {
                    printf -v gap '%*s' $(( FX_W - len * 2 )) ''; line="${line:0:len}${gap}${line:FX_W - len}"; } ;;
            roman)  # crece desde la base; el frontón es lo último
                (( n - i <= n * step / total )) || printf -v line '%*s' "$FX_W" '' ;;
            norse)  # se abre desde el centro
                half=$(( FX_W * (total - step) / total / 2 ))
                (( half )) && { printf -v gap '%*s' "$half" ''; line="${gap}${line:half:FX_W - half * 2}${gap}"; } ;;
        esac
        # Dentro no se pinta, para no borrar el logo
        if (( i >= FX_TOP && i < n - (n - FX_TOP - ${#UI_LOGO[@]}) )); then
            out+=$'\e['"$(( r + i ));${FX_X}H${paint}${line:0:3}"$'\e['"$(( r + i ));$(( FX_X + FX_W - 3 ))H${line:FX_W - 3}"
        else out+=$'\e['"$(( r + i ));${FX_X}H${paint}${line}"; fi
    done
    printf '%s\e[0m' "$out"
}

# _fx_logo COLUMNAS [color] → el logo hasta esa columna; en GOD, el resto son runas
_fx_logo() {
    local upto=$1 col="${2:-}" i line out="" paint
    for i in "${!UI_LOGO[@]}"; do
        printf -v line '%-*s' "$FX_LW" "${UI_LOGO[i]}"
        if [[ "$URB_ORNAMENT" == norse ]] && (( FX_LW == 25 && ${#UI_LOGO[@]} == 6 )); then line="${line:0:upto}${FX_RUNES[i]:upto}"
        else line="${line:0:upto}"; fi
        paint="${UI_LOGO_COLORS[i % 6]}"
        [[ -n "$col" ]] && { printf -v paint '\e[38;5;%sm' "$col"; (( URB_COLOR_ON )) || paint=""; }
        out+=$'\e['"$(( FX_ROW + i ));${FX_COL}H${paint}${line}"
    done
    printf '%s\e[0m' "$out"
}

_fx_scene_in() {
    local step
    for step in 1 2 3 4 5 6 7 8; do _fx_frame "$step" 8; _fx_sleep 0.025; done
    # Las runas se leen un instante antes de transformarse
    if [[ "$URB_ORNAMENT" == norse ]]; then _fx_logo 0; _fx_sleep 0.1; fi
    for step in 1 2 3 4 5 6; do _fx_logo $(( FX_LW * step / 6 )); _fx_sleep 0.025; done
}

# god_fx_engage "línea de estado real" ...
god_fx_engage() {
    local -a info=("$@")
    local i step len line r w half bar head col
    FX_SKIP=0
    _fx_geometry; _fx_name
    w=$(( UI_COLS - 8 )); (( w > 64 )) && w=64; (( w < 10 )) && w=10
    printf '\e[?1049h\e[?25l\e[2J'
    if _fx_scene $(( ${#info[@]} + 4 )); then
        _fx_scene_in
        r=$(( FX_ROW - FX_TOP + ${#FX_SC[@]} ))
        # El nombre, bajo el marco; en el templo ya va en el friso
        if [[ "$URB_ORNAMENT" != roman ]]; then
            _fx_at "$r" $(( (UI_COLS - ${#FX_NAME}) / 2 + 1 ))
            printf '%s%s\e[0m' "$(_fx_c "${URB_C_LABEL:-67}")" "$FX_NAME"
        fi
        r=$(( r + 1 ))
    else
        _fx_plain_in
        r=$(( FX_ROW + ${#UI_LOGO[@]} + 3 ))
    fi

    # Comprobaciones reales (versiones, sesión, directorio)
    for line in "${info[@]}"; do
        _fx_at "$r" $(( (UI_COLS - w) / 2 + 1 ))
        printf '%s%s %s%s\e[0m' "$(_fx_c "${URB_C_GREEN:-48}")" "$G_OK" "$(_fx_c "${URB_C_TEXT:-252}")" "${line:0:w - 2}"
        r=$(( r + 1 ))
        _fx_sleep 0.03
    done

    # Destello final
    local msg=" ${FX_TITLE:-GOD MODE} ONLINE "
    for col in "${URB_C_WHITE:-255}" "${URB_C_PRIMARY:-51}"; do
        _fx_at $(( r + 1 )) $(( (UI_COLS - ${#msg}) / 2 + 1 ))
        if (( URB_COLOR_ON )); then printf '\e[1;38;5;%s;48;5;%sm%s\e[0m' "${URB_C_INK:-16}" "$col" "$msg"
        else printf '\e[7m%s\e[0m' "$msg"; fi
        _fx_sleep 0.09
    done
    _fx_sleep 0.12
    printf '\e[0m\e[2J\e[H\e[?25h\e[?1049l'
}

# La entrada sobria: el logo por barrido y una estela desde el centro
_fx_plain_in() {
    for i in "${!UI_LOGO[@]}"; do
        line="${UI_LOGO[i]}"; len=${#line}
        for step in 1 2 3; do
            _fx_at $(( FX_ROW + i )) "$FX_COL"
            printf '%s%s\e[0m' "${UI_LOGO_COLORS[i % 6]}" "${line:0:$(( len * step / 3 ))}"
            _fx_sleep 0.012
        done
    done
    r=$(( FX_ROW + ${#UI_LOGO[@]} + 1 )); half=$(( w / 2 ))
    for (( step = 1; step <= 8; step++ )); do
        len=$(( half * step / 8 ))
        ui_repeat bar "$G_H" "$len"
        head="${G_DIAM}"
        _fx_at "$r" $(( (UI_COLS - w) / 2 + 1 ))
        printf '\e[K'
        _fx_at "$r" $(( UI_COLS / 2 - len ))
        printf '%s%s%s%s%s%s\e[0m' "$(_fx_c "${URB_C_DEEP:-27}")" "$bar" "$(_fx_c "${URB_C_PRIMARY:-51}")" "$head" "$(_fx_c "${URB_C_DEEP:-27}")" "$bar"
        _fx_sleep 0.022
    done
}

# god_fx_disengage "mensaje" → la misma escena al revés y más corta
god_fx_disengage() {
    local msg="${1:-GOD MODE OFF}" i fade left=3 scene=0 r
    FX_SKIP=0
    _fx_geometry; _fx_name
    printf '\e[?1049h\e[?25l\e[2J'
    _fx_scene 3 && scene=1
    r=$(( FX_ROW + ${#UI_LOGO[@]} + 1 ))
    (( scene )) && { r=$(( FX_ROW - FX_TOP + ${#FX_SC[@]} + 1 )); _fx_frame 1 1; }
    _fx_logo "$FX_LW"
    for fade in "${URB_C_LABEL:-67}" "${URB_C_DIM:-242}" "${URB_C_SEP:-238}"; do
        _fx_at "$r" $(( (UI_COLS - ${#msg}) / 2 + 1 ))
        printf '%s%s\e[0m' "$(_fx_c "$fade")" "$msg"
        if (( scene )); then
            left=$(( left - 1 )); _fx_frame "$left" 3 "$fade"
            _fx_logo $(( FX_LW * left / 3 )) "$fade"
        else _fx_logo "$FX_LW" "$fade"; fi
        _fx_sleep 0.08
    done
    _fx_sleep 0.1
    printf '\e[0m\e[2J\e[H\e[?25h\e[?1049l'
}
