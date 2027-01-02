#!/usr/bin/env bash
# Nombres de las herramientas: mitológico, por lo que hace y corto (3+ letras).
# La lista está en commands/tools.names. Un comando existente siempre manda:
# bin/urb solo consulta este fichero cuando no reconoce la palabra.
[[ -n "${_URB_NAMES_LOADED:-}" ]] && return 0
_URB_NAMES_LOADED=1
NAME_IDS=() NAME_HITS=() NAME_ID=""

names_load() {
    local file="${1:-$URB_HOME/commands/tools.names}" id env role label desc words
    NAME_IDS=() NAME_ENVS=() NAME_ROLES=() NAME_LABELS=() NAME_DESCS=() NAME_WORDS=()
    [[ -r "$file" ]] || return 1
    while IFS='|' read -r id env role label desc words; do
        [[ "$id" =~ ^[a-z]{3,20}$ && "$env" =~ ^(god|red|blue|todos)$ && "$role" =~ ^[a-z]{3,20}$ ]] || continue
        NAME_IDS+=("$id"); NAME_ENVS+=("$env"); NAME_ROLES+=("$role")
        NAME_LABELS+=("$label"); NAME_DESCS+=("$desc"); NAME_WORDS+=("$words")
    done <"$file"
}

# names_norm VAR "texto" → minúsculas y sin tildes
names_norm() {
    local -n __nn_out=$1
    local __ns="${2,,}"
    # Letra a letra: una clase [áÁ] casaría bytes sueltos sin UTF-8
    local __np
    for __np in áa Áa ée Ée íi Íi óo Óo úu Úu üu Üu; do __ns="${__ns//${__np%?}/${__np: -1}}"; done
    # shellcheck disable=SC2034  # nameref
    __nn_out="$__ns"
}

# names_resolve PALABRA [entorno] → NAME_ID
#   0 encontrada · 1 no existe · 2 encajan varias (NAME_HITS)
# Con entorno también valen las formas por lo que hacen (urb god recall).
names_resolve() {
    local word env="${2:-}" i
    NAME_ID="" NAME_HITS=()
    names_norm word "$1"
    [[ "$word" =~ ^[a-z]{3,20}$ ]] || return 1
    (( ${#NAME_IDS[@]} )) || names_load || return 1
    for i in "${!NAME_IDS[@]}"; do
        [[ -z "$env" || "${NAME_ENVS[i]}" == "$env" || "${NAME_ENVS[i]}" == todos ]] || continue
        if [[ "${NAME_IDS[i]}" == "$word" || ( -n "$env" && "${NAME_ROLES[i]}" == "$word" ) ]]; then
            NAME_ID="${NAME_IDS[i]}"; NAME_HITS=("$NAME_ID"); return 0
        fi
        [[ "${NAME_IDS[i]}" == "$word"* ]] && NAME_HITS+=("${NAME_IDS[i]}")
    done
    case "${#NAME_HITS[@]}" in
        0) return 1 ;;
        1) NAME_ID="${NAME_HITS[0]}"; return 0 ;;
        *) return 2 ;;
    esac
}

names_ambiguous() { msg_err "'$1' encaja con varias herramientas: ${NAME_HITS[*]}. Escribe más letras."; }

# tool_deliver ACCIÓN VALOR → lo recoge la Zsh de URB (cmd: dejarlo escrito,
# cd: cambiar de carpeta). 1 = no hay nadie esperando o no se pudo escribir.
tool_deliver() {
    local out="${URB_PICK_OUT:-}"
    [[ -n "$out" && -f "$out" && -O "$out" && ! -L "$out" ]] || return 1
    printf '%s\n%s' "$1" "$2" >"$out"
}

# Líneas para `urb help`
names_help() {
    local i env
    (( ${#NAME_IDS[@]} )) || names_load || return 0
    for i in "${!NAME_IDS[@]}"; do
        env="${NAME_ENVS[i]/todos/red|blue|god}"
        printf '  %s%s%s (%s)          %s: %s [urb %s %s]\n' "$T_KEY" "${NAME_IDS[i]}" "$C_RESET" "${NAME_IDS[i]:0:3}" \
            "${NAME_LABELS[i]}" "${NAME_DESCS[i]}" "$env" "${NAME_ROLES[i]}"
    done
}
