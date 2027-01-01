#!/usr/bin/env bash

THEMES=(classic matrix blood cyberpunk arctic retro minimal)
THEME_BORDERS=(thin rounded double heavy ascii none)
THEME_MARKERS=('▶' '▸' '❯' '➤' '→' '●' '◆' '»' '>' '*')
THEME_KEYS=(base primary electric deep accent label gradient border marker density ornament logo)
THEME_NAMES=('Parte de' 'Principal' 'Secundario' 'Bordes' 'Acento' 'Etiquetas' 'Logo, colores' 'Borde' 'Marcador' 'Densidad' 'Adorno' 'Logo')

# Glifos del borde y del marcador que pide el tema
theme_shapes() {
    urb_is_utf8 || return 0
    G_ARROW="${URB_MARKER:-▶}" G_DIAM="${URB_SIGIL:-◆}"
    case "${URB_BORDER:-rounded}" in
        thin)   G_TL='┌' G_TR='┐' G_BL='└' G_BR='┘' G_H='─' G_V='│' ;;
        double) G_TL='╔' G_TR='╗' G_BL='╚' G_BR='╝' G_H='═' G_V='║' ;;
        heavy)  G_TL='┏' G_TR='┓' G_BL='┗' G_BR='┛' G_H='━' G_V='┃' ;;
        ascii)  G_TL='+' G_TR='+' G_BL='+' G_BR='+' G_H='-' G_V='|' ;;
        # Sin borde elegido: doble como la greca, entablamento romano o talla nórdica
        greek)  G_TL='╔' G_TR='╗' G_BL='╚' G_BR='╝' G_H='═' G_V='║' ;;
        roman)  G_TL='╒' G_TR='╕' G_BL='╘' G_BR='╛' G_H='═' G_V='│' ;;
        norse)  G_TL='┏' G_TR='┓' G_BL='┗' G_BR='┛' G_H='┅' G_V='┇' ;;
        none)   G_TL=' ' G_TR=' ' G_BL=' ' G_BR=' ' G_H=' ' G_V=' ' ;;
    esac
}

# theme_own_logo → UI_LOGO desde <tema>.logo: hasta 10 líneas de 60 columnas, sin controles
theme_own_logo() {
    local file="${URB_APPEARANCE_FILE%.theme}.logo" line
    [[ "$file" == *.logo && -f "$file" && -r "$file" ]] || return 1
    UI_LOGO=()
    while IFS= read -r line || [[ -n "$line" ]]; do
        line="${line//$'\t'/    }"; line="${line//[[:cntrl:]]/}"
        UI_LOGO+=("${line:0:60}")
        (( ${#UI_LOGO[@]} == 10 )) && break
    done <"$file"
    (( ${#UI_LOGO[@]} ))
}

# theme_own → THEME_OWN=() con los nombres de tus temas
theme_own() {
    local f
    THEME_OWN=()
    for f in "$URB_CONFIG_DIR"/themes/*.theme; do
        f="${f##*/}"; f="${f%.theme}"
        [[ "$f" =~ ^[a-z0-9][a-z0-9-]{0,39}$ && " ${THEMES[*]} preview " != *" $f "* ]] && THEME_OWN+=("$f")
    done
    return 0
}

theme_apply_ui() {
    urb_appearance "${1:-}"
    theme_shapes
    if [[ "$URB_APPEARANCE" == classic ]]; then theme_world_colors "${URB_PROFILE:-}"; else _theme_colors; fi
}

# theme_world_colors red|blue|god → con el estilo mítico y sin un tema elegido, los
# menús y las herramientas llevan los colores de su entorno
theme_world_colors() {
    [[ "$URB_APPEARANCE" == classic && "$URB_ORNAMENT" != none ]] || return 0
    _urb_palette "$1" || return 0
    # El azul de los bordes de BLUE apenas se ve sobre negro
    [[ "$1" == blue ]] && URB_C_DEEP=25
    _theme_colors
}

_theme_colors() {
    (( URB_COLOR_ON && URB_256 )) || return 0
    printf -v T_TITLE '\e[1;38;5;%sm' "$URB_C_PRIMARY"
    printf -v T_SEL '\e[1;38;5;16;48;5;%sm' "$URB_C_PRIMARY"
    printf -v T_KEY '\e[1;38;5;%sm' "$URB_C_ELECTRIC"
    printf -v T_BORDER '\e[38;5;%sm' "$URB_C_DEEP"
    printf -v T_LABEL '\e[38;5;%sm' "$URB_C_LABEL"
    printf -v T_ACCENT '\e[38;5;%sm' "$URB_C_GREEN"
    local c
    UI_LOGO_COLORS=()
    for c in $URB_LOGO_GRADIENT; do UI_LOGO_COLORS+=($'\e[1;38;5;'"${c}m"); done
}

# theme_save NOMBRE [red|blue|god] → tema común o solo de ese entorno
theme_save() (
    umask 077
    local tmp name="theme${2:+-$2}"
    mkdir -p -- "$URB_CONFIG_DIR" || return 1
    tmp=$(mktemp "$URB_CONFIG_DIR/.theme.XXXXXXXX") || return 1
    trap 'rm -f -- "$tmp"' EXIT
    printf '%s\n' "$1" > "$tmp" && mv -fT -- "$tmp" "$URB_CONFIG_DIR/$name"
)

# style_save mitico|sobrio|comun [red|blue|god]
style_save() (
    umask 077
    local file="$URB_CONFIG_DIR/style${2:+-$2}" tmp
    if [[ "$1" == comun ]]; then rm -f -- "$file"; return; fi
    mkdir -p -- "$URB_CONFIG_DIR" && tmp=$(mktemp "$URB_CONFIG_DIR/.style.XXXXXXXX") || return 1
    trap 'rm -f -- "$tmp"' EXIT
    printf '%s\n' "$1" >"$tmp" && mv -fT -- "$tmp" "$file"
)

# style_main [mitico|sobrio [--en red|blue|god]] → sin nada, dice el que hay
style_main() {
    local e name="" env=""
    if (( $# == 0 )); then
        for e in red blue god; do urb_style "$e"; printf '%-5s %s\n' "${e^^}" "$URB_STYLE"; done
        urb_style "${URB_PROFILE:-}"
        return 0
    fi
    case "${1,,}" in mitico|mítico|mÍtico|mythic) name=mitico ;; sobrio|plain) name=sobrio ;; comun|común) name=comun ;; esac
    if (( $# == 3 )) && [[ "$2" == --en && "$3" =~ ^(red|blue|god)$ ]]; then env="$3"
    elif (( $# != 1 )) || [[ "$name" == comun ]]; then name=""; fi
    [[ -n "$name" ]] || { msg_err "Uso: urb theme style mitico|sobrio [--en red|blue|god]"; return 2; }
    style_save "$name" "$env" || { msg_err "No se puede guardar el estilo"; return 1; }
    if [[ "$name" == comun ]]; then msg_ok "${env^^} vuelve al estilo común"
    else msg_ok "Estilo: $name${env:+ (solo en ${env^^})}. Se ve al abrir una terminal nueva."; fi
    for e in red blue god; do
        [[ -z "$env" && -f "$URB_CONFIG_DIR/style-$e" ]] && msg_info "${e^^} conserva el suyo. Para quitarlo: urb theme style comun --en $e"
    done
    return 0
}

_style_menu() {
    local where
    urb_style "${URB_PROFILE:-}"
    ui_menu ESTILO "Ahora: $URB_STYLE" 'Mítico|Grecia en RED, Roma en BLUE y los nórdicos en GOD' 'Sobrio|Sin adornos, emblemas ni escenas' || return 0
    where=mitico; (( UI_CHOICE == 1 )) && where=sobrio
    printf '\n'; style_main "$where"; ui_pause
}

theme_menu() {
    local name n
    local -a names items
    if (( ! URB_COLOR_ON || ! URB_256 )); then
        msg_warn "Color preview needs a 256-color terminal with colors enabled."
        ui_pause
    fi
    while :; do
        theme_own
        names=("${THEMES[@]}" "${THEME_OWN[@]}")
        items=('URB Classic|Profile colors' 'Matrix|Green' 'Blood Moon|Red' 'Cyberpunk|Pink and cyan' 'Arctic|Ice blue' 'Retro Terminal|Amber' 'Minimal|Grayscale')
        for n in "${THEME_OWN[@]}"; do items+=("$n|Tuyo"); done
        ui_menu THEMES "Current: $URB_APPEARANCE" "${items[@]}" 'Nuevo|Crea el tuyo con vista previa' "Estilo|Mítico o sobrio (ahora: $URB_STYLE)" || return 0
        if (( UI_CHOICE > ${#names[@]} )); then _style_menu; ui_init_theme; continue; fi
        if (( UI_CHOICE == ${#names[@]} )); then
            printf '\n'
            ui_prompt name 'Nombre (minúsculas, números y guiones)' && [[ -n "$name" ]] && { theme_new "$name" classic && theme_edit "$name"; } || ui_pause
            ui_init_theme
            continue
        fi
        name="${names[UI_CHOICE]}"
        ui_init_theme "$name"
        items=('Apply|Save this theme')
        (( UI_CHOICE >= ${#THEMES[@]} )) && items+=('Edit|Cambiarlo con vista previa')
        if ui_menu "PREVIEW · $name" "New shells use these colors" "${items[@]}" 'Back|Try another'; then
            if (( UI_CHOICE == 0 )); then
                theme_save "$name" || { msg_err "Cannot save theme"; ui_pause; }
                ui_init_theme
                return 0
            fi
            (( UI_CHOICE == 1 && ${#items[@]} == 2 )) && theme_edit "$name"
        fi
        ui_init_theme
    done
}

# --- Tus temas ----------------------------------------------------------------------
_theme_valid() {
    [[ "$1" =~ ^[a-z0-9][a-z0-9-]{0,39}$ && " ${THEMES[*]} red blue god preview " != *" $1 "* ]] ||
        { msg_err "Nombre no válido: usa minúsculas, números y guiones, y que no sea uno de URB."; return 2; }
}

# theme_new NOMBRE [BASE]
theme_new() {
    local base="${2:-classic}" file="$URB_CONFIG_DIR/themes/$1.theme"
    _theme_valid "$1" || return
    [[ " ${THEMES[*]} red blue god " == *" $base "* ]] || { msg_err "Base desconocida: $base. Hay: ${THEMES[*]} red blue god"; return 2; }
    [[ ! -e "$file" && ! -L "$file" ]] || { msg_err "Ya existe el tema $1. Cámbialo con: urb theme edit $1"; return 1; }
    ( umask 077; mkdir -p -- "${file%/*}" && printf 'base=%s\n' "$base" >"$file" ) || { msg_err "No se puede crear $file"; return 1; }
}

# _theme_write FICHERO → escribe THEME_VALUE[]
_theme_write() {
    local i
    for i in "${!THEME_KEYS[@]}"; do
        if [[ -n "${THEME_VALUE[i]}" ]]; then printf '%s=%s\n' "${THEME_KEYS[i]}" "${THEME_VALUE[i]}" || return 1; fi
    done >"$1"
}

# _theme_shown ÍNDICE → REPLY: lo que se ve, con lo heredado entre paréntesis
_theme_shown() {
    REPLY="${THEME_VALUE[$1]}"
    [[ -n "$REPLY" ]] && return 0
    case "${THEME_KEYS[$1]}" in
        primary) REPLY="$URB_C_PRIMARY" ;; electric) REPLY="$URB_C_ELECTRIC" ;; deep) REPLY="$URB_C_DEEP" ;;
        accent) REPLY="$URB_C_GREEN" ;; label) REPLY="$URB_C_LABEL" ;; gradient) REPLY="${URB_LOGO_GRADIENT:-de la base}" ;;
        border) REPLY=rounded ;; density) REPLY=normal ;; logo) REPLY=block ;; *) REPLY="el del entorno" ;;
    esac
    REPLY="($REPLY)"
}

# _theme_step ÍNDICE ±1 → siguiente valor
_theme_step() {
    local key="${THEME_KEYS[$1]}" now i n
    local -a opts
    case "$key" in
        base) opts=("${THEMES[@]}" red blue god) ;;
        border) opts=("${THEME_BORDERS[@]}") ;;
        marker) opts=("${THEME_MARKERS[@]}") ;;
        density) opts=(compact normal wide) ;;
        ornament) opts=(greek roman norse none) ;;
        logo) opts=(block none); [[ -f "$THEME_LOGO" ]] && opts+=(own) ;;
        gradient) THEME_NOTE="Pulsa Enter y escribe hasta seis colores"; return ;;
        *) _theme_shown "$1"; now="${REPLY//[()]/}"; THEME_VALUE[$1]=$(( (now + $2 + 256) % 256 )); return ;;
    esac
    _theme_shown "$1"; now="${REPLY//[()]/}"; n=${#opts[@]}
    for i in "${!opts[@]}"; do [[ "${opts[i]}" == "$now" ]] && { THEME_VALUE[$1]="${opts[(i + $2 + n) % n]}"; return; }; done
    THEME_VALUE[$1]="${opts[0]}"
}

_theme_draw() {
    local name="$1" sel="$2" dirty="$3" i row line w=$(( UI_COLS - 2 )) x=42 swatch
    (( w > 90 )) && w=90
    ui_buf_begin
    ui_head 1 2 "$w" "${G_DIAM} URB ${G_ARROW} TEMA · ${name}$( (( dirty )) && printf ' (sin guardar)')"
    for i in "${!THEME_KEYS[@]}"; do
        _theme_shown "$i"; row=$(( 3 + i ))
        ui_fit line "${THEME_NAMES[i]}" 14
        ui_fit REPLY "$REPLY" 20
        swatch="  "
        if (( i >= 1 && i <= 5 && URB_COLOR_ON && URB_256 )); then
            case "$i" in 1) swatch=$URB_C_PRIMARY ;; 2) swatch=$URB_C_ELECTRIC ;; 3) swatch=$URB_C_DEEP ;; 4) swatch=$URB_C_GREEN ;; 5) swatch=$URB_C_LABEL ;; esac
            swatch=$'\e[48;5;'"${swatch}m  ${C_RESET}"
        fi
        if (( i == sel )); then ui_at "$row" 2 "${T_SEL}${G_ARROW} ${line}${REPLY}${C_RESET} ${swatch}"
        else ui_at "$row" 2 "  ${T_LABEL}${line}${C_RESET}${T_VALUE}${REPLY}${C_RESET} ${swatch}"; fi
    done
    # Vista previa con las mismas funciones que pintan URB
    ui_box 3 "$x" $(( w - x + 2 )) 9 "VISTA PREVIA"
    ui_at 5 $(( x + 2 )) "${T_SEL}${G_ARROW} [1] Opción elegida ${C_RESET}"
    ui_at 6 $(( x + 2 )) "  ${T_KEY}[2]${C_RESET} ${T_VALUE}Otra opción${C_RESET}"
    ui_at 8 $(( x + 2 )) "${T_OK}${G_OK} bien${C_RESET}   ${T_WARN}! aviso${C_RESET}   ${T_BAD}${G_BAD} error${C_RESET}"
    ui_at 9 $(( x + 2 )) "${T_LABEL}Etiqueta${C_RESET} ${T_ACCENT}acento${C_RESET} ${T_DIM}apagado${C_RESET}"
    ui_load_logo
    for i in "${!UI_LOGO[@]}"; do (( 13 + i < UI_ROWS - 3 )) && ui_at $(( 13 + i )) "$x" "${UI_LOGO_COLORS[i % 6]}${UI_LOGO[i]:0:w - x}${C_RESET}"; done
    ui_fit line "${THEME_NOTE:-}" "$w"; ui_at $(( UI_ROWS - 2 )) 2 "${T_WARN}${line}${C_RESET}"
    ui_fit line "↑↓ elegir  ←→ cambiar  Enter escribir  x como la base  g guardar  q salir" "$w"
    ui_at "$UI_ROWS" 2 "${T_DIM}${line}${C_RESET}"
    ui_flush
}

# theme_edit NOMBRE → editor con vista previa en directo
theme_edit() {
    local name="$1" file="$URB_CONFIG_DIR/themes/$1.theme" sel=0 i line key tmp saved now THEME_NOTE="" REPLY old_logo
    local THEME_LOGO="${file%.theme}.logo"
    local -a THEME_VALUE=()
    _theme_valid "$name" || return
    [[ -f "$file" && ! -L "$file" ]] || { msg_err "No existe el tema $name. Créalo con: urb theme new $name"; return 1; }
    [[ -t 0 && -t 1 ]] || { msg_err "El editor necesita una terminal. También puedes editar $file"; return 1; }
    for i in "${!THEME_KEYS[@]}"; do
        key="${THEME_KEYS[i]}"; line="$(sed -n "s/^$key=\([^#]*\).*/\1/p" "$file" | tail -n 1)"
        THEME_VALUE[i]="${line%"${line##*[! ]}"}"
    done
    tmp="$(umask 077; mktemp -d)" || return 1
    [[ -f "$THEME_LOGO" ]] && cp -- "$THEME_LOGO" "$tmp/v.logo"
    ui_install_traps; trap 'ui_screen_leave; rm -rf -- "$tmp"' EXIT
    ui_screen_enter
    saved="${THEME_VALUE[*]}"
    while :; do
        _theme_write "$tmp/v.theme"
        ui_init_theme "$tmp/v.theme"
        [[ -n "$URB_APPEARANCE_BAD" && -z "$THEME_NOTE" ]] && THEME_NOTE="Valor no válido, se usa el de la base:$URB_APPEARANCE_BAD"
        ui_term_size
        now="${THEME_VALUE[*]}"
        if (( UI_COLS < 76 || UI_ROWS < 20 )); then ui_buf_begin; ui_at 1 1 "Agranda la terminal (mínimo 76x20)"; ui_flush
        else _theme_draw "$name" "$sel" "$([[ "$now" == "$saved" ]]; echo $?)"; fi
        ui_read_key 1
        [[ "$UI_KEY" == TIMEOUT ]] || THEME_NOTE=""
        case "$UI_KEY" in
            UP|k) sel=$(( (sel - 1 + ${#THEME_KEYS[@]}) % ${#THEME_KEYS[@]} )) ;;
            DOWN|j) sel=$(( (sel + 1) % ${#THEME_KEYS[@]} )) ;;
            LEFT) _theme_step "$sel" -1 ;;
            RIGHT) _theme_step "$sel" 1 ;;
            x) THEME_VALUE[sel]="" ;;
            ENTER)
                printf '\e[%d;1H\e[K\e[?25h' "$(( UI_ROWS - 1 ))"; stty echo </dev/tty 2>/dev/null
                ui_prompt line "${THEME_NAMES[sel]}" "" "${THEME_VALUE[sel]}" && THEME_VALUE[sel]="${line//[^a-z0-9 ▶▸❯➤→●◆»>*]/}"
                stty -echo </dev/tty 2>/dev/null; printf '\e[?25l'; UI_NEED_CLEAR=1 ;;
            g|s)
                if [[ -n "$URB_APPEARANCE_BAD" ]]; then THEME_NOTE="No se guarda: corrige$URB_APPEARANCE_BAD"
                elif (umask 077; _theme_write "$file.tmp") && mv -fT -- "$file.tmp" "$file"; then saved="$now"; THEME_NOTE="Guardado. Para usarlo: urb theme set $name"
                else THEME_NOTE="No se puede guardar en $file"; fi ;;
            q|ESC|EOF)
                [[ "$now" == "$saved" || "$UI_KEY" == EOF ]] && break
                THEME_NOTE="Hay cambios sin guardar. ¿Salir sin guardarlos? s/n"
                _theme_draw "$name" "$sel" 1; ui_read_key; THEME_NOTE=""
                [[ "$UI_KEY" == s || "$UI_KEY" == S ]] && break ;;
        esac
    done
    ui_screen_leave; rm -rf -- "$tmp"; ui_remove_traps
    ui_init_theme; ui_load_logo
    return 0
}

_theme_list() {
    local e
    theme_own
    printf 'Current: %s\nAvailable: %s\n' "$URB_APPEARANCE" "${THEMES[*]}"
    (( ${#THEME_OWN[@]} )) && printf 'Tuyos: %s\n' "${THEME_OWN[*]}"
    for e in red blue god; do [[ -f "$URB_CONFIG_DIR/theme-$e" ]] && printf 'Solo en %s: %s\n' "${e^^}" "$(head -c 40 "$URB_CONFIG_DIR/theme-$e" | tr -cd 'a-z0-9-')"; done
    printf 'Estilo: %s\n' "$URB_STYLE"
    _theme_warn
}

_theme_warn() {
    [[ -z "$URB_APPEARANCE_BAD" ]] || msg_warn "Tema con valores no válidos o que falta:$URB_APPEARANCE_BAD. Se usa el de fábrica."
}

theme_help() {
    ui_wrap <<'EOF'
urb theme — colores, bordes, símbolos y logo de URB

  urb theme list                    El tema en uso y los que hay
  urb theme set NOMBRE              Lo usa en todo URB (classic: el de cada entorno)
  urb theme set NOMBRE --en red     Solo en RED, BLUE o GOD (--en red classic lo quita)
  urb theme new NOMBRE [BASE]       Crea uno tuyo a partir de otro
  urb theme edit NOMBRE             Lo cambia con vista previa en directo

  urb theme style                   Mítico o sobrio, en cada entorno
  urb theme style sobrio            Sin adornos, emblemas ni escenas de entrada
  urb theme style mitico            Grecia en RED, Roma en BLUE y los nórdicos en GOD
  urb theme style sobrio --en red   Solo en ese (--en red comun lo quita)

Un tema tuyo es un fichero en ~/.config/urb-tools/themes/NOMBRE.theme con
líneas clave=valor: base, primary, electric, deep, accent, label (0-255),
gradient (hasta seis), border (thin, rounded, double, heavy, ascii o none),
marker, density (compact, normal o wide), ornament (greek, roman, norse o none)
y logo (block, own o none). Con logo=own usa NOMBRE.logo, tu arte ASCII.
Lo que no pongas sale de la base, y un valor no válido no rompe nada.
EOF
}

theme_main() {
    local env=""
    case "${1:-list}" in
        -h|--help|help|ayuda) theme_help ;;
        list) _theme_list ;;
        set) if (( $# == 4 )) && [[ "$3" == --en && "$4" =~ ^(red|blue|god)$ ]]; then env="$4"; set -- "$1" "$2"; fi
             theme_own
             if (( $# == 2 )) && [[ "$2" =~ ^[a-z0-9-]+$ && " ${THEMES[*]} ${THEME_OWN[*]} " == *" $2 "* ]]; then
                 if [[ -n "$env" && "$2" == classic ]]; then rm -f -- "$URB_CONFIG_DIR/theme-$env" && msg_ok "${env^^} vuelve al tema común"
                 else
                     theme_save "$2" "$env" || return 1
                     msg_ok "Theme: $2${env:+ (solo en ${env^^})}"
                     urb_appearance "$2"; _theme_warn
                 fi
             else msg_err "Choose a name from 'urb theme list'."; return 2; fi ;;
        style|estilo) shift; style_main "$@" ;;
        new|nuevo) (( $# == 2 || $# == 3 )) || { theme_help; return 2; }
             theme_new "$2" "${3:-classic}" || return
             msg_ok "Tema $2 creado."
             if [[ -t 0 && -t 1 ]]; then theme_edit "$2"; else msg_info "Cámbialo con: urb theme edit $2"; fi ;;
        edit|editar) if (( $# == 1 )) && [[ -n "$URB_APPEARANCE_FILE" ]]; then set -- edit "$URB_APPEARANCE"; fi
             (( $# == 2 )) || { theme_help; return 2; }
             theme_edit "$2" ;;
        *) theme_help; return 2 ;;
    esac
}
