#!/usr/bin/env bash
# Compartido con Zsh. El fichero de preferencias solo contiene un nombre.
urb_appearance() {
    local file="${XDG_CONFIG_HOME:-$HOME/.config}/urb-tools/theme" name=""
    if [[ -f "$file" ]]; then IFS= read -r name < "$file" || name=""; fi
    case "${1:-$name}" in
        matrix)    set -- matrix 82 40 28 118 77 '154 118 82 76 40 34' ;;
        blood)     set -- blood 203 196 124 210 174 '217 210 203 196 160 124' ;;
        cyberpunk) set -- cyberpunk 213 45 129 51 141 '219 213 201 165 99 45' ;;
        arctic)    set -- arctic 159 81 32 123 110 '195 159 123 117 81 39' ;;
        retro)     set -- retro 220 214 130 229 179 '230 228 220 214 208 172' ;;
        minimal)   set -- minimal 255 250 244 252 249 '255 253 251 249 247 245' ;;
        *) URB_APPEARANCE=classic; return 0 ;;
    esac
    URB_APPEARANCE="$1"
    export URB_C_PRIMARY="$2" URB_C_ELECTRIC="$3" URB_C_DEEP="$4" URB_C_GREEN="$5" URB_C_LABEL="$6" URB_LOGO_GRADIENT="$7"
}
