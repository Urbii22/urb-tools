#!/usr/bin/env bash
# TÁRTARO: sesiones desechables y aisladas, comunes a RED, BLUE y GOD. Todo lo
# lleva lib/tartaro*.py; aquí están la ayuda, el menú y los datos del entorno.
[[ -n "${_URB_TARTARO_LOADED:-}" ]] && return 0
_URB_TARTARO_LOADED=1

tartaro_help() {
    ui_wrap <<'EOF'
urb tartaro — TÁRTARO · Aislamiento (también: urb red|blue|god isolate)

  Abre una sesión desechable para probar un script o abrir un archivo dudoso sin
  que vea los tuyos. Usa Podman sin root. Funciona sin IA.

  tartaro                       Menú
  tartaro check                 Qué falta para usarlo y cómo se arregla
  tartaro image                 Descarga y construye la imagen (una vez)
  tartaro open [ARCHIVO…]       Terminal aislada con una copia de esos archivos
  tartaro run [--in ARCHIVO] -- ORDEN
                                Ejecuta una orden y termina con su código
  tartaro list                  Sesiones y su estado
  tartaro export T-3fa9c1       Saca resultados de una sesión abierta
  tartaro clean                 Borra restos de sesiones interrumpidas
  tartaro demo                  Compruébalo con datos inventados

OPCIONES DE open Y run
  --profile closed              Sin red (de fábrica)
  --profile model               Solo puede preguntar a un modelo, con: modelo "…"
  --profile lab --allow IP:PUERTO   Solo esos destinos TCP. Repite --allow;
                                vale 10.10.10.5:80,443 o 10.10.10.5:1-1000
  --profile internet            Internet, sin Kali ni redes privadas. Pregunta
                                siempre y no admite archivos de casos
  --engine local                Motor del perfil model; si no, el de ODÍN
  --to CARPETA | lab | C-001    Adónde van los resultados
  --sensitive                   Trata la sesión como sensible

Dentro, tus archivos están en /entrada (solo lectura) y lo que dejes en /salida
se te ofrece al terminar. Lo demás se borra. Sin terminal delante, --to exporta
todo lo que haya en /salida.

Ejemplos:
  urb tartaro run --in raro.py --to lab -- python3 /entrada/raro.py
  urb tartaro run --profile lab --allow 10.10.10.5:1-1000 -- nmap -sT -Pn -p1-1000 10.10.10.5

Los límites se cambian con urb config set: TARTARO_MEMORY_MB, TARTARO_CPUS,
TARTARO_PROCS, TARTARO_MINUTES, TARTARO_TMP_MB, TARTARO_OUT_MB y
TARTARO_MODEL_REQUESTS.

No sirve para malware real: comparte el kernel con Kali. Para eso, una máquina
virtual aparte, sin red ni carpetas compartidas.
EOF
}

# _tartaro_py ARGUMENTOS… → la parte en Python, con los ajustes y el laboratorio activo
_tartaro_py() {
    local py key lab="" target=""
    local -a env=()
    py="$(svc_python)" || { msg_err "TÁRTARO necesita python3 (sudo apt install python3)."; return 127; }
    for key in AI_LEVEL AI_ENGINE AI_MODEL_CLAUDE_API AI_MODEL_DEEPSEEK AI_MODEL_CLAUDE AI_MODEL_CODEX AI_LOCAL_URL AI_LOCAL_MODEL AI_LOCAL_KEEP AI_TIMEOUT \
               TARTARO_MEMORY_MB TARTARO_CPUS TARTARO_PROCS TARTARO_MINUTES TARTARO_TMP_MB TARTARO_OUT_MB TARTARO_MODEL_REQUESTS; do
        env+=("$key=$(cfg "$key")")
    done
    if lab_resolve "$PWD" 2>/dev/null; then
        lab="$LAB_ROOT"; target="$(lab_target_get "$LAB_ROOT" 2>/dev/null)" || target=""
        # En la red de la sesión solo valen direcciones IP
        [[ "$target" =~ ^[0-9]+(\.[0-9]+){3}$ || "$target" =~ ^[0-9A-Fa-f:]+:[0-9A-Fa-f:]*$ ]] || target=""
    fi
    env "${env[@]}" URB_HOME="$URB_HOME" URB_LABS_ROOT="$(urb_labs_dir)" URB_BLUE_ROOT="$(urb_expand_path "$(cfg BLUE_DIR '~/urb-blue')")" \
        TARTARO_LAB="$lab" TARTARO_TARGET="$target" \
        TARTARO_PAINT="$T_TITLE|$T_KEY|$T_ACCENT|$T_DIM|$T_OK|$T_WARN|$T_BAD|$C_RESET" "$py" -B "$URB_HOME/lib/tartaro.py" "$@"
}

_tartaro_menu() {
    while :; do
        ui_menu "TÁRTARO · AISLAMIENTO" "Una terminal desechable que no ve tus archivos" \
            "Sin red|Para archivos y scripts dudosos" \
            "Laboratorio|Solo llega a los destinos que escribas" \
            "Modelo|Solo puede preguntar a un modelo de IA" \
            "Internet|Para descargar. Sin archivos de casos" \
            "Sesiones|Abiertas y anteriores" \
            "Comprobar|Qué falta y cómo se arregla" \
            "Limpiar|Restos de sesiones interrumpidas" || return 0
        printf '\n'
        case "$UI_CHOICE" in
            0) _tartaro_py open --ask ;;
            1) _tartaro_py open --profile lab --ask ;;
            2) _tartaro_py open --profile model --ask ;;
            3) _tartaro_py open --profile internet --ask ;;
            4) _tartaro_py list ;;
            5) _tartaro_py check ;;
            6) _tartaro_py clean ;;
        esac
        ui_pause
    done
}

tartaro_main() {
    ui_tool "${URB_PROFILE:-god}" '◆'
    case "${1:-}" in
        -h|--help|help|ayuda) tartaro_help ;;
        demo) shift; demo_main tartaro "$@" ;;
        '') if [[ -t 0 && -t 1 ]]; then _tartaro_menu; else tartaro_help; return 2; fi ;;
        *) _tartaro_py "$@" ;;
    esac
}
