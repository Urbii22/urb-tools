#!/usr/bin/env bash
# ODÍN: qué comando de URB necesito. De momento, sin IA: busca en el manual.
[[ -n "${_URB_ODIN_LOADED:-}" ]] && return 0
_URB_ODIN_LOADED=1

odin_help() {
    ui_wrap <<'EOF'
urb odin <pregunta> — ODÍN · Asistente (también: urb god ask, urb odi)

  Dices qué quieres hacer y te enseña el comando de URB que lo hace, sacado
  del manual. No usa IA ni la red, y no lanza nada. Dentro de URB: odin …

  odin comparar dos escaneos      Hasta 5 respuestas; eliges cuál dejar escrita
  odin qué evidencias tiene F-003 Un ID (F-, S-, E-, A-, C-) enseña cómo verlo
  odin cómo lancé ffmpeg la otra vez   Te lleva a MÍMIR
  odin                            Pregunta tras pregunta (Enter vacío sale)
  odin --texto <pregunta>         Solo texto, para scripts (-n N: cuántas)
  odin demo                       Comprueba ODÍN y te deja probarlo

  1-5 dejar escrito · Enter el primero · m abrir el manual · q salir

Los huecos (<nombre>, [opciones]) no se escriben: el comando se corta ahí para
que lo completes. Las respuestas con IA y los cambios de ajustes no están aún.
Necesita python3.
EOF
}

_odin_search() {
    local py line
    local -a lines
    ODIN_CMD=() ODIN_WRITE=() ODIN_TEXT=() ODIN_FROM=()
    py="$(svc_python)" || { msg_err "ODÍN necesita python3. El manual completo está en: urb manual"; return 127; }
    mapfile -t lines < <("$py" -B "$URB_HOME/lib/odin.py" "$1")
    local cmd write text from
    for line in "${lines[@]}"; do
        IFS=$'\x1f' read -r cmd write text from <<<"$line"
        [[ -n "$from" ]] || continue
        ODIN_CMD+=("$cmd"); ODIN_WRITE+=("$write"); ODIN_TEXT+=("$text"); ODIN_FROM+=("$from")
    done
    (( ${#ODIN_CMD[@]} ))
}

_odin_none() {
    msg_warn "El manual no tiene nada claro sobre eso. Prueba con otras palabras o abre: urb manual"
}

# ODÍN, con su ojo delante si el estilo es mítico
_odin_name() { [[ "$URB_ORNAMENT" == none ]] || ! urb_is_utf8 || printf '%s ' "$G_DIAM"; printf 'ODÍN'; }

_odin_print() {
    local i max="$1" band
    ui_term_size
    ui_ornament band $(( (UI_COLS > 98 ? 98 : UI_COLS) - 24 ))
    printf '\n'
    [[ -n "$band" ]] && printf '  %s%s · Asistente%s %s%s%s\n\n' "$T_TITLE" "$(_odin_name)" "$C_RESET" "$T_BORDER" "$band" "$C_RESET"
    for (( i = 0; i < ${#ODIN_CMD[@]} && i < max; i++ )); do
        printf '  %s%d%s  %s%s%s\n' "$T_KEY" "$((i+1))" "$C_RESET" "$T_ACCENT" "${ODIN_CMD[i]}" "$C_RESET"
        printf '     %s%s (%s)%s\n' "$T_DIM" "${ODIN_TEXT[i]}" "${ODIN_FROM[i]}" "$C_RESET"
    done | ui_wrap $(( UI_COLS > 98 ? 98 : UI_COLS ))
    printf '\n'
}

# Elige una respuesta y la deja escrita, o la imprime fuera de la Zsh de URB
_odin_choose() {
    local n=${#ODIN_CMD[@]} pick=-1
    printf '  %s1-%d dejar escrito · Enter el primero · m manual · q salir%s ' "$T_DIM" "$n" "$C_RESET"
    while :; do
        ui_read_key
        case "$UI_KEY" in
            ENTER) pick=0 ;;
            [1-5]) (( UI_KEY <= n )) && pick=$(( UI_KEY - 1 )) ;;
            m|M) printf '\n'; urb_manual; return 0 ;;
            q|Q|ESC|EOF) printf '\n'; return 0 ;;
        esac
        (( pick >= 0 )) && break
    done
    printf '\n'
    tool_deliver cmd "${ODIN_WRITE[pick]}" && return 0
    # Fuera de la Zsh de URB no se puede escribir en tu línea
    printf '\n%s\n' "${ODIN_WRITE[pick]}"
    return 0
}

odin_main() {
    ui_tool god '◉'      # el ojo que le queda
    local text=0 max=5 question
    local -a ODIN_CMD ODIN_WRITE ODIN_TEXT ODIN_FROM
    # Sola o con opciones; dentro de una pregunta es una palabra más
    if [[ "${1:-}" == demo ]] && { (( $# == 1 )) || [[ "$2" == -* ]]; }; then shift; demo_main odin "$@"; return $?; fi
    while (( $# )); do
        case "$1" in
            -h|--help|help|ayuda) odin_help; return 0 ;;
            -t|--texto|--text) text=1; shift ;;
            -n) [[ "${2:-}" =~ ^[1-5]$ ]] || { msg_err "-n necesita un número del 1 al 5"; return 2; }
                max="$2" text=1; shift 2 ;;
            --) shift; break ;;
            -*) msg_err "Opción desconocida: $1"; return 2 ;;
            *) break ;;
        esac
    done
    [[ -t 0 && -t 1 ]] || text=1
    question="$*"
    if [[ -z "${question//[[:space:]]/}" ]]; then
        (( text )) && { odin_help; return 2; }
        while :; do
            ui_prompt question "$(_odin_name) · ¿Qué quieres hacer? (Enter sale)" || return 0
            [[ -n "${question//[[:space:]]/}" ]] || return 0
            _odin_search "$question"; case $? in 0) break ;; 127) return 127 ;; esac
            _odin_none
        done
    else
        _odin_search "$question"; case $? in 0) ;; 127) return 127 ;; *) _odin_none; return 1 ;; esac
    fi
    if (( text )); then
        local i
        for (( i = 0; i < ${#ODIN_CMD[@]} && i < max; i++ )); do
            printf '%s\n    %s (%s)\n' "${ODIN_CMD[i]}" "${ODIN_TEXT[i]}" "${ODIN_FROM[i]}"
        done
        return 0
    fi
    _odin_print "$max"
    _odin_choose
}
