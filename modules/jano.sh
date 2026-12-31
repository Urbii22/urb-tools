#!/usr/bin/env bash
# JANO: la línea temporal de un caso. Todo lo lleva lib/jano.py, también la
# pantalla (curses); aquí están la ayuda y el arranque.
[[ -n "${_URB_JANO_LOADED:-}" ]] && return 0
_URB_JANO_LOADED=1

jano_help() {
    ui_wrap <<'EOF'
urb jano — JANO · Forense (también: urb blue timeline, urb jan)

  Convierte lo que has importado en BLUE en una línea temporal de hechos: cada
  uno es una frase con su hora, su motivo y los registros de los que sale. Usa
  el workspace activo. No usa IA ni la red, y el original no se toca.

  jano                         La pantalla: ↑↓ moverse, Enter ver los originales,
                               ? el resto de teclas
  jano --texto [--todo]        La línea temporal en texto (--todo: también el ruido)
  jano --texto --filtro maria  Solo los hechos que contienen esas palabras
  jano H-012 [--todo]          Por qué llama la atención y de qué registros sale
                               (--todo: también las líneas o paquetes originales)

  Con un caso de BLUE abierto (el último, o el que digas con --caso C-001):
  jano marca H-012             Lo añade a la historia del caso, o lo quita
  jano normal H-012            Es actividad normal confirmada, o deja de serlo
  jano regla H-012 [nombre]    Crea una regla de VULCANO a partir del hecho
  jano acepta H-012            Acepta la sugerencia, siempre como hipótesis
  jano descarta H-012 "motivo"
  jano evidencia H-012         Guarda el hecho y sus líneas o paquetes originales
  jano wireshark H-012         Abre la captura en ese punto
  jano exporta [--output historia.md]   La historia del caso en Markdown

  jano reloj [SRC-002 aplica|+120|0]   Corrige el reloj de una fuente (0 lo quita)
  jano nombra 10.0.0.5 PC-07   Pon nombre a una IP; sin nombre, lo quita
  jano historial               Los relojes y nombres que has cambiado, con fecha

  --tz +01:00                  Enseña las horas en esa zona (por defecto, UTC)

! llama la atención, siempre con su motivo
* marcado en un caso     n actividad normal confirmada
«Podría ser» es una sugerencia: cuenta indicios y da otra explicación normal.
  jano demo                    Compruébalo con datos inventados

Los límites están en config/jano.conf y se cambian en ~/.config/urb-tools/jano.conf
EOF
}

jano_main() {
    case "${1:-}" in -h|--help|help|ayuda) jano_help; return 0 ;; demo) shift; demo_main jano "$@"; return $? ;; esac
    blue_python JANO jano.py "$@"
}

# blue_python NOMBRE FICHERO ARGUMENTOS… → una herramienta de BLUE con pantalla propia
blue_python() {
    local py name="$1" file="$2"; shift 2
    py="$(svc_python)" || { msg_err "$name necesita python3 (sudo apt install python3)."; return 127; }
    # Colores del entorno BLUE, o los de tu tema si tienes otro
    local URB_JANO_COLOR=1 line
    [[ "${URB_COLOR_ON:-1}" == 1 ]] || URB_JANO_COLOR=0
    while IFS= read -r line; do
        [[ "$line" =~ ^(URB_C_[A-Z0-9]+)=([0-9]{1,3})$ ]] && export "${BASH_REMATCH[1]}=${BASH_REMATCH[2]}"
    done < <(cat "$URB_HOME/godmode/themes/urb.theme" "$URB_HOME/godmode/themes/blue.theme" 2>/dev/null)
    URB_PROFILE=blue urb_appearance
    export URB_JANO_COLOR
    URB_BLUE_ROOT="$(cfg BLUE_DIR '~/urb-blue')" "$py" -B "$URB_HOME/lib/$file" "$@"
}
