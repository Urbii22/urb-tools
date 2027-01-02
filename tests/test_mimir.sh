#!/usr/bin/env bash
# MÍMIR y los nombres de herramienta. Las pruebas de pantalla usan un tmux real
# con un socket propio (urbtest-*): nunca tocan sesiones del usuario.

_mhave() { command -v zsh >/dev/null && command -v tmux >/dev/null; }
_mdir() { printf '%s/urb-tools/mimir' "$XDG_DATA_HOME"; }
_murb() { "$URB_HOME/bin/urb" --no-color "$@"; }

# _mlog MINUTOS_ATRÁS CÓDIGO CARPETA COMANDO → como lo escribe la Zsh de URB
_mlog() {
    mkdir -p "$(_mdir)"
    printf 'M1\0%s\0%s\0%s\0%s\0%s\0\n' "$(( ($(date +%s) - $1 * 60) * 1000 ))" 1500 "$2" "$3" "$4" >>"$(_mdir)/pendiente"
}

# _mzsh "líneas" → Zsh de GOD en una pseudo-terminal; se teclean y termina
_mzsh() {
    [[ -e "$HOME/.zshrc" ]] || : >"$HOME/.zshrc"
    printf '%s\nexit\n' "$1" | ( cd "$HOME" && ZDOTDIR="$URB_HOME/godmode/zsh" URB_GOD_DIR="$URB_HOME/godmode" \
        URB_PROFILE="${2:-god}" URB_PROFILE_TAG="${3:-GOD}" URB_GOD_GREETED=1 TERM=xterm \
        timeout 60 script -qfec "zsh -i" /dev/null )
}

_mtmux() { tmux -L "$MSOCK" "$@"; }
_mstart() {
    MSOCK="urbtest-mim-$$-$RANDOM"
    [[ -e "$HOME/.zshrc" ]] || : >"$HOME/.zshrc"
    _mtmux -f /dev/null new-session -d -x "${1:-80}" -y "${2:-24}" -c "$HOME" \
        env ZDOTDIR="$URB_HOME/godmode/zsh" URB_GOD_DIR="$URB_HOME/godmode" URB_HOME="$URB_HOME" \
        URB_PROFILE=god URB_PROFILE_TAG=GOD URB_GOD_GREETED=1 HOME="$HOME" XDG_DATA_HOME="$XDG_DATA_HOME" \
        XDG_CONFIG_HOME="$XDG_CONFIG_HOME" DISPLAY= WAYLAND_DISPLAY= LANG=C.UTF-8 LC_ALL=C.UTF-8 zsh -i
    _mwait '➤'
}
_mstop() { _mtmux kill-server 2>/dev/null; rm -f -- "${TMUX_TMPDIR:-/tmp}/tmux-$(id -u)/$MSOCK"; }
_mscreen() { _mtmux capture-pane -p; }
_mwait() {
    local i
    for (( i = 0; i < 100; i++ )); do [[ "$(_mscreen)" == *"$1"* ]] && return 0; sleep 0.1; done
    _fail "screen never showed [$1]: $(_mscreen)"
}
_mkeys() { _mtmux send-keys "$@"; }

# --- Nombres ----------------------------------------------------------------------
test_names_three_forms_open_the_same_tool() {
    _mlog 1 0 /tmp 'ffmpeg -i a.mkv'
    local want form; want="$(_murb mimir ffmpeg)"
    assert_contains "$want" 'ffmpeg -i a.mkv'
    for form in 'MIMIR' 'Mímir' 'MÍMIR' 'mim' 'mimi' 'god mimir' 'god mim' 'god recall'; do
        # shellcheck disable=SC2086  # separa entorno y nombre
        assert_eq "$(_murb $form ffmpeg)" "$want" "$form"
    done
    assert_status 2 _murb mi
    assert_status 2 _murb recall
    assert_contains "$(_murb help mim)" 'mimir pausa'
}

test_names_ambiguity_and_existing_commands_win() {
    load_urb
    source "$URB_HOME/lib/names.sh"
    printf '%s\n' '# x' 'odin|god|ask|ODÍN|a|b' 'odiseo|red|local|ODISEO|a|b' 'monitor|god|watch|M|a|b' \
        '$(touch pwned)|god|x|x|x|x' 'bad|other|role|x|x|x' >"$HOME/names"
    assert_ok names_load "$HOME/names"
    assert_eq "${NAME_IDS[*]}" 'odin odiseo monitor'
    names_resolve odi; assert_eq "$?:${NAME_HITS[*]}" '2:odin odiseo'
    assert_ok names_resolve ODÍ god; assert_eq "$NAME_ID" odin
    assert_ok names_resolve odis; assert_eq "$NAME_ID" odiseo
    assert_fail names_resolve ask
    assert_ok names_resolve ask god
    assert_fail names_resolve local god
    # Un nombre registrado nunca tapa un comando actual
    assert_contains "$(_murb mon --help)" 'monitor'
}

test_names_are_documented_and_complete() {
    source "$URB_HOME/lib/names.sh"
    names_load
    local i help pal; help="$(_murb help)"; pal="$(_murb palette)"
    for i in "${!NAME_IDS[@]}"; do
        assert_contains "$help" "${NAME_LABELS[i]}"
        assert_contains "$pal" "urb ${NAME_IDS[i]}"
        assert_ok grep -q "urb ${NAME_IDS[i]}" "$URB_HOME/docs/COMMANDS.md"
        assert_ok grep -q "urb ${NAME_ENVS[i]/todos/red} ${NAME_ROLES[i]}" "$URB_HOME/docs/COMMANDS.md"
    done
}

test_mimir_delivers_from_urb_and_palette() {
    _mhave || return 0
    export TMPDIR="$HOME/tmp"; mkdir -p "$TMPDIR"
    _mlog 1 0 "$HOME" 'touch lanzado'
    _mstart
    _mkeys 'urb --no-anim mimir lanzado' Enter
    _mwait '1 resultado'
    _mkeys Enter
    _mwait '➤ touch lanzado'
    _mkeys C-u; _mkeys 'clear; urb palette' Enter
    _mwait 'PALETTE'
    _mkeys -l 'mimir'; _mwait '1 matches'
    _mkeys Enter; _mwait '[1] Run'
    _mkeys Enter; _mwait '1 resultado'
    # Al elegir, la paleta también se cierra y el comando queda en la línea
    _mkeys Enter
    _mwait '➤ touch lanzado'
    _mkeys C-u; _mkeys 'clear; urb god ask comparar escaneos' Enter
    _mwait 'q salir'
    _mkeys Enter
    _mwait '➤ urb red scans diff'
    sleep 0.3
    assert_fail test -e "$HOME/lanzado"
    # El resto de órdenes sigue igual, con su código de salida
    _mkeys C-u; _mkeys 'clear; urb nada-de-esto; echo "rc=$? [$URB_PICK_OUT]"' Enter
    _mwait 'rc=2 []'
    assert_eq "$(find "$TMPDIR" -name 'urb-pick.*' | wc -l)" 0
    _mstop
}

test_names_in_zsh_respect_existing_commands() {
    _mhave || return 0
    local out
    printf 'mim() { echo mine; }\n' >"$HOME/.zshrc"
    out="$(_mzsh 'alias mimir recall; whence -w mim; print comp=${_comps[_urb_mimir]}')"
    assert_contains "$out" "URB GOD: 'mim' already exists; use 'urb mimir' instead."
    assert_contains "$out" 'mim: function'
    assert_contains "$out" "recall='noglob _urb_mimir'"
    assert_contains "$out" 'comp=_urb_mimir_complete'
    # La forma por lo que hace solo existe en su entorno
    out="$(_mzsh 'whence -w recall; whence -w mimir' red RED)"
    assert_contains "$out" 'recall: none'
    assert_contains "$out" 'mimir: alias'
    # Sin conflicto, el corto también funciona
    : >"$HOME/.zshrc"
    assert_contains "$(_mzsh 'whence -w mim')" 'mim: alias'
}

# --- Apunte -------------------------------------------------------------------------
test_mimir_records_result_folder_and_skips_private() {
    _mhave || return 0
    local out
    printf 'setopt HIST_IGNORE_SPACE\n' >"$HOME/.zshrc"
    _mzsh $'mkdir "dir uno"; cd "dir uno"\nls nada\nls -a\nls -a\n echo oculto\nexport API_KEY=abc\nmimir --texto\necho uno \\\n  dos' >/dev/null
    out="$(_murb mimir)"
    assert_contains "$out" '~  mkdir "dir uno"; cd "dir uno"'
    assert_contains "$out" '~/dir uno  ls -a'
    assert_eq "$(grep -c 'ls -a' <<<"$out")" 1
    assert_contains "$(grep 'ls nada' <<<"$out")" ' mal '
    assert_contains "$out" 'echo uno \ ↵   dos'
    assert_not_contains "$out" 'oculto'
    assert_not_contains "$out" 'API_KEY'
    assert_not_contains "$out" 'mimir'
    assert_eq "$(stat -c %a "$(_mdir)" "$(_mdir)/mimir.db" | tr '\n' ' ')" '700 600 '
    assert_fail grep -rqa -e oculto -e API_KEY "$(_mdir)"
}

test_mimir_secret_filter() {
    command -v zsh >/dev/null || return 0
    cat >"$HOME/secret" <<'S'
export DB_PASSWORD=hunter2
mytool --password hunter2
mytool --api-key=abc
curl -H "Authorization: Bearer abcdefghijkl" https://x.test
curl -u ana:clave https://x.test
git clone https://ana:clave@x.test/r.git
impacket-psexec lab/ana:Clave1@10.0.0.5
mysql -u root -pclave
evil-winrm -i 10.0.0.5 -u ana -p Clave1
hydra -l ana -p clave ssh://10.0.0.5
sshpass -p clave ssh ana@host
smbclient //10.0.0.5/c -U ana%clave
xfreerdp /u:ana /p:clave /v:10.0.0.5
zip -P clave a.zip b
echo clave | sudo -S id
echo ghp_abcdefghijklmnopqrstuvwxyz
S
    cat >"$HOME/public" <<'S'
ffmpeg -i clase.mkv -vn audio.mp3
nmap -p 80,443 10.0.0.5
ssh -p 2222 ana@host
hydra -l ana -P lista.txt ssh://10.0.0.5
mkdir -p a/b
scp ana@host:/tmp/a .
git clone git@github.com:Urbii22/urb-tools.git
curl -s https://x.test/a?b=1
grep -r contraseñas notas
cat /etc/passwd
docker run -p 8080:80 nginx
sudo apt update
S
    local out
    out="$(zsh -f -c '
        source "$URB_HOME/godmode/zsh/mimir.zsh"
        while IFS= read -r l; do _urb_mimir_secret "$l" || print -r -- "LEAK $l"; done <"$HOME/secret"
        while IFS= read -r l; do _urb_mimir_secret "$l" && print -r -- "LOST $l"; done <"$HOME/public"
        print end' 2>&1)"
    assert_eq "$out" end
}

test_mimir_pause_and_unwritable_store_never_block() {
    _mhave || return 0
    local out
    assert_contains "$(_murb mimir pausa)" 'en pausa'
    _mzsh 'echo durante' >/dev/null
    assert_contains "$(_murb mimir estado)" 'en pausa'
    assert_not_contains "$(_murb mimir 2>&1)" 'durante'
    assert_ok _murb mimir reanuda
    _mzsh 'echo despues' >/dev/null
    assert_contains "$(_murb mimir)" 'echo despues'
    # Con el fichero de apuntes inservible, la terminal sigue y no protesta
    ln -s "$HOME/ajeno" "$(_mdir)/pendiente"
    out="$(_mzsh 'echo sigue$((1+1))')"
    assert_contains "$out" 'sigue2'
    assert_not_contains "$out" 'sysopen'
    assert_fail test -e "$HOME/ajeno"
}

# --- Búsqueda ------------------------------------------------------------------------
test_mimir_order_repeats_and_words() {
    local out id
    _mlog 90 0 "$HOME/master" 'ffmpeg -i clase.mkv -vn audio.mp3'
    _mlog 80 1 "$HOME/otra" 'ffmpeg -i clase.mkv -vn audio.mp3'
    _mlog 5 1 "$HOME/master" 'ffmpeg -i clase.mkv audio.mp3'
    _mlog 3 130 "$HOME" 'ffmpeg -re canción.mp3'
    _mlog 60 0 "$HOME" 'ffmpeg -version'
    out="$(_murb mimir ffmpeg)"
    # Lo que funcionó va antes, con la carpeta donde funcionó
    assert_contains "$(sed -n 1p <<<"$out")" 'ffmpeg -version'
    assert_contains "$(sed -n 2p <<<"$out")" 'hace 1 h        ~/master  ffmpeg -i clase.mkv -vn'
    assert_contains "$(sed -n 3p <<<"$out")" ' int '
    assert_contains "$(sed -n 4p <<<"$out")" ' mal '
    assert_eq "$(wc -l <<<"$out")" 4
    assert_eq "$(_murb mimir CANCION FFmpeg | wc -l)" 1
    assert_eq "$(_murb mimir master vn | wc -l)" 1
    assert_eq "$(_murb mimir -n 1 ffmpeg 2>/dev/null | wc -l)" 1
    assert_status 1 _murb mimir ffmpeg inexistente
    # Los favoritos, primero
    id="$(_murb mimir 're canción' | awk '{print $1}')"
    assert_ok _murb mimir favorito "$id"
    assert_contains "$(_murb mimir ffmpeg | head -n 1)" 'canción'
    # Los comodines y las comillas son texto
    assert_status 1 _murb mimir "%' OR 1=1 --"
}

test_mimir_notes_and_tasks_are_read_live() {
    local root="$XDG_DATA_HOME/urb-tools" out id
    mkdir -p "$root/productivity/_general/Notes" "$root/workspaces/notes"
    printf '# Audio\ncon -vn quita el vídeo\n' >"$root/productivity/_general/Notes/audio.md"
    printf 'apunte del cuaderno\n' >"$root/workspaces/notes/Dev.md"
    ln -s /etc/passwd "$root/productivity/_general/Notes/enlace.md"
    assert_ok _murb tasks add 'convertir las sesiones a audio'
    out="$(_murb mimir audio)"
    assert_contains "$out" 'General/audio  # Audio'
    assert_contains "$out" 'convertir las sesiones a audio'
    assert_contains "$(_murb mimir video)" 'con -vn quita el vídeo'
    assert_contains "$(_murb mimir cuaderno)" 'Dev/notebook'
    assert_not_contains "$(_murb mimir 2>&1)" 'root:'
    id="$(_murb tasks list | awk '{print $3}')"
    _murb tasks 'done' "$id" >/dev/null
    assert_contains "$(_murb mimir sesiones)" 'hecha'
    assert_status 1 _murb mimir -- -vnx
}

test_mimir_terminal_controls_are_neutralised() {
    _mlog 1 0 "$HOME/"$'mal\e]0;x\a' $'printf \e[31mrojo\u202e'
    local out; out="$(_murb mimir rojo)"
    assert_contains "$out" 'printf ?[31mrojo?'
    assert_not_contains "$out" $'\e'
}

# --- Borrar y conservar -----------------------------------------------------------------
test_mimir_delete_and_wipe_leave_no_trace() {
    local id
    _mlog 2 0 /tmp 'echo zanahoria-privada'
    _mlog 1 0 /tmp 'echo otra'
    id="$(_murb mimir zanahoria | awk '{print $1}')"
    assert_ok _murb mimir borra "$id"
    assert_status 1 _murb mimir zanahoria
    assert_fail grep -rqa zanahoria "$(_mdir)"
    assert_status 1 _murb mimir borra "$id"
    assert_status 1 _murb mimir borra '1 OR 1=1'
    assert_contains "$(_murb mimir otra)" 'echo otra'
    assert_ok _murb -y mimir borra --todo
    assert_status 1 _murb mimir otra
    assert_fail grep -rqa 'echo otra' "$(_mdir)"
}

test_mimir_parallel_readers_lose_nothing() {
    local i
    for i in {1..40}; do _mlog 1 0 /tmp "echo n$i"; done
    for i in {1..6}; do _murb mimir >/dev/null 2>&1 & done
    for i in {41..80}; do _mlog 1 0 /tmp "echo n$i"; done
    wait
    assert_eq "$(_murb mimir -n 500 'echo n' | wc -l)" 80
    assert_eq "$(_murb mimir -n 500 'echo n' | sort -u | wc -l)" 80
}

test_mimir_broken_or_newer_store_keeps_notes() {
    local out
    assert_ok _murb tasks add 'tarea a salvo'
    mkdir -p "$(_mdir)"; printf 'esto no es sqlite, es texto largo de relleno\n' >"$(_mdir)/mimir.db"
    out="$(_murb mimir salvo 2>&1)"
    assert_contains "$out" 'No se pueden leer los comandos guardados'
    assert_contains "$out" 'tarea a salvo'
    assert_contains "$(cat "$(_mdir)/mimir.db")" 'esto no es sqlite'
    rm "$(_mdir)/mimir.db"
    python3 -c 'import sqlite3,sys; d=sqlite3.connect(sys.argv[1]); d.execute("PRAGMA user_version=99"); d.commit()' "$(_mdir)/mimir.db"
    assert_contains "$(_murb mimir salvo 2>&1)" 'versión más nueva'
    out="$(URB_PYTHON=/nonexistent _murb mimir salvo 2>&1)"
    assert_contains "$out" 'necesita python3'
}

# --- Pantalla -----------------------------------------------------------------------------
test_mimir_enter_writes_without_running_and_i_changes_folder() {
    _mhave || return 0
    mkdir -p "$HOME/destino" "$HOME/tmp"
    export TMPDIR="$HOME/tmp"
    _mlog 1 0 "$HOME/destino" 'touch lanzado \ && echo "a\nb"'
    _mstart
    _mkeys 'mimir lanzado?' Enter
    _mwait 'Sin resultados'
    _mkeys / ; _mwait 'Buscar'
    _mkeys C-u ; _mkeys 'lanzado' Enter
    _mwait '1 resultado'
    _mkeys Enter
    _mwait '➤ touch lanzado \ && echo "a\nb"'
    sleep 0.3
    assert_fail test -e "$HOME/lanzado"
    _mkeys C-u ; _mkeys 'mimir lanzado' Enter
    _mwait '1 resultado'
    _mkeys i
    _mwait 'MIMIR: '
    _mkeys 'pwd > ~/donde' Enter
    sleep 0.5
    assert_eq "$(cat "$HOME/donde")" "$HOME/destino"
    assert_eq "$(find "$TMPDIR" -name 'urb-pick.*' | wc -l)" 0
    _mstop
}

test_mimir_screen_80x24_favorite_delete_and_cancel() {
    _mhave || return 0
    local i shot
    for i in {1..30}; do _mlog "$((i + 5))" 0 "$HOME" "echo fila$i $(printf 'x%.0s' {1..90})"; done
    _mlog 1 1 "$HOME" 'orden fallida'
    _mstart 80 24
    _mkeys 'mimir' Enter
    _mwait '31 resultados'
    shot="$(_mscreen)"
    assert_contains "$shot" 'q salir'
    assert_contains "$shot" 'x borrar'
    assert_eq "$(awk 'length($0) > 80' <<<"$shot")" ''
    _mkeys End; _mwait 'código 1'
    _mkeys f; _mwait 'es favorito'
    assert_contains "$(_mscreen | sed -n 3p)" 'orden fallida'
    _mkeys x; _mwait '¿Borrar'
    _mkeys n Enter; _mwait '31 resultados'
    _mkeys x; _mwait '¿Borrar'
    _mkeys s Enter; _mwait '30 resultados'
    # Ctrl+C devuelve la terminal como estaba, sin dejar nada escrito
    _mkeys C-c; _mwait '➤'
    _mkeys 'echo eco-$((40+2))' Enter; _mwait 'eco-42'
    assert_eq "$(_mtmux display-message -p '#{alternate_on}#{cursor_flag}')" 01
    _mstop
}

test_mimir_outside_urb_shell_shows_the_command() {
    source "$URB_HOME/tests/test_dashboard.sh"
    _dhave_script || return 0
    _mlog 1 0 "$HOME" 'touch no-lanzar'
    _mim_keys() { sleep 1.5; printf '\n'; sleep 1; printf ' '; sleep 0.5; printf 'q'; sleep 0.3; }
    DISPLAY='' WAYLAND_DISPLAY='' _dpty "$HOME/out" '--no-color mimir' _mim_keys 24 80
    assert_eq "$(_drc "$HOME/out")" 0
    assert_ok grep -aq "usa 'mimir' en la terminal" "$HOME/out"
    assert_fail test -e "$HOME/no-lanzar"
    _dstty_same
    _dscreen_restored "$HOME/out"
}
