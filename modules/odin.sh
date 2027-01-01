#!/usr/bin/env bash
# ODÍN: el asistente de URB. Sin IA busca en el manual; con IA (odin ajustes)
# conversa, mira tus datos con permiso y propone comandos. La conversación está
# en lib/odin_ai.py; aquí, la búsqueda, los ajustes y las claves.
[[ -n "${_URB_ODIN_LOADED:-}" ]] && return 0
_URB_ODIN_LOADED=1

odin_help() {
    ui_wrap <<'EOF'
urb odin <pregunta> — ODÍN · Asistente (también: urb god ask, urb odi)

  Dices qué quieres hacer y te enseña el comando de URB que lo hace. De
  fábrica busca en el manual, sin IA ni red. Dentro de URB basta con: odin …

  odin comparar dos escaneos      Hasta 5 respuestas; eliges cuál dejar escrita
  odin qué evidencias tiene F-003 Un ID (F-, S-, E-, A-, C-) enseña cómo verlo
  odin cómo lancé ffmpeg la otra vez   Te lleva a MÍMIR
  odin                            Pregunta tras pregunta (Enter vacío sale)
  odin --texto <pregunta>         Solo texto, para scripts (-n N: cuántas)
  odin demo                       Comprueba ODÍN y te deja probarlo

CON IA (se activa en: odin ajustes)
  odin explícame la salida anterior    Lee lo último que ha salido en la terminal
  odin estoy atascado, ¿por dónde sigo?   Mira tu laboratorio o tu caso
  odin qué evidencias respaldan F-003     Lee ese hallazgo y te lo explica
  comando | odin - qué significa esto     Le pasas una salida
  odin pon los bordes redondeados en RED  Cambia el aspecto, si aceptas

  odin nuevo                      Empieza otra conversación
  odin sigue                      En qué estabas y el siguiente paso
  odin olvida                     Borra la conversación de este laboratorio
  odin deshaz                     Revierte el último cambio de ajustes
  odin permisos                   Qué has dejado enviar y a quién (retira N|todo)
  odin ajustes                    Nivel, motor, modelo y clave
  odin clave claude-api|deepseek  Guarda la clave en el llavero (borra: la quita)
  odin probar                     Una pregunta corta: responde y cuánto tarda
  odin --manual <pregunta>        Solo el manual, aunque la IA esté activada

  1-5 dejar escrito · Enter el primero · m abrir el manual · q salir

Los huecos (<nombre>, [opciones]) no se escriben: el comando se corta ahí para
que lo completes. Un laboratorio o espacio marcado como sensible no sale nunca
a un servicio de fuera. Necesita python3.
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

# ¿Está la IA activada y con motor?
odin_ai_on() { [[ "$(cfg AI_LEVEL apagada)" =~ ^(consulta|accion)$ && -n "$(cfg AI_ENGINE)" ]]; }

# _odin_ai MODO [argumentos] → la parte en Python, con los ajustes en el entorno
_odin_ai() {
    local py key
    local -a env=()
    py="$(svc_python)" || { msg_err "ODÍN necesita python3. El manual completo está en: urb manual"; return 127; }
    for key in AI_LEVEL AI_ENGINE AI_MODEL_CLAUDE_API AI_MODEL_DEEPSEEK AI_MODEL_CLAUDE AI_MODEL_CODEX AI_LOCAL_URL AI_LOCAL_MODEL AI_LOCAL_KEEP AI_TIMEOUT; do
        env+=("$key=$(cfg "$key")")
    done
    env "${env[@]}" URB_HOME="$URB_HOME" URB_LABS_ROOT="$(urb_labs_dir)" URB_BLUE_ROOT="$(cfg BLUE_DIR '~/urb-blue')" \
        ODIN_PAINT="$T_TITLE|$T_KEY|$T_ACCENT|$T_DIM|$T_OK|$T_WARN|$T_BAD|$C_RESET" "$py" -B "$URB_HOME/lib/odin_ai.py" "$@"
}

# odin_key [claude-api|deepseek] [borra] → la clave, al llavero del sistema
odin_key() {
    local engine="${1:-$(cfg AI_ENGINE)}" name var value
    case "$engine" in
        claude-api) name="API de Claude" var=ANTHROPIC_API_KEY ;;
        deepseek) name="API de DeepSeek" var=DEEPSEEK_API_KEY ;;
        *) msg_err "Uso: odin clave claude-api|deepseek [borra]"; return 2 ;;
    esac
    [[ -z "${2:-}" || "$2" =~ ^(borra|borrar|quita)$ ]] || { msg_err "Uso: odin clave $engine [borra]"; return 2; }
    if ! has_cmd secret-tool; then
        msg_err "Falta el llavero. Instálalo con: sudo apt install libsecret-tools gnome-keyring"
        msg_dim "    Sin llavero también vale la variable $var, solo para esa terminal"
        return 1
    fi
    if [[ -n "${2:-}" ]]; then
        secret-tool clear service urb-tools account "$engine" && msg_ok "Clave de la $name quitada del llavero"
        return
    fi
    { : </dev/tty; } 2>/dev/null && [[ -t 1 ]] || { msg_err "La clave se escribe en una terminal"; return 1; }
    printf '  Clave de la %s (no se ve al pegarla, Enter vacío cancela): ' "$name"
    IFS= read -rs value </dev/tty; printf '\n'
    value="${value//[[:space:]]/}"
    [[ -n "$value" ]] || { msg_info "No se guarda nada"; return 1; }
    [[ "$value" =~ ^[[:graph:]]{8,500}$ ]] || { msg_err "Eso no parece una clave"; return 1; }
    # Por la entrada, nunca como argumento: los argumentos se ven en la lista de procesos
    if printf '%s' "$value" | secret-tool store --label="URB-Tools: $name" service urb-tools account "$engine"; then
        msg_ok "Guardada en el llavero. Compruébala con: odin probar"
    else msg_err "El llavero no responde. Puedes usar la variable $var en esa terminal"; return 1; fi
}

_odin_pick_engine() {
    local line id name good why model where
    local -a ids=() items=()
    while IFS=$'\x1f' read -r id name good why model where; do
        [[ -n "$where" ]] || continue
        ids+=("$id")
        if (( good )); then items+=("$name|${G_OK} $why · los datos van a: $where"); else items+=("$name|${G_BAD} $why"); fi
    done < <(_odin_ai listos)
    (( ${#ids[@]} )) || return 1
    ui_menu "ODÍN · MOTOR" "Quién contesta. Nunca se cambia solo de uno a otro" "${items[@]}" || return 1
    config_set AI_ENGINE "${ids[UI_CHOICE]}" || return 1
    case "${ids[UI_CHOICE]}" in
        claude-api|deepseek) printf '\n'; _odin_ai listos "${ids[UI_CHOICE]}" | grep -q $'\x1f1\x1f' || { odin_key "${ids[UI_CHOICE]}"; ui_pause; } ;;
        local) [[ -n "$(cfg AI_LOCAL_MODEL)" ]] || _odin_pick_model ;;
    esac
    return 0
}

_odin_pick_level() {
    ui_menu "ODÍN · NIVEL" "Hasta dónde llega. El modelo nunca lanza nada por su cuenta" \
        "Apagada|Solo busca en el manual, sin IA ni red" \
        "Consulta|Lee lo que le permitas, contesta y deja comandos escritos" \
        "Acción|Además lanza en tu carpeta cada comando que aceptes" || return 1
    local -a levels=(apagada consulta accion)
    config_set AI_LEVEL "${levels[UI_CHOICE]}" || return 1
    (( UI_CHOICE == 0 )) || [[ -n "$(cfg AI_ENGINE)" ]] || _odin_pick_engine
}

_odin_pick_model() {
    local engine key value="" name
    local -a models=()
    engine="$(cfg AI_ENGINE)"
    case "$engine" in
        claude-api) key=AI_MODEL_CLAUDE_API ;; deepseek) key=AI_MODEL_DEEPSEEK ;; claude) key=AI_MODEL_CLAUDE ;;
        codex) key=AI_MODEL_CODEX ;; local) key=AI_LOCAL_MODEL ;; *) return 1 ;;
    esac
    printf '\n'
    if [[ "$engine" == local ]]; then
        ui_prompt name "Dirección de Ollama" "$(cfg AI_LOCAL_URL http://127.0.0.1:11434)" || return 1
        settings_validate AI_LOCAL_URL "$name" && config_set AI_LOCAL_URL "$name" || { ui_pause; return 1; }
    fi
    mapfile -t models < <(_odin_ai modelos "$engine")
    if (( ${#models[@]} )) && [[ -n "${models[0]}" ]]; then
        (( ${#models[@]} > 14 )) && models=("${models[@]:0:14}")
        ui_menu "ODÍN · MODELO" "Ahora: $(cfg "$key" 'el de siempre')" "${models[@]/%/|}" "Otro|Escribir su nombre" || return 1
        (( UI_CHOICE < ${#models[@]} )) && value="${models[UI_CHOICE]}"
        printf '\n'
    fi
    if [[ -z "$value" ]]; then
        ui_prompt value "Nombre del modelo$([[ "$engine" == codex ]] && printf ' (vacío: el que use Codex)')" "" "$(cfg "$key")" || return 1
        [[ -n "$value" || "$engine" == codex ]] || return 1
    fi
    if ! settings_validate "$key" "$value" || ! config_set "$key" "$value"; then ui_pause; return 1; fi
}

# Ajustes de la IA: nivel, motor, modelo, clave, prueba y permisos
odin_settings() {
    ui_tool god '◉'
    local level engine name state model where key permits
    if [[ ! -t 0 || ! -t 1 ]]; then
        printf 'Nivel: %s\nMotor: %s\n' "$(cfg AI_LEVEL apagada)" "$(cfg AI_ENGINE ninguno)"
        msg_dim "Se cambian en una terminal con: odin ajustes"
        return 0
    fi
    while :; do
        engine="$(cfg AI_ENGINE)" name="sin elegir" state="" model="" where="" key="no hace falta"
        case "$(cfg AI_LEVEL apagada)" in consulta) level="Consulta: lee y contesta" ;; accion) level="Acción: lanza lo que aceptes" ;; *) level="Apagada: solo el manual" ;; esac
        if [[ -n "$engine" ]]; then
            IFS=$'\x1f' read -r _ name state key model where < <(_odin_ai listos "$engine")
            if [[ "$state" == 1 ]]; then state="${G_OK} listo"; else state="${G_BAD} $key"; fi
        fi
        permits="$(_odin_ai permisos 2>/dev/null | grep -c ' → ')"
        ui_menu "ODÍN · IA" "${where:+Los datos van a: $where}" \
            "Nivel|$level" "Motor|$name${state:+ · $state}" "Modelo|${model:-sin motor}" "Clave|$key" \
            "Probar|Una pregunta corta, con su tiempo y sus tokens" "Permisos|$permits autorizado(s)" "Volver|Salir de los ajustes de IA" || return 0
        case "$UI_CHOICE" in
            0) _odin_pick_level; continue ;;
            1) _odin_pick_engine; continue ;;
            2) if [[ -n "$engine" ]]; then _odin_pick_model; else _odin_pick_engine; fi; continue ;;
            3) printf '\n'
               case "$engine" in claude-api|deepseek) odin_key "$engine" ;;
                   claude|codex) msg_info "$name usa su propia sesión. Ábrelo una vez y entra con tu cuenta" ;;
                   local) msg_info "Ollama no usa clave" ;; *) msg_info "Elige antes un motor" ;; esac ;;
            4) printf '\n'; _odin_ai probar ;;
            5) printf '\n'; _odin_ai permisos ;;
            *) return 0 ;;
        esac
        ui_pause
    done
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
    local text=0 max=5 question manual=0 piped=0 rc
    local -a ODIN_CMD ODIN_WRITE ODIN_TEXT ODIN_FROM
    # Sola o con opciones; dentro de una pregunta es una palabra más
    if [[ "${1:-}" == demo ]] && { (( $# == 1 )) || [[ "$2" == -* ]]; }; then shift; demo_main odin "$@"; return $?; fi
    if (( $# == 1 )); then
        case "${1,,}" in
            nuevo|sigue|olvida|deshaz|probar) _odin_ai "${1,,}"; return $? ;;
            ajustes|settings) odin_settings; return $? ;;
        esac
    fi
    case "${1:-}" in
        permisos) if (( $# == 1 )) || [[ "$2" =~ ^(retira|quitar)$ ]]; then shift; _odin_ai permisos "$@"; return $?; fi ;;
        clave) if (( $# <= 3 )); then shift; odin_key "$@"; return $?; fi ;;
    esac
    while (( $# )); do
        case "$1" in
            -h|--help|help|ayuda) odin_help; return 0 ;;
            -t|--texto|--text) text=1; shift ;;
            -n) [[ "${2:-}" =~ ^[1-5]$ ]] || { msg_err "-n necesita un número del 1 al 5"; return 2; }
                max="$2" text=1 manual=1; shift 2 ;;
            --manual) manual=1; shift ;;
            -) piped=1 text=1; shift; break ;;
            --) shift; break ;;
            -*) msg_err "Opción desconocida: $1"; return 2 ;;
            *) break ;;
        esac
    done
    [[ -t 0 && -t 1 ]] || text=1
    question="$*"
    if (( piped )) && { (( manual )) || ! odin_ai_on; }; then
        msg_err "Para explicar una salida hace falta la IA. Actívala con: odin ajustes"; return 2
    fi
    if (( ! manual )) && odin_ai_on && [[ -n "${question//[[:space:]]/}" || $text == 0 || $piped == 1 ]]; then
        if (( piped )); then _odin_ai tuberia "$question"
        elif (( text )); then _odin_ai texto "$question"
        else _odin_ai charla "$question"; fi
        rc=$?
        # 10: no se ha podido o no se debe preguntar fuera. Sigue el buscador del manual
        (( rc == 10 )) || return "$rc"
        (( piped )) && return 1
    fi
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
