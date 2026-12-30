#!/usr/bin/env bash
# ARIADNA: el mapa de una auditoría. Los datos los lleva lib/ariadna.py; aquí
# están la orden y la pantalla. No ataca ni lanza nada contra el objetivo.
[[ -n "${_URB_ARIADNA_LOADED:-}" ]] && return 0
_URB_ARIADNA_LOADED=1

ariadna_help() {
    cat <<'EOF'
urb ariadna — ARIADNA · Campaña (también: urb red campaign, urb ari)

  El mapa de tu auditoría: equipos y puertos de nmap, páginas de recon web,
  hallazgos y lo que apuntas a mano. Usa el laboratorio activo. No ataca nada.

  ariadna                      Enseña el mapa
  ariadna F-003                Va al paso que dio ese hallazgo (o 80, 80/login, P-002)
  ariadna --texto [--todo]     El mapa en texto (--todo: también lo descartado)
  ariadna caminos              Lo que queda por probar, lo último primero

  ariadna paso "texto" [--en 80] [--resultado funciona|falla|pendiente]
          [--nota "…"] [--hallazgo F-003] [--acceso "admin"]
  ariadna resultado 80/login funciona|falla|pendiente ["nota"] [--acceso "admin"]
  ariadna descarta 22 "motivo"     Quita un camino y guarda por qué
  ariadna recupera 22              Lo devuelve al mapa

  ariadna alcance              Qué está permitido, quién autoriza y hasta cuándo
  ariadna alcance --permitir "10.0.0.0/24, app.local" --autoriza "…" --hasta 2027-01-31
  ariadna exporta [--output f.md]  Guarda el mapa en Markdown

● funcionó o visto   ○ no funcionó   ◌ sin probar
Si apuntas un acceso nuevo, vuelve a proponer lo que falló antes en ese equipo.
Lo que está fuera del alcance se ve, pero no se puede tocar. Necesita python3.
EOF
}

_ari_py() {
    local py command="$1"; shift
    py="$(svc_python)" || { msg_err "ARIADNA necesita python3 (sudo apt install python3)."; return 127; }
    "$py" -B "$URB_HOME/lib/ariadna.py" "$command" "$LAB_ROOT" "$@"
}

# Pone al día el inventario de nmap. En un subproceso: el bloqueo del
# laboratorio usa sus propios traps y quitaría los de la pantalla.
_ari_refresh() { ( svc_refresh "$LAB_ROOT" >/dev/null 2>&1 || { printf '%s' "$SVC_ERR"; exit 1; } ); }

_ari_result_word() {
    case "${1,,}" in
        funciona|funcionó|funciono|ok|sí|si) ARI_RESULT=funciona ;;
        falla|falló|fallo|no) ARI_RESULT=falla ;;
        pendiente|"sin probar") ARI_RESULT=pendiente ;;
        *) msg_err "El resultado es funciona, falla o pendiente (no '$1')."; return 2 ;;
    esac
}

ariadna_main() {
    local action="${1:-}" paths=0 ref="" ARI_RESULT
    local -a opt=()
    case "$action" in -h|--help|help|ayuda) ariadna_help; return 0 ;; esac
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
    esac
    while (( $# )); do
        case "$1" in
            -t|--texto|--text) ;;
            --todo|--all) opt+=(--all) ;;
            -*) msg_err "Opción desconocida: $1"; return 2 ;;
            *) [[ -z "$ref" ]] || { msg_err "Sobra: $1"; return 2; }; ref="$1" ;;
        esac
        shift
    done
    _ari_refresh >/dev/null
    if [[ -n "$ref" ]]; then _ari_py show "--id=$ref"; return $?; fi
    urb_is_utf8 || opt+=(--ascii)
    (( paths )) && opt+=(--paths)
    _ari_py text "${opt[@]}"
}
