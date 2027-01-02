#!/usr/bin/env bash
# VULCANO: la fragua de reglas. Todo lo lleva lib/vulcano.py, también la
# pantalla; aquí están la ayuda y el arranque.
[[ -n "${_URB_VULCANO_LOADED:-}" ]] && return 0
_URB_VULCANO_LOADED=1

vulcano_help() {
    ui_wrap <<'EOF'
urb vulcano — VULCANO · Reglas (también: urb blue rules, urb vul)

  Crea una regla de detección y la prueba contra casos malos y contra tráfico
  normal antes de fiarte de ella. Probar no crea alertas. Usa el workspace
  activo de BLUE. No usa IA ni la red.

  vulcano                      La pantalla: Enter abrir, n nueva, ? ayuda
  vulcano --texto              Todas las reglas y su estado
  vulcano NOMBRE [--texto]     Una regla con sus aciertos y falsas alarmas

  vulcano nueva NOMBRE campo=valor… [--veces 20 --segundos 60] [--agrupa ip]
                               Sin --veces, una vez basta para que salte
  vulcano cambia NOMBRE …      Igual; sube la versión. campo= quita ese campo
  vulcano prueba NOMBRE        Guarda el resultado de la prueba de esta versión
  vulcano activa NOMBRE        Desde ahora crea alertas con: urb blue detect run
  vulcano desactiva NOMBRE     (--sin-probar activa un borrador)
  vulcano normal SRC-001       Esa fuente es toda tráfico normal, o deja de serlo
  vulcano sigma NOMBRE [--output regla.yml]   La exporta para tu SIEM
  vulcano demo                 Compruébalo con datos inventados

Campos: fuente (windows, linux, web o pcap), evento, equipo, usuario, ip,
resultado, destino, puerto, dominio, metodo, ruta, codigo, bytes_salida,
bytes_entrada, agente y mensaje. Varios valores van con comas, * es cualquier
texto y los números admiten 'codigo>=500' (entre comillas).
Ejemplo: vulcano nueva web-errores fuente=web 'codigo>=500' --veces 20 --segundos 60

Las muestras salen de JANO: lo marcado en un caso (m) es lo malo y lo confirmado
como normal (n) es lo bueno. Lo que nadie ha revisado se cuenta aparte.

Tus reglas están en ~/.config/urb-tools/rules, una por archivo TOML.
EOF
}

vulcano_main() {
    case "${1:-}" in -h|--help|help|ayuda) vulcano_help; return 0 ;; demo) shift; demo_main vulcano "$@"; return $? ;; esac
    blue_python VULCANO vulcano.py "$@"
}
