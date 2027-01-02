#!/usr/bin/env bash
# =============================================================================
#  modules/demo.sh — urb demo: comprueba cada herramienta con datos inventados
#  Todo ocurre en una carpeta temporal con su propio HOME, que se borra al salir.
#  La demo usa los comandos normales de URB: si algo falla aquí, falla de verdad.
# =============================================================================
[[ -n "${_URB_DEMO_LOADED:-}" ]] && return 0
_URB_DEMO_LOADED=1

DEMO_TOOLS=(mimir odin ariadna jano vulcano tartaro)

demo_help() {
    ui_wrap <<'EOF'
urb demo — comprueba las herramientas nuevas con datos inventados

  urb demo                 Comprueba todas y te deja abrir la que quieras
  urb jano demo            Solo una (también mimir, odin, ariadna, vulcano
                           y tartaro)
  urb demo --comprobar     Solo las comprobaciones, sin abrir nada
                           (también: urb jano demo --comprobar)

Cada línea dice qué se ha comprobado: ✔ va bien, ✘ falla y - no se ha podido
probar, con lo que falta por instalar. Después se abre una terminal de URB con
los datos ya cargados y la primera orden escrita, para que la pruebes a mano.
Se sale con 'exit'.

No toca tus casos, laboratorios, notas ni historial: usa una carpeta temporal
que se borra al salir. La web de prueba de ARIADNA solo escucha en tu equipo.
Código de salida: 0 si todo va bien, 1 si algo falla.
EOF
}

# --- Entorno aislado --------------------------------------------------------------
# _demo_run ORDEN… → la lanza con el HOME de la demo y solo las variables necesarias
_demo_run() {
    local v
    local -a e=("HOME=$DEMO_HOME" "XDG_CONFIG_HOME=$DEMO_HOME/.config" "XDG_DATA_HOME=$DEMO_HOME/.local/share"
        "PATH=$URB_HOME/bin:$PATH" "TERM=${TERM:-dumb}" "TMPDIR=$DEMO_DIR/tmp" "TMUX_TMPDIR=$DEMO_DIR/tmux" "URB_DEMO=1")
    for v in LANG LC_ALL LC_CTYPE COLORTERM NO_COLOR USER LOGNAME SHELL DISPLAY WAYLAND_DISPLAY XDG_RUNTIME_DIR \
             URB_PYTHON URB_TSHARK URB_WIRESHARK URB_ASCII URB_NO_ANIM; do
        [[ -n "${!v:-}" ]] && e+=("$v=${!v}")
    done
    v="${XAUTHORITY:-$HOME/.Xauthority}"; [[ -f "$v" ]] && e+=("XAUTHORITY=$v")
    ( cd "$DEMO_HOME" && exec env -i "${e[@]}" "$@" )
}

_demo_py() { "$DEMO_PY" -B "$URB_HOME/lib/demo_data.py" "$@" 2>&1; }

# _demo_home NOMBRE → HOME nuevo, solo con tu tema de colores
_demo_home() {
    DEMO_HOME="$DEMO_DIR/$1"
    rm -rf -- "$DEMO_HOME"
    mkdir -p "$DEMO_HOME/.config/urb-tools" "$DEMO_HOME/.local/share"
    : >"$DEMO_HOME/.zshrc"
    cp -r -- "${XDG_CONFIG_HOME:-$HOME/.config}"/urb-tools/theme* "$DEMO_HOME/.config/urb-tools/" 2>/dev/null
    return 0
}

_demo_clean() {
    local s
    [[ -n "${DEMO_WEB_PID:-}" ]] && kill "$DEMO_WEB_PID" 2>/dev/null && wait "$DEMO_WEB_PID" 2>/dev/null
    [[ "${DEMO_DIR:-}" == */urb-demo.?????? && -d "$DEMO_DIR" && ! -L "$DEMO_DIR" ]] || return 0
    # Sesiones de tmux abiertas dentro de la demo: solo las de su carpeta
    for s in "$DEMO_DIR"/tmux/tmux-*/*; do [[ -S "$s" ]] && tmux -S "$s" kill-server 2>/dev/null; done
    rm -rf -- "$DEMO_DIR"
}

# --- Comprobaciones ---------------------------------------------------------------
# _d ORDEN… → lanza urb en la demo y deja la salida en OUT y el código en RC
_d() {
    DEMO_CMD="urb $*"
    OUT="$(LC_ALL=C.UTF-8 _demo_run "$URB_HOME/bin/urb" --no-color "$@" 2>&1 </dev/null)"; RC=$?
}
_ok() { _d "$@"; (( RC == 0 )) || { DEMO_WHY="'$DEMO_CMD' termina con código $RC"; return 1; }; }
_has() {
    local t
    for t in "$@"; do [[ "$OUT" == *"$t"* ]] || { DEMO_WHY="'$DEMO_CMD' no enseña «$t»"; return 1; }; done
}
_hasnt() { [[ "$OUT" != *"$1"* ]] || { DEMO_WHY="'$DEMO_CMD' enseña «$1» y no debería"; return 1; }; }
_skip() { DEMO_WHY="$*"; return 77; }
# _demo_id PREFIJO "texto" → REPLY: identificador de la primera línea de OUT con ese texto
_demo_id() {
    local line
    while IFS= read -r line; do
        [[ "$line" == *"$2"* && "$line" =~ $1-[0-9]+ ]] && { REPLY="${BASH_REMATCH[0]}"; return 0; }
    done <<<"$OUT"
    DEMO_WHY="'$DEMO_CMD' no enseña «$2»"; return 1
}

_step() {
    local title="$1" rc; shift
    DEMO_WHY="" OUT="" DEMO_CMD=""
    "$@"; rc=$?
    case "$rc" in
        0)  DEMO_PASS=$(( DEMO_PASS + 1 )); printf '  %s✔%s %s\n' "$T_OK" "$C_RESET" "$title" ;;
        77) DEMO_SKIP=$(( DEMO_SKIP + 1 )); printf '  %s-%s %s\n      %s%s%s\n' "$T_WARN" "$C_RESET" "$title" "$T_DIM" "$DEMO_WHY" "$C_RESET" ;;
        *)  DEMO_FAIL=$(( DEMO_FAIL + 1 )); printf '  %s✘ %s%s\n      %s\n' "$T_BAD" "$title" "$C_RESET" "${DEMO_WHY:-no ha salido como se esperaba}"
            [[ -n "$OUT" ]] && tail -n 8 <<<"$OUT" | cut -c1-160 | sed 's/^/      | /' ;;
    esac
}

# --- JANO ---------------------------------------------------------------------------
_demo_shark() { [[ -n "${URB_TSHARK:-}" ]] || has_cmd tshark || _skip "falta tshark: sudo apt install tshark"; }
_demo_capture() { "$DEMO_PY" -B "$URB_HOME/lib/demo_captures.py" "$@" 2>&1; }

_demo_jano_prepare() {
    _demo_py accesos "$DEMO_HOME/auth.log"
    _demo_capture registro "$DEMO_HOME/access.log" 90
    _demo_capture web "$DEMO_HOME/web.pcap"
    _demo_capture incidente "$DEMO_HOME/incidente.pcap"
}
_demo_jano_old() {
    _ok blue workspace new antiguo || return 1
    local dir="$DEMO_HOME/urb-blue/antiguo"
    OUT="$(_demo_py antigua "$dir/blue.sqlite3")" || return 1
    _ok blue status && _has 'Events: 5' || return 1
    compgen -G "$dir/blue.sqlite3.v1-*.bak" >/dev/null || { DEMO_WHY="no ha dejado la copia de antes del cambio"; return 1; }
}
_demo_jano_logs() {
    _ok blue workspace new incidente && _ok blue ingest linux auth.log && _ok jano --texto &&
        _has '12 accesos fallidos a srv desde 203.0.113.9 (root)' 'root inicia sesión en srv desde 203.0.113.9 tras 12 fallos' 'podría ser' 'o también'
}
_demo_jano_capture() {
    _demo_shark || return
    _ok blue ingest pcap incidente.pcap && _ok jano --texto &&
        _has 'PC-07 conecta con actualiza-app.example:443 cada 60 s' '12 MB'
}
_demo_jano_detail() {
    _ok jano --texto && _demo_id H 'tras 12 fallos' && _ok jano "$REPLY" --todo &&
        _has 'Sale de 13 registros' 'Accepted password for root'
}
_demo_jano_case() {
    _ok blue cases new 'Acceso raro a srv' && _ok jano --texto && _demo_id H 'tras 12 fallos' || return 1
    local h="$REPLY"
    _ok jano marca "$h" && _ok jano acepta "$h" && _ok jano evidencia "$h" && _ok jano exporta --output historia.md || return 1
    OUT="$(<"$DEMO_HOME/historia.md")"
    _has 'tras 12 fallos' 'ipótesis'
}
_demo_jano_iocs() {
    printf '203.0.113.9\n' >"$DEMO_HOME/lista.txt"
    _ok blue iocs add lista.txt && _ok jano --texto && _has '203.0.113.9, en tu lista, entra en srv' &&
        _demo_id H 'en tu lista, entra' && _ok jano "$REPLY" && _has 'lista.txt'
}
_demo_jano_quiet() {
    _demo_shark || return
    _demo_capture normal "$DEMO_HOME/normal.pcap"
    _ok blue workspace new normal && _ok blue ingest pcap normal.pcap && _ok jano --texto && _has 'PC-07' && _hasnt ' ! '
}
_demo_jano_clock() {
    _demo_shark || return
    _ok blue workspace new web && _ok blue ingest pcap web.pcap && _ok blue ingest web access.log && _ok jano reloj &&
        _ok jano reloj SRC-002 aplica && _has '-90 s' && _ok jano --texto && _has 'WEB+PCAP'
}
_demo_jano_wireshark() {
    [[ -n "${URB_WIRESHARK:-}" ]] || has_cmd wireshark || { _skip "falta wireshark: sudo apt install wireshark"; return; }
    _demo_shark || return
    _skip "pruébalo a mano: en la pantalla, sobre un hecho [PCAP], pulsa w"
}
_demo_jano_steps() {
    _demo_jano_prepare
    _step 'Un workspace de la 1.0 se abre con sus datos y deja una copia' _demo_jano_old
    _step 'Logs: 12 fallos y un acceso, con su motivo y otra explicación' _demo_jano_logs
    _step 'Captura: un equipo llama cada 60 s y sube 12 MB' _demo_jano_capture
    _step 'De un hecho se vuelve a las líneas originales' _demo_jano_detail
    _step 'Caso: marcar, aceptar, guardar evidencia y exportar' _demo_jano_case
    _step 'Lista propia de IP: avisa cuando aparece una' _demo_jano_iocs
    _step 'Una hora de tráfico normal no da ningún aviso' _demo_jano_quiet
    _step 'Corrige un reloj 90 s adelantado y une captura y log web' _demo_jano_clock
    _step 'Abrir un hecho en Wireshark' _demo_jano_wireshark
}
_demo_jano_hand() {
    DEMO_PROFILE=blue DEMO_FIRST=jano
    _demo_jano_prepare
    if _demo_shark; then
        _ok blue workspace new web && _ok blue ingest pcap web.pcap && _ok blue ingest web access.log || return 1
    fi
    _ok blue workspace new incidente && _ok blue ingest linux auth.log || return 1
    if _demo_shark; then _ok blue ingest pcap incidente.pcap || return 1; fi
    _ok blue cases new 'PC-07 se comporta raro' || return 1
    DEMO_GUIDE="jano
   Verás un acceso tras 12 fallos y un equipo que llama cada 60 s.
   Enter ver · m marcar · a aceptar · e evidencia · s exportar
   w Wireshark · ? ayuda · q salir
workspace use web
jano
   Abajo avisa de un reloj adelantado: pulsa r y contesta s.
   Los hechos pasan a poner WEB+PCAP."
}

# --- VULCANO ------------------------------------------------------------------------
_demo_vulcano_prepare() {
    _demo_py webs "$DEMO_HOME/ataque.log" "$DEMO_HOME/normal.log"
    _ok blue workspace new reglas && _ok blue ingest web ataque.log && _ok blue ingest web normal.log &&
        _ok blue cases new 'Buscan páginas a ciegas'
}
_demo_vulcano_alerts() { _ok blue alerts; [[ "$(grep -c '^A-' <<<"$OUT")" == "$1" ]] || { DEMO_WHY="debería haber $1 alertas"; return 1; }; }
_demo_vulcano_rule() {
    _demo_vulcano_prepare && _ok jano --texto && _demo_id H '203.0.113.9' || return 1
    _ok jano marca "$REPLY" && _ok vulcano normal SRC-002 && _ok jano regla "$REPLY" buscan-paginas && _has 'codigo = 404' &&
        _ok vulcano buscan-paginas && _has 'salta a los'
}
_demo_vulcano_number() {
    _ok vulcano cambia buscan-paginas --veces 10 --segundos 60 && _has '1/1 malos   1 falsa' &&
        _ok vulcano cambia buscan-paginas --veces 20 && _has '✔ no salta' '0 falsas'
}
_demo_vulcano_draft() {
    _d vulcano activa ssh-fallos; (( RC == 1 )) && _has 'es un borrador' || { DEMO_WHY="${DEMO_WHY:-ha activado un borrador}"; return 1; }
    _ok vulcano prueba buscan-paginas && _has 'Estado: probada' && _demo_vulcano_alerts 0
}
_demo_vulcano_active() {
    _ok vulcano activa buscan-paginas && _ok blue detect run && _has '1 created' && _demo_vulcano_alerts 1 && _has 'buscan-paginas v3' || return 1
    # Cambiar la regla no toca la alerta, ni la versión que está activa
    _ok vulcano cambia buscan-paginas --veces 50 && _ok blue detect run && _has '0 created' && _demo_vulcano_alerts 1 && _has 'buscan-paginas v3'
}
_demo_vulcano_once() {
    _ok vulcano prueba web-archivos-delicados && _ok vulcano web-archivos-delicados && _has 'con una vez basta' '✔ no salta'
}
_demo_vulcano_sigma() {
    _ok vulcano sigma web-404-masivos --output regla.yml || return 1
    OUT="$(<"$DEMO_HOME/regla.yml")"; _has 'sc-status: 404' 'type: event_count' 'gte: 20'
}
_demo_vulcano_steps() {
    _step 'De un hecho de JANO sale una regla, y salta con él' _demo_vulcano_rule
    _step 'Al cambiar el número se ven aciertos y falsas alarmas' _demo_vulcano_number
    _step 'Un borrador no se activa, y probar no crea alertas' _demo_vulcano_draft
    _step 'Activa crea la alerta; cambiar la regla no la altera' _demo_vulcano_active
    _step 'Reglas en las que una vez basta' _demo_vulcano_once
    _step 'Se exporta en Sigma' _demo_vulcano_sigma
}
_demo_vulcano_hand() {
    DEMO_PROFILE=blue DEMO_FIRST='vulcano web-404-masivos'
    _demo_vulcano_prepare && _ok jano --texto && _demo_id H '203.0.113.9' && _ok jano marca "$REPLY" && _ok vulcano normal SRC-002 || return 1
    DEMO_GUIDE="vulcano web-404-masivos
   ◄ ► cambia el número: con 10 salta también con tráfico normal.
   ↓ hasta una muestra y Enter: qué la hizo saltar.
   p guarda la prueba · a la activa · s Sigma · q volver
detect run
   Ahora sí crea la alerta. Mírala con: alerts
jano
   Sobre un hecho, v crea una regla con él."
}

# --- TÁRTARO --------------------------------------------------------------------------
_demo_tartaro_ready() {
    _d tartaro check
    (( RC == 0 )) || _skip "falta prepararlo. Mira qué con: urb tartaro check"
}
_demo_tartaro_prepare() {
    mkdir -p "$DEMO_HOME/resultados"
    printf '%s\n' 'import os, socket' 'print("carpetas personales:", os.listdir("/home"))' \
        'try: socket.create_connection(("192.0.2.1", 80), 3); print("hay red")' 'except OSError as e: print("red:", e.strerror)' \
        'try: open("/entrada/raro.py", "a"); print("he cambiado el original")' 'except OSError: print("no puedo cambiar el original")' \
        'open("/salida/informe.txt", "w").write("informe inventado\n")' 'os.symlink("/etc/passwd", "/salida/enlace")' >"$DEMO_HOME/raro.py"
}
_demo_tartaro_closed() {
    _demo_tartaro_ready || return
    _demo_tartaro_prepare; DEMO_HASH="$(sha256sum <"$DEMO_HOME/raro.py")"
    _ok tartaro run --in "$DEMO_HOME/raro.py" --to "$DEMO_HOME/resultados" -- python3 /entrada/raro.py &&
        _has 'carpetas personales: []' 'red: Network is unreachable' 'no puedo cambiar el original' || return 1
    [[ "$(sha256sum <"$DEMO_HOME/raro.py")" == "$DEMO_HASH" ]] || { DEMO_WHY="el archivo original ha cambiado"; return 1; }
}
_demo_tartaro_out() {
    _demo_tartaro_ready || return
    [[ "$(cat "$DEMO_HOME/resultados/informe.txt" 2>/dev/null)" == 'informe inventado' ]] || { DEMO_WHY="no ha salido informe.txt"; return 1; }
    [[ ! -e "$DEMO_HOME/resultados/enlace" && ! -L "$DEMO_HOME/resultados/enlace" ]] || { DEMO_WHY="ha salido un enlace"; return 1; }
    grep -qs "$(sha256sum <"$DEMO_HOME/resultados/informe.txt" | cut -d' ' -f1)" "$DEMO_HOME"/resultados/tartaro-T-*.json || { DEMO_WHY="falta el hash en la nota de procedencia"; return 1; }
}
_demo_tartaro_limits() {
    _demo_tartaro_ready || return
    _d tartaro run -- python3 -c 'bytearray(900 * 1024 * 1024)'
    (( RC != 0 )) && _has 'ha superado los 512 MB'
}
_demo_tartaro_gone() {
    _demo_tartaro_ready || return
    _ok tartaro list && _has '| cerrada' && _hasnt 'abierta' && _ok tartaro clean && _has 'No hay restos'
}
_demo_tartaro_steps() {
    _step 'Un script raro no ve tus archivos, la red ni cambia el original' _demo_tartaro_closed
    _step 'Sale el resultado con su hash, y un enlace no' _demo_tartaro_out
    _step 'Si se come la memoria, se para él y no Kali' _demo_tartaro_limits
    _step 'Al terminar no queda nada abierto' _demo_tartaro_gone
}
_demo_tartaro_hand() {
    DEMO_PROFILE=red DEMO_FIRST='tartaro open raro.py'
    _demo_tartaro_prepare
    DEMO_GUIDE="tartaro open raro.py
   Lee las comprobaciones y pulsa Enter. Dentro:
   python3 /entrada/raro.py
   ls /home ; curl https://example.com
   exit, y elige qué resultado te quedas.
tartaro list
   La sesión sale cerrada y sin restos."
}

# --- MÍMIR ----------------------------------------------------------------------------
_demo_mimir_prepare() {
    mkdir -p "$DEMO_HOME/master" "$DEMO_HOME/.local/share/urb-tools/mimir" "$DEMO_HOME/.local/share/urb-tools/productivity/_general/Notes"
    _demo_py memoria "$DEMO_HOME/.local/share/urb-tools/mimir/pendiente" "$DEMO_HOME/master"
    printf '# Audio\nCon -vn se quita el vídeo\n' >"$DEMO_HOME/.local/share/urb-tools/productivity/_general/Notes/audio.md"
    _ok tasks add 'convertir las clases a audio'
}
# Teclea líneas en una Zsh de URB de verdad, sin tmux
_demo_type() {
    has_cmd zsh || { _skip "falta zsh: sudo apt install zsh"; return; }
    has_cmd script || { _skip "falta script: sudo apt install bsdutils"; return; }
    DEMO_CMD="zsh de URB"
    OUT="$(printf '%s\n' "$@" exit | _demo_run env ZDOTDIR="$URB_HOME/godmode/zsh" URB_GOD_DIR="$URB_HOME/godmode" URB_HOME="$URB_HOME" \
        URB_PROFILE=god URB_PROFILE_TAG=GOD URB_GOD_GREETED=1 TERM=xterm timeout 30 script -qfec 'zsh -i' /dev/null 2>&1)" ||
        { DEMO_WHY="la terminal de URB no ha respondido"; return 1; }
}
_demo_mimir_find() {
    _ok mimir ffmpeg && _has 'ffmpeg -i clase.mkv -vn audio.mp3' '~/master' || return 1
    # Lo que funcionó va antes que lo que falló
    [[ "${OUT%%-vn*}" != *'mkv audio.mp3'* ]] || { DEMO_WHY="el comando que falló sale antes que el que funcionó"; return 1; }
}
_demo_mimir_notes() { _ok mimir video && _has 'Con -vn se quita el vídeo' && _ok mimir clases && _has 'convertir las clases a audio'; }
_demo_mimir_record() {
    _demo_type 'cd master' 'echo apuntado-demo' ' echo oculto-demo' 'export API_TOKEN=abc123' || return
    _ok mimir apuntado-demo && _has 'echo apuntado-demo' '~/master' || return 1
    _d mimir oculto-demo; (( RC == 1 )) || { DEMO_WHY="ha apuntado un comando que empezaba por espacio"; return 1; }
    _d mimir API_TOKEN; (( RC == 1 )) || { DEMO_WHY="ha apuntado un comando con una clave"; return 1; }
}
_demo_mimir_pause() {
    _ok mimir pausa || return 1
    _demo_type 'echo en-pausa-demo' || return
    _ok mimir reanuda || return 1
    _d mimir en-pausa-demo; (( RC == 1 )) || { DEMO_WHY="ha apuntado estando en pausa"; return 1; }
}
_demo_mimir_favorite() {
    _ok mimir tar && _demo_id M 'entrega.tar.gz' || return 1
    local id="$REPLY"
    _ok mimir favorito "$id" && _ok mimir && _demo_id M 'M-' || return 1
    [[ "$REPLY" == "$id" ]] || { DEMO_WHY="el favorito no sale el primero"; return 1; }
    _ok mimir borra "$id" || return 1
    _d mimir entrega.tar.gz; (( RC == 1 )) || { DEMO_WHY="el comando borrado sigue saliendo"; return 1; }
}
_demo_mimir_steps() {
    _demo_mimir_prepare
    _step 'Encuentra un comando de hace semanas y su carpeta' _demo_mimir_find
    _step 'Busca también en notas y tareas, sin importar las tildes' _demo_mimir_notes
    _step 'Apunta lo que lanzas, menos lo privado y las claves' _demo_mimir_record
    _step 'En pausa no apunta nada' _demo_mimir_pause
    _step 'Los favoritos salen primero y se puede borrar' _demo_mimir_favorite
}
_demo_mimir_hand() {
    DEMO_FIRST='mimir ffmpeg'
    _demo_mimir_prepare || return 1
    DEMO_GUIDE="mimir ffmpeg
   Uno funcionó y el otro no. Enter lo deja escrito sin lanzarlo.
   Vuelve a entrar y pulsa i: te lleva a la carpeta donde lo usaste.
mimir
   Todo lo reciente. f favorito · x borrar · / buscar · ? ayuda · q salir
echo hola
mimir hola
   Lo que lanzas aquí también queda apuntado."
}

# --- ODÍN -------------------------------------------------------------------------------
_demo_odin_ask() { _ok odin -n 1 "$1" && _has "$2"; }
_demo_odin_none() {
    _d odin asdf qwerty; (( RC == 1 )) || { DEMO_WHY="responde algo a una pregunta sin sentido"; return 1; }
    # shellcheck disable=SC2016  # es texto: no debe ejecutarse
    _d odin 'escanear $(touch pwned) `touch pwned`'
    [[ ! -e "$DEMO_HOME/pwned" ]] || { DEMO_WHY="ha ejecutado parte de la pregunta"; return 1; }
}
_demo_odin_steps() {
    _step '«comparar dos escaneos»' _demo_odin_ask 'comparar dos escaneos' 'urb red scans diff'
    _step '«qué pruebas tiene F-003»: entiende el identificador' _demo_odin_ask 'qué pruebas tiene F-003' 'urb red findings show F-003'
    _step '«cómo lancé ffmpeg la otra vez»: te lleva a MÍMIR' _demo_odin_ask 'cómo lancé ffmpeg la otra vez' 'urb mimir ffmpeg'
    _step '«abrir la captura»: te lleva a JANO' _demo_odin_ask 'abrir la captura' 'urb jano wireshark'
    _step 'Si no lo sabe lo dice, y nunca ejecuta la pregunta' _demo_odin_none
}
_demo_odin_hand() {
    DEMO_FIRST='odin comparar dos escaneos'
    DEMO_GUIDE="odin comparar dos escaneos
   Enter o un número deja la respuesta escrita, sin lanzarla. m manual · q salir
odin qué pruebas tiene F-003
odin
   Pregunta lo que quieras con tus palabras. Enter vacío sale.
   Aquí busca en el manual, sin IA. Para conversar, sal y usa: odin ajustes"
}

# --- ARIADNA ------------------------------------------------------------------------------
_demo_ariadna_prepare() {
    local i file="$DEMO_DIR/puerto"
    if [[ -z "$DEMO_WEB_PID" ]]; then
        "$DEMO_PY" -B "$URB_HOME/lib/demo_data.py" web "$file" </dev/null >/dev/null 2>&1 & DEMO_WEB_PID=$!
        for (( i = 0; i < 50; i++ )); do [[ -s "$file" ]] && break; sleep 0.1; done
        [[ -s "$file" ]] || { DEMO_WHY="no arranca la web de prueba"; return 1; }
        DEMO_PORT="$(<"$file")"
    fi
    _ok red lab new demo --target 127.0.0.1
}
_demo_ariadna_scan() {
    local dir="$DEMO_HOME/urb-labs/demo/scans"
    if has_cmd nmap; then _ok scan 127.0.0.1 -p "$DEMO_PORT" -o "$dir" || return 1
    else _demo_py escaneo "$dir/127.0.0.1_default_20261112-100000.xml" "$DEMO_PORT"; fi
    _ok ariadna --texto && _has "$DEMO_PORT/tcp" '[S-001'
}
_demo_ariadna_web() {
    _ok red recon web --rate 20 && _has 'W-001' && _ok ariadna --texto && _has '/login  formulario' '/subir' '/admin'
}
_demo_ariadna_steps_and_paths() {
    _ok ariadna paso 'subir una shell' --en "$DEMO_PORT" --resultado falla --nota 'pide sesión' && _has 'P-001' &&
        _ok ariadna caminos && _hasnt 'P-001' &&
        _ok ariadna paso 'entrar con la clave por defecto' --en "$DEMO_PORT" --acceso admin &&
        _ok ariadna caminos && _has 'P-001' 'ahora tienes acceso'
}
_demo_ariadna_scope() {
    _ok ariadna alcance --permitir 127.0.0.1 --autoriza 'Demo de URB' --hasta 2099-12-31 && _ok ariadna alcance && _has '127.0.0.1' 'Demo de URB' || return 1
    _d red recon quick --target 192.0.2.1 --dry-run; _has 'alcance'
}
_demo_ariadna_report() {
    _ok red findings add 'Clave por defecto' && _ok red report preview --map && _has 'Mapa de la auditoría' 'Findings without evidence: F-001' &&
        _ok ariadna exporta --output mapa.md || return 1
    OUT="$(<"$DEMO_HOME/mapa.md")"; _has 'entrar con la clave por defecto'
}
_demo_ariadna_steps() {
    _demo_ariadna_prepare || { _step 'Preparar el laboratorio' false; return; }
    if has_cmd nmap; then _step 'nmap de verdad contra una web de tu equipo: sale en el mapa' _demo_ariadna_scan
    else _step 'Un escaneo guardado sale en el mapa (no tienes nmap)' _demo_ariadna_scan; fi
    _step 'recon web encuentra las páginas y los formularios' _demo_ariadna_web
    _step 'Lo que falló vuelve cuando consigues un acceso' _demo_ariadna_steps_and_paths
    _step 'Alcance: lo guarda y avisa si te sales' _demo_ariadna_scope
    _step 'Informe con el mapa y aviso de hallazgos sin evidencia' _demo_ariadna_report
}
_demo_ariadna_hand() {
    DEMO_PROFILE=red DEMO_FIRST=ariadna
    _demo_ariadna_prepare && _demo_ariadna_scan && _ok red recon web --rate 20 || return 1
    DEMO_GUIDE="ariadna
   La primera vez pregunta el alcance: Enter tres veces.
   Enter sobre una página apunta el resultado · n paso · c caminos
   x descartar · a alcance · e exportar · q salir
ariadna caminos
recon web
   Repite la lectura: el mapa no se duplica.
report preview --map
   La web de prueba está en http://127.0.0.1:$DEMO_PORT/ hasta que salgas."
}

# --- Demo -----------------------------------------------------------------------------
# _demo_label ID → REPLY: el nombre en pantalla (JANO · Forense)
_demo_label() {
    local i
    REPLY="$1"
    for i in "${!NAME_IDS[@]}"; do [[ "${NAME_IDS[i]}" == "$1" ]] && REPLY="${NAME_LABELS[i]}"; done
}

_demo_check() {
    _demo_label "$1"
    printf '\n%s%s%s\n' "$T_TITLE" "$REPLY" "$C_RESET"
    _demo_home "$1-auto"
    "_demo_${1}_steps"
}

# Terminal de URB con los datos cargados y la primera orden escrita
_demo_open() {
    local id="$1" DEMO_PROFILE=god DEMO_FIRST="$1" DEMO_GUIDE="" theme name
    _demo_label "$id"; name="${REPLY%% *}"
    printf '\nPreparando los datos de %s…\n' "$name"
    _demo_home "$id"
    "_demo_${id}_hand" || { msg_err "No se han podido preparar los datos: ${DEMO_WHY:-error}"; [[ -n "${OUT:-}" ]] && printf '%s\n' "$OUT"; return 1; }
    if ! has_cmd zsh; then
        msg_warn "Sin zsh no se puede abrir la terminal de URB. Se abre solo la herramienta."
        # shellcheck disable=SC2086  # la primera orden son palabras sueltas
        _demo_run "$URB_HOME/bin/urb" $DEMO_FIRST; return 0
    fi
    printf 'DEMO DE %s · datos inventados · exit para salir · guia para ver esto\n\n%s\n\nLa primera orden ya está escrita: pulsa Enter.\n' \
        "$name" "$DEMO_GUIDE" >"$DEMO_HOME/.guia"
    printf '%s' "$DEMO_FIRST" >"$DEMO_HOME/.primera"
    # shellcheck disable=SC2016  # lo expande la Zsh de la demo
    printf '%s\n' 'guia() { print; print -r -- "$(<$HOME/.guia)"; print; }' guia 'print -rz -- "$(<$HOME/.primera)"' >"$DEMO_HOME/.zshrc"
    theme="$DEMO_PROFILE"; [[ "$theme" == god ]] && theme=urb
    _demo_run env ZDOTDIR="$URB_HOME/godmode/zsh" URB_GOD_DIR="$URB_HOME/godmode" URB_HOME="$URB_HOME" \
        URB_PROFILE="$DEMO_PROFILE" URB_PROFILE_TAG="${DEMO_PROFILE^^}" URB_PROFILE_THEME="$theme" URB_GOD_GREETED=1 zsh -i
    return 0
}

_demo_session() {
    local which="$1" auto="$2" id answer n
    names_load
    local DEMO_PASS=0 DEMO_FAIL=0 DEMO_SKIP=0 DEMO_WHY="" DEMO_CMD="" OUT="" RC=0 DEMO_HOME="" DEMO_WEB_PID="" DEMO_PORT="" REPLY=""
    local -a tools=("${DEMO_TOOLS[@]}")
    [[ "$which" == todo ]] || tools=("$which")
    DEMO_DIR="$(umask 077; mktemp -d "${TMPDIR:-/tmp}/urb-demo.XXXXXX")" || { msg_err "No se puede crear la carpeta temporal."; return 1; }
    trap _demo_clean EXIT
    trap 'exit 130' INT; trap 'exit 143' TERM HUP
    umask 077; mkdir "$DEMO_DIR/tmp" "$DEMO_DIR/tmux"

    printf 'Datos inventados en una carpeta temporal. Los tuyos no se tocan.\n'
    for id in "${tools[@]}"; do _demo_check "$id"; done
    printf '\n%s%d bien%s · %s · %d sin probar\n' "$T_OK" "$DEMO_PASS" "$C_RESET" \
        "$( (( DEMO_FAIL )) && printf '%s%d mal%s' "$T_BAD" "$DEMO_FAIL" "$C_RESET" || printf '0 mal')" "$DEMO_SKIP"
    if (( ! auto )) && [[ -t 0 && -t 1 ]]; then
        trap : INT      # Ctrl+C es de la terminal que se abre, no de la demo
        while :; do
            ui_drain_input   # lo tecleado durante las comprobaciones no es una respuesta
            if (( ${#tools[@]} == 1 )); then _demo_label "${tools[0]}"; printf '\nEnter: probar %s a mano · q: salir ' "${REPLY%% *}"
            else
                printf '\nProbar a mano:'
                for n in "${!tools[@]}"; do _demo_label "${tools[n]}"; printf '  %d %s' "$(( n + 1 ))" "${REPLY%% *}"; done
                printf '  ·  q: salir '
            fi
            IFS= read -r answer || break
            case "$answer" in
                q|Q|exit|salir) break ;;
                "") (( ${#tools[@]} == 1 )) || break; id="${tools[0]}" ;;
                *) if [[ "$answer" =~ ^[1-9]$ && -n "${tools[answer-1]:-}" ]]; then id="${tools[answer-1]}"
                   elif names_resolve "$answer" && [[ " ${tools[*]} " == *" $NAME_ID "* ]]; then id="$NAME_ID"
                   else msg_warn "Escribe un número de la lista o q."; continue; fi ;;
            esac
            _demo_open "$id"
        done
    fi
    (( DEMO_FAIL == 0 ))
}

demo_main() {
    local which="" auto=0 DEMO_PY
    while (( $# )); do
        case "$1" in
            -h|--help|help|ayuda) demo_help; return 0 ;;
            --comprobar|--check) auto=1 ;;
            todo|all) which=todo ;;
            -*) msg_err "Opción desconocida: $1 (mira: urb demo --help)"; return 2 ;;
            *) if [[ -z "$which" ]] && names_resolve "$1" && declare -F "_demo_${NAME_ID}_steps" >/dev/null; then which="$NAME_ID"
               else msg_err "No hay demo de '$1'. Hay: ${DEMO_TOOLS[*]}"; return 2; fi ;;
        esac
        shift
    done
    [[ -z "${URB_DEMO:-}" ]] || { msg_err "Ya estás dentro de una demo. Sal con 'exit' y vuelve a lanzarla."; return 2; }
    DEMO_PY="$(svc_python)" || { msg_err "La demo necesita python3 (sudo apt install python3)."; return 127; }
    ( _demo_session "${which:-todo}" "$auto" )
}
