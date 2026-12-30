#!/usr/bin/env bash
# JANO: la línea temporal de un caso. Todo lo lleva lib/jano.py, también la
# pantalla (curses); aquí están la ayuda y el arranque.
[[ -n "${_URB_JANO_LOADED:-}" ]] && return 0
_URB_JANO_LOADED=1

jano_help() {
    cat <<'EOF'
urb jano — JANO · Forense (también: urb blue timeline, urb jan)

  Convierte lo que has importado en BLUE en una línea temporal de hechos: cada
  uno es una frase con su hora, su motivo y los registros de los que sale. Usa
  el workspace activo. No usa IA ni la red, y el original no se toca.

  jano --texto [--todo]        La línea temporal en texto (--todo: también el ruido)
  jano --texto --filtro maria  Solo los hechos que contienen esas palabras
  jano H-012                   Por qué llama la atención y de qué registros sale

  jano reloj [SRC-002 aplica|+120|0]   Corrige el reloj de una fuente (0 lo quita)
  jano nombra 10.0.0.5 PC-07   Pon nombre a una IP; sin nombre, lo quita
  jano historial               Los relojes y nombres que has cambiado, con fecha

  --tz +01:00                  Enseña las horas en esa zona (por defecto, UTC)

! llama la atención, siempre con su motivo     * marcado en un caso
«Podría ser» es una sugerencia: cuenta indicios y da otra explicación normal.
Los límites están en config/jano.conf y se cambian en ~/.config/urb-tools/jano.conf
EOF
}

jano_main() {
    local py
    case "${1:-}" in -h|--help|help|ayuda) jano_help; return 0 ;; esac
    py="$(svc_python)" || { msg_err "JANO necesita python3 (sudo apt install python3)."; return 127; }
    URB_BLUE_ROOT="$(cfg BLUE_DIR '~/urb-blue')" "$py" -B "$URB_HOME/lib/jano.py" "$@"
}
