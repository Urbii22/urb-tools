#!/usr/bin/env bash
# Aspecto de URB. Compartido con Zsh, así que solo usa lo que entienden los dos.
# Los ficheros son DATOS: se leen y validan clave a clave, nunca se ejecutan.
#   ~/.config/urb-tools/theme            nombre del tema en uso
#   ~/.config/urb-tools/theme-red        (o -blue, -god) otro solo para ese entorno
#   ~/.config/urb-tools/themes/X.theme   un tema tuyo; X.logo, su logo en ASCII
#   ~/.config/urb-tools/style            mitico (de serie) o sobrio, sin adornos
#   ~/.config/urb-tools/style-red        (o -blue, -god) otro solo para ese entorno

# Colores de cada base: principal, secundario, bordes, acento, etiquetas y logo
_urb_palette() {
    case "$1" in
        red)       set -- 196 160 88 203 131 '196 202 160 124 88 52' ;;
        blue)      set -- 39 45 17 81 75 '45 39 33 27 21 17' ;;
        god)       set -- 220 214 136 220 179 '229 227 220 214 178 136' ;;
        matrix)    set -- 82 40 28 118 77 '154 118 82 76 40 34' ;;
        blood)     set -- 203 196 124 210 174 '217 210 203 196 160 124' ;;
        cyberpunk) set -- 213 45 129 51 141 '219 213 201 165 99 45' ;;
        arctic)    set -- 159 81 32 123 110 '195 159 123 117 81 39' ;;
        retro)     set -- 220 214 130 229 179 '230 228 220 214 208 172' ;;
        minimal)   set -- 255 250 244 252 249 '255 253 251 249 247 245' ;;
        *) return 1 ;;
    esac
    export URB_C_PRIMARY="$1" URB_C_ELECTRIC="$2" URB_C_DEEP="$3" URB_C_GREEN="$4" URB_C_LABEL="$5" URB_LOGO_GRADIENT="$6"
}

# Un color es un número de 0 a 255
_urb_is_color() {
    case "$1" in ''|*[!0-9]*|????*) return 1 ;; esac
    [ "$1" -le 255 ]
}

# _urb_gradient "196 160 88" → URB_LOGO_GRADIENT con seis colores (repite el último)
_urb_gradient() {
    local rest="$1 " v="" one="" out="" n=0
    while [ -n "$rest" ] && [ "$n" -lt 6 ]; do
        v="${rest%% *}"; rest="${rest#* }"
        [ -n "$v" ] || continue
        _urb_is_color "$v" || return 1
        one="$v"; out="$out$one "; n=$(( n + 1 ))
    done
    [ "$n" -gt 0 ] && [ -z "$rest" ] || return 1
    while [ "$n" -lt 6 ]; do out="$out$one "; n=$(( n + 1 )); done
    export URB_LOGO_GRADIENT="${out% }"
}

# _urb_theme_file FICHERO → aplica un tema tuyo. Lo que esté mal se queda como
# en la base y se apunta en URB_APPEARANCE_BAD.
_urb_theme_file() {
    local line="" key="" v="" ok=0
    # Con classic valen los colores del entorno, no los del último tema que se vio
    case "${URB_PROFILE:-}" in
        red|blue|god) _urb_palette "$URB_PROFILE" ;;
        *) export URB_C_PRIMARY=51 URB_C_ELECTRIC=39 URB_C_DEEP=27 URB_C_GREEN=48 URB_C_LABEL=67 URB_LOGO_GRADIENT='51 45 39 33 27 21' ;;
    esac
    # La base va primero, esté donde esté en el fichero
    while IFS= read -r line || [ -n "$line" ]; do
        case "$line" in base=*) v="${line#base=}"; v="${v%%#*}"; v="${v%"${v##*[! ]}"}"
            [ "$v" = classic ] || _urb_palette "$v" || URB_APPEARANCE_BAD="$URB_APPEARANCE_BAD base" ;; esac
    done <"$1"
    while IFS= read -r line || [ -n "$line" ]; do
        line="${line%%#*}"
        case "$line" in *=*) ;; *) [ -z "${line%%[[:space:]]*}" ] || URB_APPEARANCE_BAD="$URB_APPEARANCE_BAD ?"; continue ;; esac
        key="${line%%=*}"; v="${line#*=}"; v="${v#"${v%%[! ]*}"}"; v="${v%"${v##*[! ]}"}"
        ok=1
        case "$key" in
            base) ;;
            primary)  _urb_is_color "$v" && export URB_C_PRIMARY="$v" || ok=0 ;;
            electric) _urb_is_color "$v" && export URB_C_ELECTRIC="$v" || ok=0 ;;
            deep)     _urb_is_color "$v" && export URB_C_DEEP="$v" || ok=0 ;;
            accent)   _urb_is_color "$v" && export URB_C_GREEN="$v" || ok=0 ;;
            label)    _urb_is_color "$v" && export URB_C_LABEL="$v" || ok=0 ;;
            gradient) _urb_gradient "$v" || ok=0 ;;
            border)   case "$v" in thin|double|rounded|heavy|ascii|none) URB_BORDER="$v" ;; *) ok=0 ;; esac ;;
            density)  case "$v" in compact|normal|wide) URB_DENSITY="$v" ;; *) ok=0 ;; esac ;;
            ornament) case "$v" in greek|roman|norse|none) URB_ORNAMENT="$v" ;; *) ok=0 ;; esac ;;
            logo)     case "$v" in block|own|none) URB_LOGO="$v" ;; *) ok=0 ;; esac ;;
            # Solo símbolos que ocupan una columna en cualquier terminal
            marker)   case "$v" in '▶'|'▸'|'❯'|'➤'|'→'|'●'|'◆'|'»'|'>'|'*') URB_MARKER="$v" ;; *) ok=0 ;; esac ;;
            *) key='?'; ok=0 ;;
        esac
        [ "$ok" = 1 ] || URB_APPEARANCE_BAD="$URB_APPEARANCE_BAD $key"
    done <"$1"
}

# urb_style [red|blue|god] → URB_STYLE: mitico o sobrio en ese entorno
urb_style() {
    local dir="${XDG_CONFIG_HOME:-$HOME/.config}/urb-tools" v=""
    URB_STYLE=mitico
    case "${1:-}" in red|blue|god) [ -f "$dir/style-$1" ] && dir="$dir/style-$1" || dir="$dir/style" ;; *) dir="$dir/style" ;; esac
    if [ -f "$dir" ] && [ -r "$dir" ]; then IFS= read -r v <"$dir" || [ -n "$v" ] || v=""; fi
    [ "$v" = sobrio ] && URB_STYLE=sobrio
    return 0
}

# urb_world [red|blue|god] → adorno, marcador y borde de esa civilización: griega,
# romana o nórdica. Manda el tema si los fija, y con el estilo sobrio no hay ninguno.
# Las herramientas llaman con su entorno, así ODÍN es nórdico también desde RED.
urb_world() {
    urb_style "${1:-}"
    URB_ORNAMENT="${URB_SET_ORNAMENT:-}" URB_MARKER="${URB_SET_MARKER:-}" URB_BORDER="${URB_SET_BORDER:-}"
    if [ "$URB_STYLE" = sobrio ]; then URB_ORNAMENT=none
    elif [ -z "$URB_ORNAMENT" ]; then
        case "${1:-}" in red) URB_ORNAMENT=greek ;; blue) URB_ORNAMENT=roman ;; god) URB_ORNAMENT=norse ;; *) URB_ORNAMENT=none ;; esac
    fi
    if [ -z "$URB_MARKER" ]; then
        URB_MARKER='▶'
        if [ "$URB_STYLE" = mitico ]; then case "${1:-}" in red) URB_MARKER='❯' ;; god) URB_MARKER='➤' ;; esac; fi
    fi
    # URB_SIGIL: el signo de la civilización, siempre de una columna
    case "$URB_ORNAMENT" in
        greek) URB_SIGIL='Ω' ;; roman) URB_SIGIL='⌂' ;; norse) URB_SIGIL='╳' ;; *) URB_SIGIL='◆' ;;
    esac
    [ -n "$URB_BORDER" ] || [ "$URB_ORNAMENT" = none ] || URB_BORDER="$URB_ORNAMENT"
    export URB_STYLE URB_ORNAMENT URB_MARKER URB_BORDER URB_SIGIL
}

# urb_emblem greek|roman|norse → casco corintio, templo o los dos cuervos de Odín.
# Nueve líneas de 27 columnas como mucho, con caracteres de bloque.
urb_emblem() {
    case "$1" in
        greek) cat <<'EOF' ;;
         ▂▄▆██▆▄▂
      ▄▟██▛▀▀▀▀▜██▙▄
     ▟█▛▗▟██████▙▖▜█▙
     ▀▘▟██████████▙▝▀
       █▘ ▝▜██▛▘ ▝█
       █▙▄▖▐██▌▗▄▟█
       █████▐▌█████
       ▜███▌  ▐███▛
        ▀██▘  ▝██▀
EOF
        roman) cat <<'EOF' ;;
         ▁▃▅▇█▇▅▃▁
     ▁▃▅▇█████████▇▅▃▁
    ▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀
     ██   ██   ██   ██
     ██   ██   ██   ██
     ██   ██   ██   ██
    ▄██▄▄▄██▄▄▄██▄▄▄██▄
   ▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀
EOF
        norse) cat <<'EOF' ;;
     ▗▟██▙▖     ▗▟██▙▖
     ▟███▝█▙▄ ▄▟█▘███▙
   ▗▟████▀▀▀   ▀▀▀████▙▖
 ▗▟█████▌         ▐█████▙▖
▟██████▛           ▜██████▙
█▛▀▜█▛▘             ▝▜█▛▀▜█
▘ ▐▌▐▌               ▐▌▐▌ ▝
EOF
        *) return 1 ;;
    esac
}

# urb_appearance [NOMBRE | /ruta/fichero] → colores (URB_C_*) y formas del tema.
# Sin nombre usa el elegido para el entorno (URB_PROFILE) o, si no hay, el común.
urb_appearance() {
    local dir="${XDG_CONFIG_HOME:-$HOME/.config}/urb-tools" name="${1:-}" file=""
    URB_BORDER="" URB_DENSITY="" URB_ORNAMENT="" URB_LOGO="" URB_MARKER="" URB_APPEARANCE_BAD="" URB_APPEARANCE_FILE=""
    if [ -z "$name" ]; then
        case "${URB_PROFILE:-}" in red|blue|god) [ -f "$dir/theme-$URB_PROFILE" ] && file="$dir/theme-$URB_PROFILE" ;; esac
        [ -n "$file" ] || file="$dir/theme"
        if [ -f "$file" ]; then IFS= read -r name <"$file" || [ -n "$name" ] || name=""; fi
    fi
    case "$name" in
        ''|classic) URB_APPEARANCE=classic ;;
        /*) URB_APPEARANCE=preview URB_APPEARANCE_FILE="$name"; _urb_theme_file "$name" ;;
        *[!a-z0-9-]*|-*) URB_APPEARANCE=classic ;;
        matrix|blood|cyberpunk|arctic|retro|minimal) URB_APPEARANCE="$name"; _urb_palette "$name" ;;
        *) if [ -f "$dir/themes/$name.theme" ] && [ -r "$dir/themes/$name.theme" ]; then
               URB_APPEARANCE="$name" URB_APPEARANCE_FILE="$dir/themes/$name.theme"; _urb_theme_file "$URB_APPEARANCE_FILE"
           else URB_APPEARANCE=classic URB_APPEARANCE_BAD=" $name"; fi ;;
    esac
    # Lo que fija el tema manda sobre lo de cada civilización
    URB_SET_ORNAMENT="$URB_ORNAMENT" URB_SET_MARKER="$URB_MARKER" URB_SET_BORDER="$URB_BORDER"
    urb_world "${URB_PROFILE:-}"
}
