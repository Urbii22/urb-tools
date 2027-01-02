# =============================================================================
#  godmode/zsh/.zshrc — Zsh de URB God Mode
#  1. Carga TU configuración (~/.zshrc): alias, autocompletado, historial,
#     plugins de Kali... sin modificarla.
#  2. Encima aplica la identidad de God Mode: prompt URB con Git y estado.
#  Es una Zsh real: todo lo que funciona en tu terminal funciona aquí.
# =============================================================================

# --- 1. Configuración personal ----------------------------------------------------
# Durante la carga, ZDOTDIR vuelve a ser el tuyo (compdump, HISTFILE, plugins...)
ZDOTDIR="${URB_USER_ZDOTDIR:-$HOME}"
if [[ -r "$ZDOTDIR/.zshrc" ]]; then
    source "$ZDOTDIR/.zshrc"
fi
# Se queda así: una `zsh` abierta dentro de God Mode se comporta como la tuya.
export ZDOTDIR

# Mínimos razonables si tu configuración no los define
[[ -n "${HISTFILE:-}" ]] || HISTFILE="$ZDOTDIR/.zsh_history"
(( ${HISTSIZE:-0} >= 1000 )) || HISTSIZE=10000
(( ${SAVEHIST:-0} >= 1000 )) || SAVEHIST=10000
if (( ! $+functions[compdef] )); then
    # Mismo fichero de caché que tu shell normal ($ZDOTDIR/.zcompdump)
    autoload -Uz compinit
    compinit -i
fi

# --- 2. Identidad del perfil (god / red) --------------------------------------------------
# Los temas son DATOS (URB_*=números): se leen y validan, nunca se ejecutan.
_urb_read_theme() {
    local line
    [[ -r "$1" ]] || return 0
    while IFS= read -r line || [[ -n "$line" ]]; do
        [[ "$line" =~ '^URB_[A-Z0-9_]+=[0-9][0-9 ]*$' ]] && typeset -g "${line%%=*}=${line#*=}"
    done <"$1"
}
_urb_read_theme "${URB_GOD_DIR:-}/themes/urb.theme"
[[ "${URB_PROFILE_THEME:-urb}" =~ '^[a-z]+$' && "${URB_PROFILE_THEME:-urb}" != urb ]] && \
    _urb_read_theme "${URB_GOD_DIR:-}/themes/${URB_PROFILE_THEME}.theme"
if [[ -r "${URB_GOD_DIR:-}/../lib/appearance.sh" ]]; then
    source "$URB_GOD_DIR/../lib/appearance.sh"
    urb_appearance
fi
: "${URB_C_PRIMARY:=51}" "${URB_C_ELECTRIC:=39}" "${URB_C_GREEN:=48}" "${URB_C_WARN:=220}"
: "${URB_C_BAD:=196}" "${URB_C_WHITE:=255}" "${URB_C_DIM:=242}"
_urb_tag="${URB_PROFILE_TAG:-GOD}"
[[ "$_urb_tag" =~ '^[A-Z]{1,8}$' ]] || _urb_tag="GOD"
_urb_cmd="urb ${(L)_urb_tag}"

setopt PROMPT_SUBST
autoload -Uz vcs_info add-zsh-hook

zstyle ':vcs_info:*' enable git
zstyle ':vcs_info:git:*' check-for-changes true
zstyle ':vcs_info:git:*' stagedstr '+'
zstyle ':vcs_info:git:*' unstagedstr '*'
zstyle ':vcs_info:git:*' formats "%F{$URB_C_ELECTRIC}─%F{$URB_C_PRIMARY}[%F{$URB_C_WARN}git:%b%F{$URB_C_BAD}%c%u%F{$URB_C_PRIMARY}]"
zstyle ':vcs_info:git:*' actionformats "%F{$URB_C_ELECTRIC}─%F{$URB_C_PRIMARY}[%F{$URB_C_WARN}git:%b|%a%F{$URB_C_BAD}%c%u%F{$URB_C_PRIMARY}]"

_urb_god_precmd() { vcs_info 2>/dev/null; }
add-zsh-hook precmd _urb_god_precmd

_urb_sigil=''
if [[ "${LC_ALL:-${LC_CTYPE:-${LANG:-}}}" == *[Uu][Tt][Ff]*8* ]]; then
    _urb_tl='╭─' _urb_bl='╰─' _urb_arrow='❯' _urb_h='─'
    case "${URB_BORDER:-}" in
        thin)   _urb_tl='┌─' _urb_bl='└─' ;;
        double) _urb_tl='╔═' _urb_bl='╚═' _urb_h='═' ;;
        heavy)  _urb_tl='┏━' _urb_bl='┗━' _urb_h='━' ;;
        ascii)  _urb_tl='+-' _urb_bl='`-' _urb_h='-' ;;
        greek)  _urb_tl='╔═' _urb_bl='╚═' _urb_h='═' ;;
        roman)  _urb_tl='╒═' _urb_bl='╘═' _urb_h='═' ;;
        norse)  _urb_tl='┏━' _urb_bl='┗━' _urb_h='━' ;;
        none)   _urb_tl='' _urb_bl='' _urb_h=' ' ;;
    esac
    # Con el estilo mítico, el signo de la civilización y su marcador
    if [[ "${URB_ORNAMENT:-none}" != none ]]; then _urb_sigil="${URB_SIGIL} " _urb_arrow="$URB_MARKER"; fi
else
    _urb_tl='+-' _urb_bl='`-' _urb_arrow='>' _urb_h='-'
fi

PROMPT="%F{$URB_C_ELECTRIC}${_urb_tl}%F{$URB_C_PRIMARY}[%B%F{$URB_C_GREEN}${_urb_sigil}${_urb_tag}%b%F{$URB_C_PRIMARY}]"
if [[ "${URB_DESK:-}" =~ '^[a-zA-Z0-9][a-zA-Z0-9_-]{0,39}$' ]]; then
    PROMPT+="%F{$URB_C_ELECTRIC}${_urb_h}%F{$URB_C_PRIMARY}[WS %F{$URB_C_WHITE}${URB_DESK}%F{$URB_C_PRIMARY}]"
fi
if [[ "$_urb_tag" == RED ]]; then
    # RED: laboratorio ▸ objetivo en lugar de usuario@host
    PROMPT+='${_urb_red_seg}'
elif [[ "$_urb_tag" == BLUE ]]; then
    PROMPT+='${_urb_blue_seg}'
else
    PROMPT+="%F{$URB_C_ELECTRIC}${_urb_h}%F{$URB_C_PRIMARY}[%(!.%F{$URB_C_BAD}.%F{$URB_C_WHITE})%n%F{$URB_C_ELECTRIC}@%F{$URB_C_WHITE}%m%F{$URB_C_PRIMARY}]"
fi

# Título de la pestaña: tmux lee @urb_where. Solo se lanza tmux cuando cambia
typeset -g _urb_titled=""
_urb_title() {
    [[ "$1" != "$_urb_titled" && -n "${TMUX_PANE:-}" ]] || return 0
    _urb_titled="$1"
    if [[ -n "$1" ]]; then tmux set-option -p -t "$TMUX_PANE" @urb_where "$1" 2>/dev/null
    else tmux set-option -pu -t "$TMUX_PANE" @urb_where 2>/dev/null; fi
    return 0
}
if [[ "${URB_PROFILE:-}" == blue ]]; then
    _urb_blue_ctx() {
        local file="${XDG_DATA_HOME:-$HOME/.local/share}/urb-tools/state/active-blue" name=""
        [[ -r "$file" ]] && IFS= read -r name <"$file"
        [[ "$name" =~ '^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$' ]] || name='no workspace'
        _urb_title "${name#no workspace}"
        _urb_blue_seg="%F{$URB_C_ELECTRIC}${_urb_h}%F{$URB_C_PRIMARY}[%F{$URB_C_WHITE}${name}%F{$URB_C_PRIMARY}]"
    }
    add-zsh-hook precmd _urb_blue_ctx
fi
PROMPT+="%F{$URB_C_ELECTRIC}${_urb_h}%F{$URB_C_PRIMARY}[%F{$URB_C_GREEN}%(5~|%-1~/…/%3~|%~)%F{$URB_C_PRIMARY}]"
PROMPT+='${vcs_info_msg_0_}'
PROMPT+=$'\n'"%F{$URB_C_ELECTRIC}${_urb_bl}%(?.%F{$URB_C_GREEN}.%F{$URB_C_BAD})${_urb_arrow}%f "
RPROMPT="%(?..%F{$URB_C_BAD}✘ %?%f)%(1j. %F{$URB_C_WARN}⚙ %j%f.)"
PROMPT2="%F{$URB_C_DIM}${_urb_bl}%_ ${_urb_arrow}%f "

# --- 3. URB Red: contexto de laboratorio y navegación --------------------------------------
if [[ "$_urb_tag" == RED ]]; then
    # Laboratorio del directorio actual (o el seleccionado) y su objetivo.
    # Zsh nativo: unas pocas comprobaciones de fichero por prompt, sin procesos.
    _urb_red_ctx() {
        local d="$PWD" root="" line name="" tgt="" st
        while :; do
            [[ -f "$d/.urb-lab" ]] && { root="$d"; break; }
            [[ "$d" == / || -z "$d" ]] && break
            d="${d:h}"
        done
        if [[ -z "$root" ]]; then
            st="${XDG_DATA_HOME:-$HOME/.local/share}/urb-tools/state/active-lab"
            if [[ -r "$st" ]]; then
                IFS= read -r root <"$st"
                [[ "$root" == /* && -f "$root/.urb-lab" ]] || root=""
            fi
        fi
        if [[ -z "$root" ]]; then
            _urb_red_seg="%F{$URB_C_ELECTRIC}${_urb_h}%F{$URB_C_PRIMARY}[%F{$URB_C_DIM}no lab%F{$URB_C_PRIMARY}]"
            _urb_target_follow ""; _urb_title ""
            return
        fi
        while IFS= read -r line || [[ -n "$line" ]]; do
            case "$line" in
                name=*)   name="${line#name=}" ;;
                target=*) tgt="${line#target=}" ;;
            esac
        done <"$root/.urb-lab"
        [[ -n "$name" ]] || name="${root:t}"
        _urb_target_follow "$tgt"
        # Datos de fichero: solo caracteres seguros en el prompt (sin % ni $)
        name="${name//[^A-Za-z0-9._-]/?}"; tgt="${tgt//[^A-Za-z0-9._:\/-]/?}"
        _urb_red_seg="%F{$URB_C_ELECTRIC}${_urb_h}%F{$URB_C_PRIMARY}[%F{$URB_C_WHITE}${name}"
        if [[ -n "$tgt" ]]; then _urb_red_seg+=" %F{$URB_C_ELECTRIC}▸ %F{$URB_C_GREEN}${tgt}"
        else _urb_red_seg+=" %F{$URB_C_DIM}▸ no target"; fi
        _urb_red_seg+="%F{$URB_C_PRIMARY}]"
        _urb_title "${name}${tgt:+ ▸ ${tgt}}"
    }
    # $target vale el objetivo del laboratorio, para lo que URB no lanza: nc $target 60000.
    # Cambia al cambiar de laboratorio u objetivo; si le das otro valor, se respeta hasta entonces.
    typeset -g _urb_target_last="" _urb_target_guard=""
    _urb_target_follow() {
        [[ "$1" =~ '^[A-Za-z0-9][A-Za-z0-9._:/-]{0,252}$' ]] || 1=""
        [[ "$1" != "$_urb_target_last" ]] || return 0
        _urb_target_last="$1"
        if [[ -n "$1" ]]; then typeset -g target="$1"; else unset target; fi
    }
    # Sin objetivo, la orden no llega a lanzarse con un hueco: con nounset, zsh la corta
    _urb_target_preexec() {
        [[ "$3" == *\$target* || "$3" == *\$\{target* ]] && (( ! $+target )) || return 0
        print -u2 -r -- "URB RED: no hay objetivo. Ponlo con: urb red target set <ip>"
        [[ -o nounset ]] || { _urb_target_guard=1; setopt nounset; }
    }
    _urb_target_precmd() {
        [[ -n "$_urb_target_guard" ]] || return 0
        _urb_target_guard=""; unsetopt nounset
    }
    add-zsh-hook preexec _urb_target_preexec
    add-zsh-hook precmd _urb_target_precmd
    add-zsh-hook precmd _urb_red_ctx

    # urblab [nombre] → cd al laboratorio (el del directorio actual o el seleccionado).
    # Es una función de ESTA shell: cambia su directorio sin abrir otra.
    urblab() {
        local dest
        if (( $# > 1 )); then print -u2 "usage: urblab [lab-name]"; return 2; fi
        dest="$("${URB_HOME:-}/bin/urb" red lab path "$@")" || return $?
        [[ -n "$dest" && -d "$dest" ]] || { print -u2 "urblab: lab directory not found"; return 1; }
        builtin cd -- "$dest"
    }
fi

# Contextual commands are registered per profile, after the user's configuration.
# A conflict leaves the existing command untouched; the full CLI remains available.
# ¿Hay ya algo con ese nombre? $commands recorre el PATH una sola vez; whence lo
# recorre en cada nombre que no existe, y con un PATH largo son segundos.
_urb_taken() {
    (( $+aliases[$1] || $+galiases[$1] || $+saliases[$1] || $+functions[$1] || $+builtins[$1] || $+commands[$1] || ${reswords[(Ie)$1]} ))
}
typeset -ga _urb_context_commands
_urb_context_commands=()
_urb_register_context_command() {
    local name="$1" subcommand="$2"
    if _urb_taken "$name"; then
        print -u2 -r -- "URB ${URB_PROFILE:u}: '$name' already exists; use 'urb ${URB_PROFILE} $subcommand' instead."
        return
    fi
    functions[$name]='"${URB_HOME}/bin/urb" '"$URB_PROFILE"' '"$subcommand"' "$@"'
    _urb_context_commands+=("$name")
}
if [[ "${URB_PROFILE:-}" == red ]]; then
    _urb_register_context_command scan recon
    for _urb_context_name in recon services scans findings flags notes target lab status report; do
        _urb_register_context_command "$_urb_context_name" "$_urb_context_name"
    done
    unset _urb_context_name
fi
if [[ "${URB_PROFILE:-}" == blue ]]; then
    for _urb_context_name in workspace ingest sources iocs events detect alerts cases status; do
        _urb_register_context_command "$_urb_context_name" "$_urb_context_name"
    done
    unset _urb_context_name
fi
# 'sessions' en cualquier perfil: el menú de sesiones (como Ctrl+B s)
if _urb_taken sessions; then
    print -u2 -r -- "URB ${URB_PROFILE:u}: 'sessions' already exists; use 'urb sessions menu' or Ctrl+B s instead."
else
    sessions() { "${URB_HOME}/bin/urb" sessions popup "" "" "$PWD"; }
fi
# Herramientas con nombre propio (commands/tools.names): nombre y corto en los
# tres entornos; la forma por lo que hace, solo en el suyo.
typeset -ga _urb_tool_ids _urb_tool_commands _urb_same
_urb_tool_ids=() _urb_tool_commands=()
# Un canal de entrega heredado sería de otra shell
unset URB_PICK_OUT
if [[ -r "${URB_HOME:-}/commands/tools.names" ]]; then
    [[ -r "${URB_GOD_DIR:-}/zsh/mimir.zsh" ]] && source "$URB_GOD_DIR/zsh/mimir.zsh"
    # Abre urb y recoge lo elegido en la herramienta: el comando queda escrito en la
    # línea, nunca se lanza. También puede cambiar la carpeta de esta shell.
    _urb_pick() {
        local last=$? id="$1" out rc content
        if [[ ! -t 0 || ! -t 1 ]]; then "${URB_HOME}/bin/urb" "$@"; return; fi
        out="$(command mktemp "${TMPDIR:-/tmp}/urb-pick.XXXXXXXX")" || return 1
        [[ -z "${TMUX_PANE:-}" ]] || tmux set-option -p -t "$TMUX_PANE" @urb_tool "${(U)id}" 2>/dev/null
        {
            URB_LAST_RC=$last URB_PICK_OUT="$out" "${URB_HOME}/bin/urb" "$@"; rc=$?
            content="$(<"$out")"
        } always {
            command rm -f -- "$out"
            [[ -z "${TMUX_PANE:-}" ]] || tmux set-option -pu -t "$TMUX_PANE" @urb_tool 2>/dev/null
        }
        case "$content" in
            cmd$'\n'*) print -rz -- "${content#*$'\n'}" ;;
            cd$'\n'*)  builtin cd -- "${content#*$'\n'}" && print -r -- "${(U)id}: $PWD" ;;
        esac
        return $rc
    }
    _urb_register_tool() {
        local name="$1" id="$2" quiet="${3:-}"
        if _urb_taken "$name"; then
            [[ -n "$quiet" ]] || print -u2 -r -- "URB ${URB_PROFILE:u}: '$name' already exists; use 'urb $id' instead."
            return
        fi
        (( $+functions[_urb_$id] )) || functions[_urb_$id]="_urb_pick $id "'"$@"'
        # noglob: una pregunta con ? o * no debe dar error
        alias -- "$name=noglob _urb_$id"
        _urb_tool_commands+=("$name")
    }
    while IFS='|' read -r _urb_id _urb_env _urb_role _urb_label _urb_rest; do
        [[ "$_urb_id" =~ '^[a-z]{3,20}$' && "$_urb_env" =~ '^(god|red|blue|todos)$' && "$_urb_role" =~ '^[a-z]{3,20}$' ]] || continue
        _urb_tool_ids+=("$_urb_id")
        _urb_register_tool "$_urb_id" "$_urb_id"
        # El corto, solo si no encaja con otra herramienta
        _urb_same=(${(M)${(f)"$(<"$URB_HOME/commands/tools.names")"}:#${_urb_id[1,3]}*})
        # 'tar' es un programa del sistema: no se pisa y no hace falta avisar cada vez
        (( ${#_urb_same} == 1 )) && _urb_register_tool "${_urb_id[1,3]}" "$_urb_id" "${${(M)_urb_id:#tartaro}:+quiet}"
        [[ "$_urb_env" == ("${URB_PROFILE:-god}"|todos) ]] && _urb_register_tool "$_urb_role" "$_urb_id"
        # Con tilde o en mayúsculas es lo mismo
        _urb_register_tool "${_urb_id:u}" "$_urb_id" quiet
        for _urb_rest in "${_urb_label%% *}" "${(L)_urb_label%% *}"; do
            [[ "$_urb_rest" == (${_urb_id}|${_urb_id:u}) ]] || _urb_register_tool "$_urb_rest" "$_urb_id" quiet
        done
    done <"$URB_HOME/commands/tools.names"
    unset _urb_id _urb_env _urb_role _urb_label _urb_rest _urb_same
    unfunction _urb_register_tool
    # ¿Es el nombre de una herramienta? (también corto, con tilde o en mayúsculas)
    _urb_is_tool() {
        emulate -L zsh
        local word="${(L)1}" pair line
        for pair in áa ée íi óo úu; do word="${word//${pair[1]}/${pair[2]}}"; done
        [[ "$word" =~ '^[a-z]{3,20}$' ]] || return 1
        for line in "${(f)$(<"$URB_HOME/commands/tools.names")}"; do
            [[ "${line%%|*}" == ${word}* ]] && return 0
            [[ -n "${2:-}" && "$line" == *"|"($2|todos)"|$word|"* ]] && return 0
        done
        return 1
    }
    # `urb mimir`, `urb god ask` o `urb palette` también dejan escrito el comando.
    # Lo demás pasa tal cual al urb de siempre.
    if (( ! $+aliases[urb] && ! $+galiases[urb] && ! $+functions[urb] )); then
        urb() {
            local -a words=("${(@)@:#-*}")
            if [[ "${words[1]:-}" == palette ]] || _urb_is_tool "${words[1]:-}" ||
                { [[ "${words[1]:-}" == (god|red|blue) ]] && _urb_is_tool "${words[2]:-}" "${words[1]}"; }; then
                _urb_pick "$@"
            elif (( $+commands[urb] )); then command urb "$@"
            else "${URB_HOME}/bin/urb" "$@"; fi
        }
    fi
fi
unfunction _urb_register_context_command _urb_taken

# --- 4. Autocompletado de 'urb' (GOD y RED) -------------------------------------------------
# Ligero: listas fijas y lectura directa de los índices del laboratorio
# (findings/F-*.finding, scans/.index, scans/.services). Nunca ejecuta nmap,
# no analiza XML ni reconstruye inventarios, y no lanza procesos al pulsar Tab.
if (( $+functions[compdef] )); then
    # Raíz del laboratorio: el del directorio actual o el seleccionado → $REPLY
    _urb_lab_root() {
        local d="$PWD" st r
        while :; do
            [[ -f "$d/.urb-lab" ]] && { REPLY="$d"; return 0; }
            [[ "$d" == / || -z "$d" ]] && break
            d="${d:h}"
        done
        st="${XDG_DATA_HOME:-$HOME/.local/share}/urb-tools/state/active-lab"
        [[ -r "$st" ]] || return 1
        IFS= read -r r <"$st"
        [[ "$r" == /* && -f "$r/.urb-lab" ]] || return 1
        REPLY="$r"
    }
    # Órdenes de JANO; $1 es la posición de la primera
    _urb_jano_words() {
        local -a lines
        if (( CURRENT == $1 )); then
            compadd -- reloj nombra historial marca normal regla acepta descarta evidencia wireshark exporta demo --texto --todo --filtro --caso --tz --help
        elif (( CURRENT == $1 + 1 )); then
            case "${words[CURRENT-1]}" in
                marca|normal|regla|acepta|descarta|evidencia|wireshark)
                    lines=("${(@f)$("${URB_HOME}/bin/urb" --no-color jano --texto 2>/dev/null)}")
                    compadd -- ${(M)${=lines}:#H-[0-9]*} ;;
                reloj)
                    lines=("${(@f)$("${URB_HOME}/bin/urb" --no-color jano reloj 2>/dev/null)}")
                    compadd -- ${(M)${=lines}:#SRC-[0-9]*} ;;
            esac
        fi
    }
    # Órdenes de VULCANO; $1 es la posición de la primera
    _urb_vulcano_words() {
        local -a names
        names=("${URB_HOME}"/config/rules/*.toml(N:t:r) "${XDG_CONFIG_HOME:-$HOME/.config}"/urb-tools/rules/*.toml(N:t:r))
        if (( CURRENT == $1 )); then
            compadd -- nueva cambia prueba activa desactiva normal sigma demo --texto --help $names
        elif (( CURRENT == $1 + 1 )); then
            case "${words[CURRENT-1]}" in
                cambia|prueba|activa|desactiva|sigma) compadd -- $names ;;
                normal) compadd -- ${${(M)${(@f)$("${URB_HOME}/bin/urb" blue sources 2>/dev/null)}:#SRC-*}%% *} ;;
            esac
        elif [[ "${words[$1]}" == (nueva|cambia) ]]; then
            compadd -S '' -- fuente= evento= equipo= usuario= ip= resultado= destino= puerto= dominio= metodo= ruta= codigo= agente= mensaje=
            compadd -- --veces --segundos --agrupa --mitre --titulo --tipo
        fi
    }
    # Órdenes de TÁRTARO; $1 es la posición de la primera
    _urb_tartaro_words() {
        local -a lines
        if (( CURRENT == $1 )); then compadd -- check image open run list export clean demo --help
        elif [[ "${words[CURRENT-1]}" == --profile ]]; then compadd -- closed model lab internet
        elif [[ "${words[CURRENT-1]}" == --engine ]]; then compadd -- local claude codex claude-api deepseek
        elif [[ "${words[$1]}" == export ]] && (( CURRENT == $1 + 1 )); then
            lines=(${XDG_DATA_HOME:-$HOME/.local/share}/urb-tools/tartaro/T-*/hud(N:h:t)); compadd -- "${lines[@]}"
        elif [[ "${words[$1]}" == (open|run) ]]; then compadd -- --profile --allow --in --to --engine --sensitive; _files; fi
    }
    _urb_complete() {
        local -a ids lines
        local REPLY line
        if (( CURRENT == 2 )); then
            compadd -- scan network monitor logs ctf config doctor god red blue sessions layout workspace ws palette productivity tasks theme update about backup demo guide serve manual help version "${_urb_tool_ids[@]}"
            return
        fi
        case "${words[2]}" in
            blue)
                if (( CURRENT == 3 )); then
                    compadd -- workspace ingest sources link iocs timeline jano rules vulcano isolate tartaro events detect alerts cases status --help --no-anim --kill --check --session
                else
                    case "${words[3]}" in
                        workspace) if (( CURRENT == 4 )); then compadd -- new use list status sensitive
                                   elif [[ "${words[4]}" == sensitive ]]; then compadd -- on off; fi ;;
                        link) if (( CURRENT == 4 )); then compadd -- list add remove show copy
                              elif (( CURRENT == 5 )) && [[ "${words[4]}" == (add|remove) ]]; then compadd -- ${HOME}/urb-labs/*(N/:t)
                              else compadd -- --copy --lab --case; fi ;;
                        ingest) if (( CURRENT == 4 )); then compadd -- windows linux web pcap; else compadd -- --tz --year --host --ip --from --to --whole; _files; fi ;;
                        events)
                            if (( CURRENT == 5 )) && [[ "${words[4]}" == show ]]; then
                                lines=("${(@f)$("${URB_HOME}/bin/urb" blue events --limit 200 2>/dev/null)}")
                                for line in "${lines[@]}"; do [[ "$line" == E-[0-9]* ]] && ids+=("${line%% *}"); done
                                compadd -- "${ids[@]}"
                            else compadd -- show --id --user --ip --since --limit; fi ;;
                        iocs) if (( CURRENT == 4 )); then compadd -- add list remove; else _files; fi ;;
                        timeline|jano|jan) _urb_jano_words 4 ;;
                        rules|vulcano|vul) _urb_vulcano_words 4 ;;
                        isolate|tartaro|tar) _urb_tartaro_words 4 ;;
                        detect) compadd -- rules run --threshold --window ;;
                        alerts)
                            if (( CURRENT == 5 )) && [[ "${words[4]}" == (show|status) ]]; then
                                lines=("${(@f)$("${URB_HOME}/bin/urb" blue alerts 2>/dev/null)}")
                                for line in "${lines[@]}"; do [[ "$line" == A-[0-9]* ]] && ids+=("${line%% *}"); done
                                compadd -- "${ids[@]}"
                            else compadd -- list show status pending investigating false_positive confirmed; fi ;;
                        cases)
                            if (( CURRENT == 5 )) && [[ "${words[4]}" == (show|link|note|evidence|status|close) ]]; then
                                lines=("${(@f)$("${URB_HOME}/bin/urb" blue cases list 2>/dev/null)}")
                                for line in "${lines[@]}"; do [[ "$line" == C-[0-9]* ]] && ids+=("${line%% *}"); done
                                compadd -- "${ids[@]}"
                            elif [[ "${words[CURRENT-1]}" == --alert ]]; then
                                lines=("${(@f)$("${URB_HOME}/bin/urb" blue alerts 2>/dev/null)}")
                                for line in "${lines[@]}"; do [[ "$line" == A-[0-9]* ]] && ids+=("${line%% *}"); done
                                compadd -- "${ids[@]}"
                            else compadd -- list new show link note evidence status close --alert pending investigating false_positive confirmed closed; fi ;;
                    esac
                fi ;;
            red)
                if (( CURRENT == 3 )); then
                    compadd -- lab target status recon findings flags notes scans services report ariadna campaign --no-anim --kill --session --help
                    return
                fi
                case "${words[3]}" in
                    lab)
                        if (( CURRENT == 4 )); then compadd -- new use list path sensitive
                        elif [[ "${words[4]}" == sensitive ]]; then compadd -- on off
                        elif [[ "${words[4]}" == (use|path) ]]; then compadd -- ${HOME}/urb-labs/*(N/:t)
                        fi ;;
                    target)  (( CURRENT == 4 )) && compadd -- set show ;;
                    recon)
                        # Modificadores leídos del .spec (datos) con Zsh nativo: sin procesos
                        ids=()
                        if [[ -r "${URB_HOME:-}/commands/red-recon.spec" ]]; then
                            lines=("${(@f)$(<"${URB_HOME}/commands/red-recon.spec")}")
                            for line in "${lines[@]}"; do
                                [[ "$line" == modifier=* ]] && ids+=("${${line#modifier=}%%|*}")
                            done
                        fi
                        if [[ "${words[4]}" == web ]] && (( CURRENT > 4 )); then compadd -- --port --pages --rate --dry-run
                        elif (( CURRENT == 4 )); then compadd -- initial web "${ids[@]}" --dry-run --target --sudo
                        elif [[ "${words[4]}" != initial ]]; then
                            compadd -- "${ids[@]:|words}" --dry-run --target --sudo
                        else compadd -- --target
                        fi ;;
                    notes)   (( CURRENT == 4 )) && compadd -- add edit ;;
                    ariadna|campaign) (( CURRENT == 4 )) && compadd -- caminos paso resultado descarta recupera alcance exporta demo --texto --todo --help ;;
                    findings)
                        if (( CURRENT == 4 )); then
                            compadd -- list add show status note evidence link unlink
                        elif (( CURRENT == 5 )) && [[ "${words[4]}" == (show|status|note|evidence|link|unlink) ]]; then
                            _urb_lab_root && compadd -- "$REPLY"/findings/F-*.finding(N:t:r)
                        elif [[ "${words[4]}" == status ]] && (( CURRENT == 6 )); then
                            compadd -- pending investigating suspected confirmed discarded checked
                        elif [[ "${words[4]}" == (link|unlink) ]] && (( CURRENT == 6 )); then
                            compadd -- --service
                        elif [[ "${words[4]}" == (link|unlink) && "${words[CURRENT-1]}" == --service ]]; then
                            if _urb_lab_root && [[ -r "$REPLY/scans/.services" ]]; then
                                lines=("${(@f)$(<"$REPLY/scans/.services")}")
                                for line in "${lines[@]}"; do
                                    if [[ "$line" == svc$'\t'* ]]; then
                                        ids+=("${${(ps:\t:)line}[2]}:${${(ps:\t:)line}[4]}/${${(ps:\t:)line}[3]}")
                                    fi
                                done
                                compadd -- "${ids[@]}"
                            fi
                        elif [[ "${words[4]}" == evidence && "${words[CURRENT-1]}" == --scan ]]; then
                            ids=(latest)
                            if _urb_lab_root && [[ -r "$REPLY/scans/.index" ]]; then
                                lines=("${(@f)$(<"$REPLY/scans/.index")}")
                                for line in "${lines[@]}"; do [[ "$line" == S-* ]] && ids+=("${line%%|*}"); done
                            fi
                            compadd -- "${ids[@]}"
                        elif [[ "${words[4]}" == evidence ]] && (( CURRENT == 6 )); then
                            compadd -- --scan; _files
                        fi ;;
                    scans)
                        if (( CURRENT == 4 )); then compadd -- list show diff
                        elif [[ "${words[4]}" == (show|diff) ]] && (( CURRENT == 5 || (CURRENT == 6 && words[4] == diff) )); then
                            ids=(latest)
                            if _urb_lab_root && [[ -r "$REPLY/scans/.index" ]]; then
                                lines=("${(@f)$(<"$REPLY/scans/.index")}")
                                for line in "${lines[@]}"; do [[ "$line" == S-* ]] && ids+=("${line%%|*}"); done
                            fi
                            compadd -- "${ids[@]}"
                        fi ;;
                    report) if (( CURRENT == 4 )); then compadd -- preview generate; elif [[ "${words[4]}" == generate ]]; then compadd -- --output; _files; fi ;;
                    services)
                        if (( CURRENT == 4 )); then compadd -- list show refresh --all
                        elif [[ "${words[4]}" == show ]] && (( CURRENT == 5 )); then
                            # Puertos de la caché ya construida (no se reconstruye aquí)
                            if _urb_lab_root && [[ -r "$REPLY/scans/.services" ]]; then
                                lines=("${(@f)$(<"$REPLY/scans/.services")}")
                                for line in "${lines[@]}"; do
                                    [[ "$line" == svc$'\t'* ]] && ids+=("${${(ps:\t:)line}[4]}")
                                done
                                compadd -- "${(u)ids[@]}"
                            fi
                        fi ;;
                esac ;;
            sessions)
                if (( CURRENT == 3 )); then compadd -- list info attach kill menu
                elif (( CURRENT == 4 )); then compadd -- god red blue
                fi ;;
            update) (( CURRENT == 3 )) && compadd -- check apply ;;
            tasks|task)
                if [[ "${words[CURRENT-1]}" == (--workspace|-w) ]]; then
                    local -a desks
                    desks=("${XDG_DATA_HOME:-$HOME/.local/share}"/urb-tools/workspaces/*.ws(N:t:r))
                    (( ${#desks} )) && compadd -- "${desks[@]}"
                elif [[ "${words[CURRENT-1]}" == list ]]; then compadd -- --all
                else compadd -- list add done reopen menu --workspace --general; fi ;;
            backup)
                if (( CURRENT == 3 )); then compadd -- create list show restore
                elif (( CURRENT == 4 )); then _files -g '*.zip'; fi ;;
            doctor) (( CURRENT == 3 )) && compadd -- lab ;;
            theme)
                local -a own_themes=("${XDG_CONFIG_HOME:-$HOME/.config}"/urb-tools/themes/*.theme(N:t:r))
                if (( CURRENT == 3 )); then compadd -- list set new edit style help
                elif (( CURRENT == 4 )) && [[ "${words[3]}" == set ]]; then compadd -- classic matrix blood cyberpunk arctic retro minimal "${own_themes[@]}"
                elif (( CURRENT == 4 )) && [[ "${words[3]}" == style ]]; then compadd -- mitico sobrio comun
                elif (( CURRENT == 4 )) && [[ "${words[3]}" == edit ]]; then (( ${#own_themes} )) && compadd -- "${own_themes[@]}"
                elif (( CURRENT == 5 )) && [[ "${words[3]}" == new ]]; then compadd -- classic matrix blood cyberpunk arctic retro minimal red blue god
                elif [[ "${words[3]}" == (set|style) ]]; then
                    if [[ "${words[CURRENT-1]}" == --en ]]; then compadd -- red blue god; else compadd -- --en; fi
                fi ;;
            workspace|ws)
                if (( CURRENT == 3 )); then
                    compadd -- list new show check open last reopen edit duplicate favorite delete help
                elif (( CURRENT == 4 )) && [[ ${words[3]} == (show|check|open|edit|duplicate|favorite|delete) ]]; then
                    local -a ws_files
                    ws_files=("${XDG_DATA_HOME:-$HOME/.local/share}"/urb-tools/workspaces/*.ws(N:t:r))
                    (( ${#ws_files} )) && compadd -- "${ws_files[@]}"
                elif (( CURRENT == 5 )) && [[ ${words[3]} == new ]]; then
                    compadd -- general development laboratory soc system {1..9}
                fi ;;
            layout)
                if (( CURRENT == 3 )); then
                    compadd -- god red blue claude codex urb zsh {2..9} add show edit reset help
                elif (( CURRENT == 4 )); then
                    case ${words[3]} in
                        add) compadd -- god red blue claude codex ;;
                        show|edit|reset) compadd -- {2..9} ;;
                        *) compadd -- god red blue claude codex urb zsh ;;
                    esac
                elif [[ ${words[3]} != (add|show|edit|reset|help) ]]; then
                    compadd -- god red blue claude codex urb zsh
                fi ;;
            god)
                if (( CURRENT == 3 )); then compadd -- --no-anim --status --kill --check --help recall "${_urb_tool_ids[@]}"
                elif [[ "${words[3]}" == (recall|mim*) ]]; then compadd -- pausa reanuda estado favorito borra demo --texto --help; fi ;;
            ariadna|ari) (( CURRENT == 3 )) && compadd -- caminos paso resultado descarta recupera alcance exporta demo --texto --todo --help ;;
            jano|jan) _urb_jano_words 3 ;;
            vulcano|vul) _urb_vulcano_words 3 ;;
            tartaro|tar) _urb_tartaro_words 3 ;;
            odin|odi)
                if (( CURRENT == 3 )); then compadd -- nuevo sigue olvida deshaz permisos ajustes clave probar demo --manual --texto --help
                elif (( CURRENT == 4 )) && [[ "${words[3]}" == clave ]]; then compadd -- claude-api deepseek
                elif (( CURRENT == 4 )) && [[ "${words[3]}" == permisos ]]; then compadd -- retira; fi ;;
            demo) compadd -- "${_urb_tool_ids[@]}" --comprobar --help ;;
            mimir|mim) (( CURRENT == 3 )) && compadd -- pausa reanuda estado favorito borra demo --texto --help ;;
            network) (( CURRENT == 3 )) && compadd -- summary interfaces routes gateway connections discover ping check ;;
            monitor) compadd -- --once --history --interval --procs procs ;;
            logs)    (( CURRENT == 3 )) && compadd -- summary auth ssh errors search ;;
            ctf)     (( CURRENT == 3 )) && compadd -- new list path ;;
            config)  (( CURRENT == 3 )) && compadd -- show path init edit set ;;
            scan)    (( CURRENT == 3 )) && compadd -- profiles results; _files ;;
            help)
                if (( CURRENT == 3 )); then compadd -- scan network monitor logs ctf config god red blue sessions layout workspace ws palette productivity tasks theme update about backup demo guide serve manual "${_urb_tool_ids[@]}"
                elif [[ "${words[3]}" == red ]] && (( CURRENT == 4 )); then
                    compadd -- shell lab target recon scans services findings flags notes report context
                fi ;;
            serve)   compadd -- --port --bind --dir --yes ;;
            manual)  (( CURRENT == 3 )) && compadd -- commands examples atajos path ;;
        esac
    }
    compdef _urb_complete urb
    if (( $+functions[_urb_mimir] )); then
        _urb_mimir_complete() { (( CURRENT == 2 )) && compadd -- pausa reanuda estado favorito borra demo --texto --help; }
        compdef _urb_mimir_complete _urb_mimir
    fi
    if (( $+functions[_urb_jano] )); then
        _urb_jano_complete() { _urb_jano_words 2; }
        compdef _urb_jano_complete _urb_jano
    fi
    if (( $+functions[_urb_vulcano] )); then
        _urb_vulcano_complete() { _urb_vulcano_words 2; }
        compdef _urb_vulcano_complete _urb_vulcano
    fi
    if (( $+functions[_urb_tartaro] )); then
        _urb_tartaro_complete() { _urb_tartaro_words 2; }
        compdef _urb_tartaro_complete _urb_tartaro
    fi
    if (( $+functions[_urb_ariadna] )); then
        _urb_ariadna_complete() { (( CURRENT == 2 )) && compadd -- caminos paso resultado descarta recupera alcance exporta demo --texto --todo --help; }
        compdef _urb_ariadna_complete _urb_ariadna
    fi
    # Present the short command as `urb red <subcommand>` to the same completer.
    _urb_context_complete() {
        local -a words=(urb "${URB_PROFILE}" "${words[1]}" "${words[@]:1}")
        local CURRENT=$(( CURRENT + 2 ))
        [[ "${URB_PROFILE}" == red && "${words[3]}" == scan ]] && words[3]=recon
        _urb_complete
    }
    if [[ "${URB_PROFILE:-}" == (red|blue) ]] && (( ${#_urb_context_commands} )); then
        compdef _urb_context_complete "${_urb_context_commands[@]}"
    fi
fi

# La portada: el emblema a la izquierda y, al lado, por dónde empezar
_urb_portada() {
    local -a art=("${(@f)$(urb_emblem "$URB_ORNAMENT")}") shade=(${=URB_LOGO_GRADIENT}) side cmds
    local i name what line
    case "$_urb_tag" in
        RED)  name='ΑΧΙΛΛΕΥΣ' what='Ataque en laboratorio'
              cmds=('urb red status' 'Laboratorio y objetivo' 'urb red recon initial' 'Primer escaneo' 'ariadna' 'El mapa de la campaña' 'Ctrl+B c' 'Otra ventana') ;;
        BLUE) name='IANVS' what='Investigación de incidentes'
              cmds=('workspace status' 'Tus datos y alertas' 'jano' 'La línea temporal' 'vulcano' 'Las reglas de detección') ;;
        *)    name='ᚢᚱᛒ' what='Tu terminal, con memoria'
              cmds=('odin' 'Qué comando necesitas' 'mimir' 'Lo que ya escribiste' 'Ctrl+B d' 'Salir sin cerrar nada') ;;
    esac
    cmds+=(exit 'Cerrar')
    side=('' "%B%F{$URB_C_PRIMARY}URB ${_urb_tag}%b  %F{$URB_C_LABEL}${name}" "%F{$URB_C_WHITE}${what}" '')
    for (( i = 1; i < ${#cmds}; i += 2 )); do side+=("%F{$URB_C_PRIMARY}${URB_MARKER} %F{$URB_C_WHITE}${(r:22:)cmds[i]}%F{$URB_C_DIM}${cmds[i+1]}"); done
    for (( i = 1; i <= ${#art} || i <= ${#side}; i++ )); do
        line="${art[i]:-}"
        print -P -- "%F{${shade[(i + 1) / 2]:-$URB_C_PRIMARY}}${(r:29:)line}%f${side[i]:-}%f"
    done
    print
}

# Mensaje de bienvenida: solo en la primera shell de la sesión
if [[ -z "${URB_GOD_GREETED:-}" ]]; then
    if [[ -n "${URB_APPEARANCE_BAD:-}" ]]; then
        print -r -- "[!] Tema con valores no válidos o que falta:${URB_APPEARANCE_BAD}. Se usa el de fábrica."
    fi
    # Portada con el emblema si hay sitio; si no, una línea de adorno. Se quita con
    # «urb theme style sobrio» o con ornament=none en el tema.
    _urb_cover=0
    if [[ -n "$_urb_sigil" ]] && (( LINES >= 20 && COLUMNS >= 72 )); then _urb_cover=1; _urb_portada
    elif [[ "${LC_ALL:-${LC_CTYPE:-${LANG:-}}}" == *[Uu][Tt][Ff]*8* ]]; then
        case "${URB_ORNAMENT:-none}" in
            greek) print -P "%F{$URB_C_DEEP}${(l:32::╔╗╚╝:)}%f" ;;
            roman) print -P "%F{$URB_C_LABEL}${(l:32::╥:)}%f" ;;
            norse) print -P "%F{$URB_C_DEEP}${(l:32::╱╲:)}%f" ;;
        esac
    fi
    if (( _urb_cover )); then :
    elif [[ "$_urb_tag" == RED ]]; then
        print -P "%F{$URB_C_PRIMARY}◆ URB RED%f %F{$URB_C_DIM}· %F{$URB_C_WHITE}urb red status%F{$URB_C_DIM} · %F{$URB_C_WHITE}urblab%F{$URB_C_DIM} · %F{$URB_C_WHITE}urb red recon initial%F{$URB_C_DIM} · %F{$URB_C_WHITE}Ctrl+B c%F{$URB_C_DIM} window · %F{$URB_C_WHITE}exit%F{$URB_C_DIM} leave%f"
    elif [[ "$_urb_tag" == BLUE ]]; then
        print -P "%F{$URB_C_PRIMARY}◆ URB BLUE%f %F{$URB_C_DIM}· %F{$URB_C_WHITE}workspace status%F{$URB_C_DIM} · %F{$URB_C_WHITE}events%F{$URB_C_DIM} · %F{$URB_C_WHITE}jano%F{$URB_C_DIM} · %F{$URB_C_WHITE}exit%F{$URB_C_DIM} leave%f"
    else
        print -P "%F{$URB_C_PRIMARY}◆ URB GOD MODE%f %F{$URB_C_DIM}· %F{$URB_C_WHITE}exit%F{$URB_C_DIM} leave · %F{$URB_C_WHITE}Ctrl+B d%F{$URB_C_DIM} detach · %F{$URB_C_WHITE}urb god --help%f"
    fi
    if [[ -n "${TMUX:-}" ]] && command -v tmux >/dev/null 2>&1; then
        tmux set-environment URB_GOD_GREETED 1 2>/dev/null
    fi
fi
unset _urb_cmd _urb_cover
unfunction _urb_portada

# --- Resaltado al escribir -----------------------------------------------------------
# Lo hace zsh-syntax-highlighting (Kali suele traerlo). URB solo pone los colores del
# tema; si no está instalado, todo sigue igual. Tiene que cargarse lo último.
if [[ "${TERM:-dumb}" != dumb && -z "${NO_COLOR:-}" ]]; then
    if (( ! ${+ZSH_HIGHLIGHT_STYLES} )); then
        for _urb_f in /usr/share/{,zsh/plugins/}zsh-syntax-highlighting/zsh-syntax-highlighting.zsh; do
            [[ -r "$_urb_f" ]] && { source "$_urb_f"; break; }
        done
        unset _urb_f
    fi
    if (( ${+ZSH_HIGHLIGHT_STYLES} )); then
        for _urb_k in alias function command builtin precommand hashed-command reserved-word; do ZSH_HIGHLIGHT_STYLES[$_urb_k]="fg=$URB_C_ELECTRIC"; done
        for _urb_k in single-hyphen-option double-hyphen-option; do ZSH_HIGHLIGHT_STYLES[$_urb_k]="fg=$URB_C_DIM"; done
        for _urb_k in single-quoted-argument double-quoted-argument dollar-quoted-argument; do ZSH_HIGHLIGHT_STYLES[$_urb_k]=none; done
        # Subrayado: en RED el color del entorno también es rojo
        ZSH_HIGHLIGHT_STYLES[unknown-token]="fg=$URB_C_BAD,bold,underline"
        # urb, sus órdenes cortas y las referencias (F-003, S-002, C-001, H-…), con un color propio
        typeset -gA ZSH_HIGHLIGHT_REGEXP
        _urb_k="^(urb${_urb_tool_commands:+|${(j:|:)_urb_tool_commands}}${_urb_context_commands:+|${(j:|:)_urb_context_commands}})( |\$)"
        ZSH_HIGHLIGHT_REGEXP+=("$_urb_k" "fg=$URB_C_PRIMARY,bold" '(F|S|C|H|A|E)-[0-9]+' "fg=$URB_C_WARN")
        (( ${ZSH_HIGHLIGHT_HIGHLIGHTERS[(Ie)main]} )) || ZSH_HIGHLIGHT_HIGHLIGHTERS+=(main)
        (( ${ZSH_HIGHLIGHT_HIGHLIGHTERS[(Ie)regexp]} )) || ZSH_HIGHLIGHT_HIGHLIGHTERS+=(regexp)
        unset _urb_k
    fi
fi
