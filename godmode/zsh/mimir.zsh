# =============================================================================
#  godmode/zsh/mimir.zsh — MÍMIR dentro de la Zsh de URB
#  Apunta cada comando al terminar, sin lanzar procesos: una escritura en un
#  fichero propio que `mimir` pasa a su base al abrirse. Si algo falla, se
#  salta el apunte. No toca tu historial normal.
# =============================================================================
typeset -g _urb_mimir_dir="${XDG_DATA_HOME:-$HOME/.local/share}/urb-tools/mimir"
typeset -g _urb_mimir_cmd="" _urb_mimir_pwd=""
typeset -gF _urb_mimir_start=0

# ¿Parece llevar un secreto? Ante la duda no se apunta. El filtro puede fallar:
# un espacio delante, `mimir pausa` y la tecla x cubren el resto.
_urb_mimir_secret() {
    emulate -L zsh
    local c="${(L)1}" key='(password|passwd|passphrase|pass|pwd|secret|token|credentials?|api[_-]?key|(access|private|secret|auth)[_-]?key|_key)'
    # CLAVE=valor, --password valor, "token": "valor"
    [[ "$c" =~ "${key}[a-z0-9_-]*[\"']?[[:space:]]*[=:]" ]] && return 0
    [[ "$c" =~ "(^|[[:space:]])--?[a-z0-9-]*${key}([[:space:]]|\$)" ]] && return 0
    # Cabeceras, URL con usuario:clave@ y formatos de token conocidos
    [[ "$c" =~ '(authorization|cookie|x-api-key|x-auth-[a-z-]+)[[:space:]]*:|(bearer|basic)[[:space:]]+[a-z0-9+/=._-]{8,}' ]] && return 0
    [[ "$c" =~ '[^[:space:]:@/]+:[^[:space:]@/]+@[^[:space:]]' ]] && return 0
    [[ "$c" =~ '(gh[pousr]_|github_pat_|glpat-|xox[abprs]-|sk-|sk_live_|akia|aiza)[a-z0-9_-]{10,}|eyj[a-z0-9_-]{10,}\.|-----begin' ]] && return 0
    # Programas que reciben la clave como argumento corto
    [[ "$c" =~ '(^|[[:space:]|;&/])(sshpass|htpasswd|chpasswd)([[:space:]]|$)' ]] && return 0
    [[ "$c" =~ '(^|[[:space:]|;&/])(curl|wget)[[:space:]].*(-u|--user|--proxy-user)[[:space:]=]*[^[:space:]]+:' ]] && return 0
    [[ "$c" =~ '(^|[[:space:]|;&/])(smbclient|rpcclient|smbmap|net)[[:space:]].*%' ]] && return 0
    # -p clave (en minúscula: hydra -P lista.txt sí se apunta); en zip es -P
    [[ "$1" =~ '(^|[[:space:]|;&/])(mysql[a-z]*|mariadb[a-z-]*|evil-winrm|crackmapexec|cme|nxc|netexec|hydra|medusa|smbmap|mongo[a-z]*|7z[a-z]*|docker[[:space:]]+login|rdesktop|ldapsearch)[[:space:]](.*[[:space:]])?-(p|w)' ]] && return 0
    [[ "$1" =~ '(^|[[:space:]|;&/])(zip|unzip)[[:space:]](.*[[:space:]])?-P|[[:space:]]/p:' ]] && return 0
    [[ "$c" =~ '(echo|printf|<<<).*sudo[[:space:]]+(-[a-z]+[[:space:]]+)*-[a-z]*s|sudo[[:space:]]+-[a-z]*s.*<<<' ]] && return 0
    return 1
}

_urb_mimir_preexec() {
    emulate -L zsh
    _urb_mimir_cmd=""
    # $1 es la línea tal como se escribió: un espacio delante significa «no apuntes»
    [[ -n "$1" && "$1" != [[:space:]]* && ${#1} -le 4000 && "$1" != *$'\0'* ]] || return 0
    [[ ! -e "$_urb_mimir_dir/pausa" ]] || return 0
    # Las consultas a MÍMIR no se apuntan ($3 lleva los alias ya resueltos)
    [[ "$3" == *_urb_mimir* ]] && return 0
    [[ "$1" =~ '^((noglob[[:space:]]+)?urb[[:space:]]+(god[[:space:]]+)?)?(mim[a-z]*|recall)([[:space:]]|$)' ]] && return 0
    _urb_mimir_secret "$1" && return 0
    _urb_mimir_cmd="$1" _urb_mimir_pwd="$PWD" _urb_mimir_start=$EPOCHREALTIME
}

_urb_mimir_precmd() {
    local rc=$?
    [[ -n "$_urb_mimir_cmd" ]] || return 0
    emulate -L zsh
    local z=$'\0' cmd="$_urb_mimir_cmd" fd=""
    integer start=$(( _urb_mimir_start * 1000 )) dur=$(( (EPOCHREALTIME - _urb_mimir_start) * 1000 ))
    _urb_mimir_cmd=""
    {
        # Un solo write() en modo añadir: varias terminales no se mezclan
        sysopen -a -o creat,nofollow -m 600 -u fd -- "$_urb_mimir_dir/pendiente" &&
            syswrite -o $fd -- "M1${z}${start}${z}${dur}${z}${rc}${z}${_urb_mimir_pwd}${z}${cmd}${z}"$'\n'
    } 2>/dev/null
    [[ -n "$fd" ]] && exec {fd}>&-
    return 0
}

# Abre MÍMIR y recoge lo elegido: el comando queda escrito, nunca se lanza.
_urb_mimir() {
    if [[ ! -t 0 || ! -t 1 ]]; then "${URB_HOME}/bin/urb" mimir "$@"; return; fi
    local out rc content
    out="$(command mktemp "${TMPDIR:-/tmp}/urb-mimir.XXXXXXXX")" || return 1
    {
        URB_MIMIR_OUT="$out" "${URB_HOME}/bin/urb" mimir "$@"; rc=$?
        content="$(<"$out")"
    } always { command rm -f -- "$out" }
    case "$content" in
        cmd$'\n'*) print -rz -- "${content#*$'\n'}" ;;
        cd$'\n'*)  builtin cd -- "${content#*$'\n'}" && print -r -- "MÍMIR: $PWD" ;;
    esac
    return $rc
}

if zmodload zsh/datetime zsh/system 2>/dev/null; then
    [[ -d "$_urb_mimir_dir" ]] || ( umask 077; command mkdir -p -- "$_urb_mimir_dir" ) 2>/dev/null
    autoload -Uz add-zsh-hook
    add-zsh-hook preexec _urb_mimir_preexec
    add-zsh-hook precmd _urb_mimir_precmd
fi
