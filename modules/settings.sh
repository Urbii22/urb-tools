#!/usr/bin/env bash
# shellcheck shell=bash
# =============================================================================
#  modules/settings.sh — SETTINGS: configuración de usuario y diagnóstico
#  CLI: urb config [show|path|init|edit|set CLAVE VALOR]  ·  urb doctor
# =============================================================================

[[ -n "${_URB_SETTINGS_LOADED:-}" ]] && return 0
_URB_SETTINGS_LOADED=1

# Modos de inicio de `urb` (START_MODE).
URB_START_MODES=(dashboard god red blue)

# Validación de claves con valores cerrados (antes de guardar)
settings_validate() {
    local key="$1" val="$2" m
    case "$key" in
        MENU_MOUSE)
            [[ "$val" == 0 || "$val" == 1 ]] || { msg_err "MENU_MOUSE expects 0 or 1."; return 2; } ;;
        START_MODE)
            for m in "${URB_START_MODES[@]}"; do [[ "$val" == "$m" ]] && return 0; done
            msg_err "Invalid START_MODE: '$val'."
            msg_dim "    Valid values: ${URB_START_MODES[*]}"
            return 2 ;;
        AI_LEVEL) [[ "$val" =~ ^(apagada|consulta|accion)$ ]] || { msg_err "AI_LEVEL: apagada, consulta o accion"; return 2; } ;;
        AI_ENGINE) [[ "$val" =~ ^(claude-api|deepseek|claude|codex|local)?$ ]] || { msg_err "AI_ENGINE: claude-api, deepseek, claude, codex o local"; return 2; } ;;
        AI_MODEL_*|AI_LOCAL_MODEL) [[ "$val" =~ ^([A-Za-z0-9][A-Za-z0-9_.:/-]{0,99})?$ ]] || { msg_err "Ese nombre de modelo no vale"; return 2; } ;;
        AI_LOCAL_URL) [[ "$val" =~ ^https?://[A-Za-z0-9.-]+(:[0-9]{1,5})?$ ]] || { msg_err "Dirección no válida. Ejemplo: http://127.0.0.1:11434"; return 2; } ;;
        AI_LOCAL_KEEP) [[ "$val" =~ ^[0-9]{1,3}m$ ]] || { msg_err "AI_LOCAL_KEEP son minutos: 5m"; return 2; } ;;
        AI_TIMEOUT) [[ "$val" =~ ^[0-9]{2,3}$ ]] && (( 10#$val >= 10 && 10#$val <= 600 )) || { msg_err "AI_TIMEOUT: de 10 a 600 segundos"; return 2; } ;;
        TARTARO_*) local lo hi
            case "$key" in
                TARTARO_MEMORY_MB) lo=128 hi=16384 ;; TARTARO_CPUS) lo=1 hi=32 ;; TARTARO_PROCS) lo=16 hi=4096 ;; TARTARO_MINUTES) lo=1 hi=480 ;;
                TARTARO_TMP_MB) lo=16 hi=8192 ;; TARTARO_OUT_MB) lo=1 hi=4096 ;; TARTARO_MODEL_REQUESTS) lo=1 hi=500 ;; *) return 0 ;;
            esac
            [[ "$val" =~ ^[0-9]{1,6}$ ]] && (( 10#$val >= lo && 10#$val <= hi )) || { msg_err "$key: de $lo a $hi"; return 2; } ;;
        *KEY*|*SECRET*|*TOKEN*) msg_err "Las claves no se guardan en urb.conf. Usa: odin clave claude-api|deepseek"; return 2 ;;
    esac
    return 0
}

settings_help() {
    cat <<EOF
${C_BOLD}urb config${C_RESET} — configuration

${C_BOLD}USAGE${C_RESET}
  urb config show            Effective configuration (defaults + yours)
  urb config path            Paths used by URB-Tools
  urb config init            Create your config file from the defaults (never overwrites)
  urb config edit            Open your config in \$EDITOR (nano / vi fallback)
  urb config set KEY VALUE   Change one value in your config
  urb odin ajustes           ODÍN: AI level, engine, model and key
  urb config set START_MODE dashboard|god|red|blue
                             What plain 'urb' opens (default: dashboard)
  urb doctor                 Check dependencies and environment
  urb doctor lab             Is everything ready to start a lab? Each problem brings its fix

User config: ${URB_CONFIG_FILE:-$URB_USER_CONFIG}
EOF
}

settings_paths() {
    msg_section "PATHS"
    printf '  %s%-14s%s %s\n' "$T_LABEL" "Install" "$C_RESET" "$URB_HOME"
    printf '  %s%-14s%s %s\n' "$T_LABEL" "Defaults" "$C_RESET" "${URB_HOME}/config/default.conf"
    printf '  %s%-14s%s %s %s\n' "$T_LABEL" "User config" "$C_RESET" "${URB_CONFIG_FILE:-$URB_USER_CONFIG}" \
        "$( [[ -f "${URB_CONFIG_FILE:-$URB_USER_CONFIG}" ]] && printf '%s(exists)%s' "$T_OK" "$C_RESET" || printf '%s(not created)%s' "$T_DIM" "$C_RESET")"
    printf '  %s%-14s%s %s\n' "$T_LABEL" "Scan results" "$C_RESET" "$(urb_scan_dir)"
    printf '  %s%-14s%s %s\n' "$T_LABEL" "CTF labs" "$C_RESET" "$(urb_labs_dir)"
}

settings_show() {
    local k
    msg_section "CONFIGURATION"
    while IFS= read -r k; do
        printf '  %s%-24s%s %s\n' "$T_KEY" "$k" "$C_RESET" "${URB_CFG[$k]}"
    done < <(printf '%s\n' "${!URB_CFG[@]}" | sort)
}

settings_init() {
    local f="${URB_CONFIG_FILE:-$URB_USER_CONFIG}"
    if [[ -e "$f" ]]; then msg_info "Config already exists (not modified): ${f}"; return 0; fi
    mkdir -p -- "$(dirname -- "$f")" || { msg_err "Cannot create $(dirname -- "$f")"; return 1; }
    {
        printf '# URB-Tools — user configuration (overrides %s)\n' "${URB_HOME}/config/default.conf"
        printf '# Uncomment and change what you need.\n\n'
        sed -e '/^[[:space:]]*#/d' -e '/^[[:space:]]*$/d' -e 's/^/# /' "${URB_HOME}/config/default.conf"
    } >"$f" || { msg_err "Cannot write ${f}"; return 1; }
    msg_ok "Config created: ${f}"
}

settings_edit() {
    local f="${URB_CONFIG_FILE:-$URB_USER_CONFIG}" ed="${VISUAL:-${EDITOR:-}}"
    [[ -e "$f" ]] || settings_init || return 1
    if [[ -z "$ed" ]]; then
        if has_cmd nano; then ed="nano"; elif has_cmd vi; then ed="vi"; else msg_err "No editor found. Set \$EDITOR."; return 1; fi
    fi
    # $EDITOR puede llevar argumentos ("code -w"): se separan sin eval
    local -a cmd
    read -ra cmd <<<"$ed"
    has_cmd "${cmd[0]}" || { msg_err "Editor not found: ${cmd[0]}"; return 1; }
    "${cmd[@]}" "$f"
}

# _doctor_say ok|warn|bad NOMBRE "texto" ["comando que lo arregla" ...]
_doctor_say() {
    local kind="$1" name="$2" text="$3" mark col cmd; shift 3
    case "$kind" in
        ok)   mark="$G_OK" col="$T_OK" ;;
        warn) mark='!' col="$T_WARN"; DOC_WARN=$(( DOC_WARN + 1 )) ;;
        *)    mark="$G_BAD" col="$T_BAD"; DOC_BAD=$(( DOC_BAD + 1 )) ;;
    esac
    ui_fit name "$name" 12
    printf '  %s%s%s %s %s\n' "$col" "$mark" "$C_RESET" "$name" "$text"
    for cmd in "$@"; do printf '      %s%s%s %s\n' "$T_KEY" "$G_ARROW" "$C_RESET" "$cmd"; done
}

# ¿Está todo listo antes de empezar un laboratorio? Solo mira: no envía nada al objetivo.
doctor_lab() {
    local DOC_WARN=0 DOC_BAD=0 target="" dir route dev user kb size
    msg_section "¿TODO LISTO?"
    dir="$URB_DATA_DIR"
    if lab_resolve "$PWD"; then
        dir="$LAB_ROOT"
        _doctor_say ok Laboratorio "$(lab_name "$LAB_ROOT")"
        if ! lab_target_read "$LAB_ROOT"; then _doctor_say bad Objetivo "El objetivo guardado no es válido" "urb red target set <ip>"
        elif [[ -z "$LAB_TARGET" ]]; then _doctor_say bad Objetivo "El laboratorio no tiene objetivo" "urb red target set <ip>"
        else target="$LAB_TARGET"; _doctor_say ok Objetivo "$target"; fi
    else
        _doctor_say bad Laboratorio "No estás en un laboratorio ni hay ninguno elegido" "urb red lab new <nombre> --target <ip>" "urb red lab use <nombre>"
    fi

    # Por dónde se llega. Solo con una IP: preguntar por un nombre sería una consulta DNS
    if [[ "$target" =~ ^[0-9]+(\.[0-9]+){3}$ || "$target" == *:*:* && "$target" != */* ]]; then
        route="$(ip route get "$target" 2>/dev/null | head -n 1)"
        dev=""; [[ "$route" =~ \ dev\ ([^\ ]+) ]] && dev="${BASH_REMATCH[1]}"
        if [[ -z "$dev" ]]; then _doctor_say bad Ruta "No hay camino hasta $target. ¿Está la VPN o la red levantada?" "urb network"
        # Una red privada que sale por la puerta de enlace suele ser una VPN sin conectar
        elif [[ "$route" == *" via "* && ! "$dev" =~ ^(tun|tap|wg) && "$target" =~ ^(10|192\.168|172\.(1[6-9]|2[0-9]|3[01]))\. ]]; then
            _doctor_say warn Ruta "Se sale por $dev, tu red normal. Si el laboratorio va por VPN, no está conectada" "ip route get $target"
        else _doctor_say ok Ruta "Se llega por $dev"; fi
    fi

    if has_cmd nmap; then _doctor_say ok nmap "Listo para escanear"; else _doctor_say bad nmap "Falta: no se puede escanear" "sudo apt install nmap"; fi
    if svc_python >/dev/null; then _doctor_say ok python3 "Listo"; else _doctor_say bad python3 "Falta: BLUE, JANO, MÍMIR y ARIADNA lo necesitan" "sudo apt install python3"; fi

    if [[ -n "${URB_TSHARK:-}" && -x "${URB_TSHARK:-}" ]] || has_cmd tshark; then _doctor_say ok tshark "JANO puede leer capturas"
    else _doctor_say warn tshark "Falta: JANO no podrá leer capturas de red" "sudo apt install tshark"; fi
    user="$(id -un)"
    if ! has_cmd dumpcap; then _doctor_say warn Captura "Falta dumpcap: no se puede capturar tráfico" "sudo apt install wireshark-common"
    # dumpcap -D enumera las interfaces en las que puede capturar, sin capturar nada
    elif (( EUID == 0 )) || [[ -n "$(timeout 5 dumpcap -D 2>/dev/null)" ]]; then _doctor_say ok Captura "Tu usuario puede capturar tráfico"
    elif id -nG "$user" 2>/dev/null | grep -qw wireshark; then
        _doctor_say warn Captura "Ya estás en el grupo wireshark, pero esta sesión es anterior: cierra la sesión y vuelve a entrar"
    else _doctor_say warn Captura "Tu usuario no puede capturar tráfico. Después de esto, cierra la sesión y vuelve a entrar" \
            "sudo dpkg-reconfigure wireshark-common" "sudo usermod -aG wireshark $user"; fi

    while [[ ! -d "$dir" && "$dir" == */* ]]; do dir="${dir%/*}"; done
    if sys_disk_read "${dir:-/}"; then
        kb="$DISK_AVAIL_KB"; size="$(( kb / 1048576 )) GB libres"; (( kb < 1048576 )) && size="$(( kb / 1024 )) MB libres"
        if (( kb < 1048576 )); then _doctor_say bad Disco "$size: es muy poco para capturas y escaneos" "du -xh --max-depth=1 ~ | sort -h | tail"
        elif (( kb < 5242880 )); then _doctor_say warn Disco "$size: puede quedarse corto con capturas grandes" "du -xh --max-depth=1 ~ | sort -h | tail"
        else _doctor_say ok Disco "$size"; fi
    fi
    if [[ -w "$dir" ]]; then _doctor_say ok Permisos "Se puede escribir en ${dir/#$HOME/\~}"
    else _doctor_say bad Permisos "No puedes escribir en ${dir/#$HOME/\~}" "ls -ld ${dir@Q}"; fi

    if _odin_search "escanear puertos" 2>/dev/null; then
        if ! odin_ai_on; then _doctor_say ok ODÍN "Busca en el manual, sin IA ni red"
        else
            local name good why where
            IFS=$'\x1f' read -r _ name good why _ where < <(_odin_ai listos "$(cfg AI_ENGINE)" 2>/dev/null)
            if [[ "$good" != 1 ]]; then _doctor_say warn ODÍN "$name: ${why:-no responde}. Mientras tanto busca en el manual" "odin ajustes"
            elif [[ -n "${LAB_ROOT:-}" && "$where" != "este equipo" && "$(lab_meta_get "$LAB_ROOT" sensitive 2>/dev/null)" == 1 ]]; then
                _doctor_say warn ODÍN "$name está fuera y el laboratorio es sensible: solo usará el manual" "odin ajustes"
            else _doctor_say ok ODÍN "$name, nivel $(cfg AI_LEVEL). Compruébalo con: odin probar"; fi
        fi
    else _doctor_say warn ODÍN "No encuentra su manual: la instalación está incompleta" "urb update"; fi

    printf '\n'
    if (( DOC_BAD )); then msg_err "Falta algo imprescindible. Arregla lo marcado con ${G_BAD} y repite: urb doctor lab"; return 1; fi
    if (( DOC_WARN )); then msg_warn "Puedes empezar. Lo marcado con ! limita alguna función."; else msg_ok "Todo listo."; fi
    [[ -z "$target" ]] || msg_dim "    Sin comprobar: si ${target} responde. Aquí no se le envía nada. Para verlo: urb network ping ${target}"
    return 0
}

# shellcheck disable=SC2120  # el menú la llama sin argumentos
urb_doctor() {
    case "${1:-}" in
        '') ;;
        lab) if (( $# > 1 )); then msg_err "Uso: urb doctor lab"; return 2; fi; doctor_lab; return ;;
        -h|--help|help) settings_help; return 0 ;;
        *) msg_err "No existe: urb doctor $1"; msg_dim "    urb doctor lab"; return 2 ;;
    esac
    local t pkg ok=0 miss=0
    msg_section "URB DOCTOR"
    printf '  %s%-14s%s %s\n' "$T_LABEL" "Version" "$C_RESET" "$URB_VERSION"
    printf '  %s%-14s%s %s\n' "$T_LABEL" "Bash" "$C_RESET" "$BASH_VERSION"
    printf '  %s%-14s%s %s\n' "$T_LABEL" "OS" "$C_RESET" "$(sys_os)$(sys_is_wsl && printf ' (WSL)')"
    printf '  %s%-14s%s %s\n' "$T_LABEL" "Terminal" "$C_RESET" "${TERM:-unknown} $( [[ -t 1 ]] && printf '%sx%s' "$(tput cols 2>/dev/null)" "$(tput lines 2>/dev/null)")"
    printf '  %s%-14s%s %s\n' "$T_LABEL" "Locale UTF-8" "$C_RESET" "$(urb_is_utf8 && echo yes || echo 'no (ASCII mode)')"
    printf '  %s%-14s%s %s\n' "$T_LABEL" "Colors" "$C_RESET" "$( (( URB_256 )) && echo 256 || echo basic)"
    msg_section "DEPENDENCIES"
    local -a req=("ip:iproute2" "ss:iproute2" "ps:procps" "df:coreutils" "awk:mawk" "tput:ncurses-bin")
    local -a opt=("nmap:nmap:RECON scans, host discovery" "fzf:fzf:alternative menu engine" "figlet:figlet:figlet logo style" \
                  "curl:curl:HTTPS connectivity check" "ping:iputils-ping:ping / gateway checks" "journalctl:systemd:log analysis without auth.log" \
                  "less:less:log paging" "sudo:sudo:privileged nmap profiles" \
                  "tmux:tmux:God Mode (urb god)" "zsh:zsh:God Mode (urb god)" \
                  "python3:python3:BLUE and service inventory" "git:git:updates and revision checks" \
                  "tshark:tshark:network captures in JANO (urb jano)" "wireshark:wireshark:open a JANO fact in the capture" \
                  "flock:util-linux:workspace changes" "busctl:systemd:QTerminal panel control" \
                  "nano:nano:notes and snippets" "podman:podman:isolated sessions in TÁRTARO (urb tartaro check)")
    for t in "${req[@]}"; do
        pkg="${t#*:}"; t="${t%%:*}"
        if has_cmd "$t"; then ok=$(( ok + 1 )); printf '  %s%s%s %-12s %srequired%s\n' "$T_OK" "$G_OK" "$C_RESET" "$t" "$T_DIM" "$C_RESET"
        else miss=$(( miss + 1 )); printf '  %s%s%s %-12s %srequired — sudo apt install %s%s\n' "$T_BAD" "$G_BAD" "$C_RESET" "$t" "$T_BAD" "$pkg" "$C_RESET"; fi
    done
    local desc
    for t in "${opt[@]}"; do
        desc="${t##*:}"; pkg="${t#*:}"; pkg="${pkg%%:*}"; t="${t%%:*}"
        if has_cmd "$t"; then printf '  %s%s%s %-12s %s%s%s\n' "$T_OK" "$G_OK" "$C_RESET" "$t" "$T_DIM" "$desc" "$C_RESET"
        else printf '  %s-%s %-12s %soptional: %s (sudo apt install %s)%s\n' "$T_WARN" "$C_RESET" "$t" "$T_DIM" "$desc" "$pkg" "$C_RESET"; fi
    done
    msg_section "PATH"
    if [[ ":${PATH}:" == *":${HOME}/.local/bin:"* ]]; then msg_ok "~/.local/bin is in PATH"
    else msg_warn "~/.local/bin is NOT in PATH (see README: 'Añadir ~/.local/bin al PATH')"; fi
    printf '\n'
    (( miss == 0 )) && msg_ok "All required dependencies present." || msg_err "${miss} required dependency(ies) missing."
    return $(( miss > 0 ))
}

settings_main() {
    local action="${1:-show}"
    (( $# > 0 )) && shift
    case "$action" in
        show)  settings_paths; settings_show ;;
        path|paths) settings_paths ;;
        init)  settings_init ;;
        edit)  settings_edit ;;
        set)
            [[ $# -eq 2 ]] || { msg_err "Usage: urb config set KEY VALUE"; return 2; }
            settings_validate "$1" "$2" || return $?
            # Un nombre mal escrito no cambia nada: se avisa, pero no se pierde lo que alguien guarde a propósito
            [[ "$1" == SCAN_PROFILE_* || "$1" == RECON_MOD_* ]] || grep -rqwF -- "$1" "$URB_HOME/config/default.conf" "$URB_HOME/lib" "$URB_HOME/modules" "$URB_HOME/bin" ||
                msg_warn "URB no usa ningún ajuste llamado ${1}. Los que hay: urb config show"
            config_set "$1" "$2" && msg_ok "${1}=\"${2}\" saved in ${URB_CONFIG_FILE:-$URB_USER_CONFIG}" ;;
        -h|--help|help) settings_help ;;
        *) msg_err "Unknown config action: ${action}"; msg_dim "    See: urb help config"; return 2 ;;
    esac
}

settings_toggle_mouse() {
    if cfg_bool MENU_MOUSE 0; then config_set MENU_MOUSE 0; else config_set MENU_MOUSE 1; fi
}

settings_menu() {
    local anim mouse
    while :; do
        if cfg_bool ANIMATIONS 1; then anim="on"; else anim="off"; fi
        if cfg_bool MENU_MOUSE 0; then mouse="on"; else mouse="off"; fi
        ui_menu "SETTINGS" "Configuration" \
            "Show config|Effective configuration and paths" \
            "Edit config|Open your config file in \$EDITOR" \
            "Animations|Toggle animations (now: ${anim})" \
            "Menu engine|Toggle builtin / fzf (now: $(cfg MENU_ENGINE builtin))" \
            "Doctor|Check dependencies and environment" \
            "Themes|Preview and apply (now: $URB_APPEARANCE)" \
            "Update|Check GitHub main and confirm before updating" \
            "About URB|Running version, installation and data paths" \
            "Personal backups|Create, preview or restore a ZIP" \
            "Menu mouse|Click and wheel ($mouse) · M on dashboard" \
            "IA|ODÍN: nivel, motor, modelo y clave (ahora: $(cfg AI_LEVEL apagada))" \
            "Back|Return to dashboard" || return 0
        case "$UI_CHOICE" in
            0) settings_paths; settings_show ;;
            1) settings_edit; urb_load_config; continue ;;
            2) if [[ "$anim" == "on" ]]; then config_set ANIMATIONS 0; else config_set ANIMATIONS 1; fi
               msg_ok "Animations: $( cfg_bool ANIMATIONS 1 && echo on || echo off). Applies to the dashboard on next start." ;;
            3) if [[ "$(cfg MENU_ENGINE builtin)" == "fzf" ]]; then config_set MENU_ENGINE builtin
               elif has_cmd fzf; then config_set MENU_ENGINE fzf
               else msg_warn "fzf is not installed (sudo apt install fzf)."; fi
               msg_ok "Menu engine: $(cfg MENU_ENGINE builtin)" ;;
            4) urb_doctor ;;
            5) theme_menu; continue ;;
            6) update_main apply ;;
            7) urb_about ;;
            8) backup_menu; continue ;;
            9) settings_toggle_mouse || ui_pause; continue ;;
            10) odin_settings; ui_init_theme; continue ;;
            *) return 0 ;;
        esac
        ui_pause
    done
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    set -uo pipefail
    URB_HOME="$(cd -P -- "$(dirname -- "$(readlink -f -- "$0")")/.." && pwd -P)" || exit 1
    # shellcheck source=../lib/utils.sh
    source "${URB_HOME}/lib/utils.sh" && urb_standalone_init || exit 1
    settings_main "$@"
    exit $?
fi
