#!/usr/bin/env bash

THEMES=(classic matrix blood cyberpunk arctic retro minimal)

theme_apply_ui() {
    urb_appearance "${1:-}"
    [[ "$URB_APPEARANCE" != classic ]] && (( URB_COLOR_ON && URB_256 )) || return 0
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

theme_save() (
    umask 077
    local tmp
    mkdir -p -- "$URB_CONFIG_DIR" || return 1
    tmp=$(mktemp "$URB_CONFIG_DIR/.theme.XXXXXXXX") || return 1
    trap 'rm -f -- "$tmp"' EXIT
    printf '%s\n' "$1" > "$tmp" && mv -fT -- "$tmp" "$URB_CONFIG_DIR/theme"
)

theme_menu() {
    local name
    if (( ! URB_COLOR_ON || ! URB_256 )); then
        msg_warn "Color preview needs a 256-color terminal with colors enabled."
        ui_pause
    fi
    while ui_menu THEMES "Current: $URB_APPEARANCE" 'URB Classic|Profile colors' 'Matrix|Green' \
        'Blood Moon|Red' 'Cyberpunk|Pink and cyan' 'Arctic|Ice blue' 'Retro Terminal|Amber' 'Minimal|Grayscale'; do
        name="${THEMES[UI_CHOICE]}"
        ui_init_theme "$name"
        if ui_menu "PREVIEW · $name" "New shells use these colors" 'Apply|Save this theme' 'Back|Try another'; then
            if (( UI_CHOICE == 0 )); then
                theme_save "$name" || { msg_err "Cannot save theme"; ui_pause; }
                ui_init_theme
                return 0
            fi
        fi
        ui_init_theme
    done
}

theme_main() {
    case "${1:-list}" in
        list) printf 'Current: %s\nAvailable: %s\n' "$URB_APPEARANCE" "${THEMES[*]}" ;;
        set) if (( $# == 2 )) && [[ "$2" =~ ^[a-z]+$ && " ${THEMES[*]} " == *" $2 "* ]]; then
                 theme_save "$2" && msg_ok "Theme: $2"
             else msg_err "Choose a name from 'urb theme list'."; return 2; fi ;;
        *) msg_err "Usage: urb theme list | set NAME"; return 2 ;;
    esac
}
