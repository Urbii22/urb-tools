#!/usr/bin/env bash
# =============================================================================
#  godmode/hud/status.sh — HUD de la barra de estado de URB God Mode
#  tmux lo ejecuta cada status-interval: status.sh <ruta_del_panel> <ancho>
#  Imprime UNA línea con formato de tmux (#[fg=...]). Datos reales:
#  CPU (delta de /proc/stat entre ejecuciones), RAM, IP, VPN, Git y hora.
#  Reutiliza lib/system.sh de URB-Tools (sin dependencias circulares).
# =============================================================================
set -uo pipefail

GOD_DIR="$(cd -P -- "$(dirname -- "$(readlink -f -- "${BASH_SOURCE[0]}")")/.." && pwd -P)" || exit 0
URB_HOME="$(cd -P -- "${GOD_DIR}/.." && pwd -P)" || exit 0
# shellcheck source=../../lib/utils.sh
source "${URB_HOME}/lib/utils.sh" || exit 0
# shellcheck source=../../lib/system.sh
source "${URB_HOME}/lib/system.sh" || exit 0
pane_path="${1:-$PWD}"
width="${2:-120}"
hud="${3:-god}"
is_uint "$width" || width=120
[[ "$hud" =~ ^[a-z]{1,16}$ ]] || hud="god"

# Paleta (datos, no código): base + tema del perfil
urb_read_theme "${GOD_DIR}/themes/urb.theme"
[[ "$hud" == "god" ]] && urb_read_theme "${GOD_DIR}/themes/god.theme"
[[ "$hud" == "red" ]] && urb_read_theme "${GOD_DIR}/themes/red.theme"
[[ "$hud" == "blue" ]] && urb_read_theme "${GOD_DIR}/themes/blue.theme"
source "$URB_HOME/lib/appearance.sh"
URB_PROFILE="$hud" urb_appearance

c() { printf '#[fg=colour%s]' "$1"; }
# El separador también es de cada civilización: rombo, columna doble o trenza
case "$URB_ORNAMENT" in greek) SEP='◇' ;; roman) SEP='║' ;; norse) SEP='╳' ;; *) SEP='│' ;; esac
SEP="$(c "${URB_C_SEP:-238}") ${SEP} "

pct_colour() {
    if   (( $1 >= 85 )); then printf '%s' "${URB_C_BAD:-196}"
    elif (( $1 >= 60 )); then printf '%s' "${URB_C_WARN:-220}"
    else printf '%s' "${URB_C_OK:-47}"
    fi
}

# --- CPU: delta respecto a la ejecución anterior (caché privada del usuario) --------
hud_cpu() {
    local dir="${XDG_RUNTIME_DIR:-/tmp}/urb-god-${UID}" cache pt="" pi="" tmp
    local -A t=() i=()
    cache="${dir}/cpu"
    sys_cpu_read t i || { printf '?'; return; }
    if [[ ! -d "$dir" ]]; then mkdir -m 700 -- "$dir" 2>/dev/null || true; fi
    if [[ -O "$dir" && -r "$cache" ]]; then read -r pt pi <"$cache"; fi
    if [[ -z "$pt" || ! "$pt" =~ ^[0-9]+$ || ! "$pi" =~ ^[0-9]+$ ]]; then
        # Primera ejecución: muestra corta para tener un valor real
        local -A t0=() i0=()
        sys_cpu_read t0 i0; sleep 0.25; sys_cpu_read t i
        pt="${t0[cpu]}" pi="${i0[cpu]}"
    fi
    if [[ -O "$dir" ]]; then
        tmp="$(mktemp "${cache}.XXXXXX" 2>/dev/null)" && printf '%s %s\n' "${t[cpu]}" "${i[cpu]}" >"$tmp" && mv -f -- "$tmp" "$cache"
    fi
    cpu_pct "$pt" "$pi" "${t[cpu]}" "${i[cpu]}"
}

# --- Sesiones URB activas (GOD, RED...): caché de 10 s compartida ----------------------
# Solo se calcula cuando el indicador cabe. Como mucho consulta tmux una vez cada
# 10 s (no en cada refresco), y un socket inexistente no genera llamada alguna.
HUD_SESS_TTL=10
hud_sessions() {
    local dir="${XDG_RUNTIME_DIR:-/tmp}/urb-god-${UID}" cache ts="" n="" now tmp
    cache="${dir}/sessions"
    now="$(printf '%(%s)T' -1)"
    if [[ -O "$dir" && -r "$cache" ]] && read -r ts n <"$cache" \
       && is_uint "$ts" && is_uint "$n" && (( now - ts < HUD_SESS_TTL && now >= ts )); then
        printf '%s' "$n"; return 0
    fi
    SESS_GOD_DIR="$GOD_DIR"
    # shellcheck source=../session.sh
    source "${GOD_DIR}/session.sh" 2>/dev/null || return 1
    n="$(sess_count_alive 2>/dev/null)"
    is_uint "$n" || return 1
    if [[ ! -d "$dir" ]]; then mkdir -m 700 -- "$dir" 2>/dev/null || true; fi
    if [[ -O "$dir" ]]; then
        tmp="$(mktemp "${cache}.XXXXXX" 2>/dev/null)" && printf '%s %s\n' "$now" "$n" >"$tmp" && mv -f -- "$tmp" "$cache"
    fi
    printf '%s' "$n"
}

hud_git() {
    local path="$1" branch dirty=""
    [[ -d "$path" ]] || return 0
    command -v git >/dev/null 2>&1 || return 0
    branch="$(git -C "$path" symbolic-ref --short -q HEAD 2>/dev/null || git -C "$path" rev-parse --short HEAD 2>/dev/null)" || return 0
    [[ -n "$branch" ]] || return 0
    [[ -n "$(git -C "$path" status --porcelain --untracked-files=no 2>/dev/null | head -n 1)" ]] && dirty="*"
    printf '%s' "${branch}${dirty}"
}

# Sesión de TÁRTARO abierta: su perfil. Solo lee ficheros; un dueño muerto no cuenta
hud_tartaro() {
    local f name pid start stat n=0 last=""
    for f in "${XDG_DATA_HOME:-$HOME/.local/share}"/urb-tools/tartaro/T-*/hud; do
        [[ -f "$f" && ! -L "$f" ]] && read -r name pid start <"$f" || continue
        [[ "$pid" =~ ^[0-9]+$ && "$name" =~ ^(Cerrado|Modelo|Laboratorio|Internet)$ && -r "/proc/$pid/stat" ]] || continue
        stat="$(<"/proc/$pid/stat")"; read -ra stat <<<"${stat##*) }"
        [[ "${stat[19]:-}" == "$start" ]] || continue
        n=$(( n + 1 )) last="$name"
    done 2>/dev/null
    (( n )) || return 0
    printf '%s%s TÁRTARO %s%s' "$SEP" "$(c "${URB_C_WARN:-220}")" "$last" "$( (( n > 1 )) && printf ' +%d' $(( n - 1 )) )"
}

vpn_segment() {
    if [[ -n "$vpn" ]]; then
        if (( width >= 110 )); then printf '%s● VPN %s' "$(c "${URB_C_OK:-47}")" "$vpn"
        else printf '%s● VPN %s' "$(c "${URB_C_OK:-47}")" "${vpn%% *}"; fi
    else
        printf '%s○ VPN off' "$(c "${URB_C_DIM:-242}")"
    fi
}

if [[ "$hud" == blue ]]; then
    urb_load_config
    blue_root="$(cfg BLUE_DIR '~/urb-blue')"
    [[ "$blue_root" == '~/'* ]] && blue_root="${HOME}/${blue_root#\~/}"
    blue_state="${XDG_DATA_HOME:-$HOME/.local/share}/urb-tools/state/active-blue"
    blue_name="" blue_alerts="?" blue_cases="?"
    [[ -r "$blue_state" ]] && IFS= read -r blue_name <"$blue_state"
    if [[ "$blue_name" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$ && ! -L "${blue_root}/${blue_name}" && -r "${blue_root}/${blue_name}/.hud" ]]; then
        read -r blue_alerts blue_cases <"${blue_root}/${blue_name}/.hud"
        is_uint "$blue_alerts" || blue_alerts="?"
        is_uint "$blue_cases" || blue_cases="?"
    else blue_name="none"; fi
    printf '%sWS %s%s%s ALERTS %s%s%s CASES %s%s%s#[default]\n' "$(c "${URB_C_LABEL:-75}")" "$(c "${URB_C_WHITE:-255}")" "$blue_name" "$SEP" "$(c "${URB_C_WHITE:-255}")" "$blue_alerts" "$SEP" "$(c "${URB_C_WHITE:-255}")" "$blue_cases" "$(hud_tartaro)"
    exit 0
fi

vpn="$(sys_vpn_detect 2>/dev/null | head -n 1)"
vpn="${vpn%/*}"   # "tun0 10.10.14.5" (sin prefijo CIDR)

# --- HUD de URB Red: laboratorio y objetivo primero (lecturas de fichero baratas) ---
if [[ "$hud" == "red" ]]; then
    # shellcheck source=../../lib/lab.sh
    source "${URB_HOME}/lib/lab.sh" || exit 0
    out=""
    if lab_resolve "$pane_path"; then
        lab="$(lab_name "$LAB_ROOT")"
        tgt="$(lab_target_get "$LAB_ROOT" 2>/dev/null)" || tgt=""
        out+="$(c "${URB_C_LABEL:-131}")LAB $(c "${URB_C_WHITE:-255}")${lab}"
        if [[ -n "$tgt" ]]; then out+="${SEP}$(c "${URB_C_LABEL:-131}")TGT $(c "${URB_C_PRIMARY:-196}")${tgt}"
        else out+="${SEP}$(c "${URB_C_DIM:-242}")TGT not set"; fi
    else
        out+="$(c "${URB_C_DIM:-242}")LAB none"
    fi
    out+="$(hud_tartaro)"
    out+="${SEP}$(vpn_segment)"
    (( width >= 100 )) && out+="${SEP}$(c "${URB_C_LABEL:-131}")IP $(c "${URB_C_WHITE:-255}")$(sys_local_ip)"
    if (( width >= 120 )); then
        cpu="$(hud_cpu)"; sys_mem_read || true
        is_uint "$cpu" && out+="${SEP}$(c "${URB_C_LABEL:-131}")CPU $(c "$(pct_colour "$cpu")")${cpu}%"
        out+="${SEP}$(c "${URB_C_LABEL:-131}")RAM $(c "$(pct_colour "$MEM_PCT")")${MEM_PCT}%"
    fi
    if (( width >= 150 )) && ses="$(hud_sessions)"; then
        out+="${SEP}$(c "${URB_C_LABEL:-131}")SES $(c "${URB_C_WHITE:-255}")${ses}"
    fi
    (( width >= 140 )) && out+="${SEP}$(c "${URB_C_PRIMARY:-196}")$(printf '%(%H:%M)T' -1)"
    printf '%s ' "$out"
    exit 0
fi

# --- HUD de God Mode ----------------------------------------------------------------
cpu="$(hud_cpu)"
sys_mem_read || true
ip="$(sys_local_ip)"
git_info="$(hud_git "$pane_path")"

out=""
# CPU y RAM
if is_uint "$cpu"; then out+="$(c "${URB_C_LABEL:-67}")CPU $(c "$(pct_colour "$cpu")")${cpu}%"; fi
out+="${SEP}$(c "${URB_C_LABEL:-67}")RAM $(c "$(pct_colour "$MEM_PCT")")${MEM_PCT}%$(hud_tartaro)"
(( width >= 130 )) && out+="$(c "${URB_C_DIM:-242}") $(fmt_kb "$MEM_USED_KB")/$(fmt_kb "$MEM_TOTAL_KB")"
# IP local
(( width >= 80 )) && out+="${SEP}$(c "${URB_C_LABEL:-67}")IP $(c "${URB_C_WHITE:-255}")${ip}"
# VPN
out+="${SEP}$(vpn_segment)"
# Git del directorio del panel activo
[[ -n "$git_info" ]] && out+="${SEP}$(c "${URB_C_WARN:-220}")git:${git_info}"
# Hora
# Sesiones URB activas (solo si cabe)
if (( width >= 140 )) && ses="$(hud_sessions)"; then
    out+="${SEP}$(c "${URB_C_LABEL:-67}")SES $(c "${URB_C_WHITE:-255}")${ses}"
fi
(( width >= 120 )) && out+="${SEP}$(c "${URB_C_PRIMARY:-51}")$(printf '%(%H:%M)T' -1)"
printf '%s ' "$out"
