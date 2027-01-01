#!/usr/bin/env bash
# Vínculos RED-BLUE y marca sensible. Datos inventados.

_lurb() { "$URB_HOME/bin/urb" --no-color "$@"; }
_lsetup() {
    printf 'LABS_DIR="%s"\nBLUE_DIR="%s"\n' "$HOME/labs" "$HOME/blue" >"$HOME/urb.conf"; export URB_CONFIG_FILE="$HOME/urb.conf"
    cd "$HOME" || return
    _lurb red lab new uno --target 192.0.2.10; _lurb red findings add 'Panel sin clave' --desc 'Visto en /admin'
    printf 'salida inventada\n' >labs/uno/prueba.txt; _lurb red findings evidence F-001 labs/uno/prueba.txt
    _lurb red lab new dos; _lurb red findings add 'Otro distinto'
    _lurb blue workspace new caso; _lurb blue cases new 'Incidente'
} >/dev/null 2>&1

test_links_nothing_is_read_without_one() {
    _lsetup
    assert_contains "$(_lurb blue link)" 'Sin vínculos'
    assert_status 1 _lurb blue link show F-001
    assert_contains "$(_lurb blue link show F-001 2>&1)" 'no está vinculado a ningún laboratorio'
    _lurb blue link add uno >/dev/null
    assert_contains "$(_lurb blue link show F-001 --lab dos 2>&1)" 'no está vinculado a dos'
    assert_contains "$(_lurb blue link add nada 2>&1)" 'no existe el laboratorio'
}

test_links_read_choose_and_revoke() {
    local before out
    _lsetup; before="$(cat labs/uno/.urb-lab labs/uno/findings/F-001.finding | sha256sum)"
    _lurb blue link add uno >/dev/null
    out="$(_lurb blue link show f-1)"
    assert_contains "$out" 'F-001 · Panel sin clave'
    assert_contains "$out" 'Procedencia: RED / uno / F-001'
    assert_contains "$(_lurb blue link copy F-001 --case C-001 2>&1)" 'solo de lectura'
    # Dos laboratorios con el mismo ID: se pregunta
    _lurb blue link add dos >/dev/null
    assert_contains "$(_lurb blue link show F-001 2>&1)" 'existe en varios laboratorios'
    assert_contains "$(_lurb blue link show F-001 --lab dos)" 'Otro distinto'
    _lurb blue link remove dos >/dev/null; _lurb blue link remove uno >/dev/null
    assert_contains "$(_lurb blue link show F-001 2>&1)" 'se retiró'
    assert_contains "$(_lurb blue link)" 'uno | retirado el'
    assert_eq "$(cat labs/uno/.urb-lab labs/uno/findings/F-001.finding | sha256sum)" "$before"
}

test_links_another_lab_with_the_same_name_gets_nothing() {
    _lsetup; _lurb blue link add uno >/dev/null
    mv labs/uno labs/viejo
    assert_contains "$(_lurb blue link show F-001 2>&1)" 'ya no está donde estaba'
    sleep 1; _lurb red lab new uno >/dev/null; sed -i 's/^created=.*/created=2020-01-01 00:00:00/' labs/uno/.urb-lab
    _lurb red findings add 'Impostor' >/dev/null
    assert_contains "$(_lurb blue link show F-001 2>&1)" 'otro con el mismo nombre'
    printf '{roto' >blue/caso/.urb-links
    assert_contains "$(_lurb blue link show F-001 2>&1)" 'no se concede ningún acceso'
}

test_links_copy_keeps_origin_and_sensitive_mark() {
    local out
    _lsetup; _lurb red lab use uno >/dev/null; _lurb red lab sensitive on >/dev/null
    assert_contains "$(_lurb red status)" 'never sent to the cloud'
    _lurb blue link add uno --copy >/dev/null
    assert_contains "$(_lurb blue workspace sensitive)" 'sin marcar'
    out="$(_lurb blue link copy F-001 --case C-001)"
    assert_contains "$out" 'caso queda marcado como sensible'
    assert_contains "$(_lurb blue cases show C-001)" 'RED/uno/F-001/prueba.txt'
    assert_contains "$(_lurb blue status)" 'Sensitive: yes'
    assert_contains "$(_lurb blue link copy F-001 --case C-001)" 'ya estaba'
    # Retirar el vínculo no borra lo copiado, y lo dice
    assert_contains "$(_lurb blue link remove uno)" 'Siguen aquí 1 copia'
    assert_contains "$(_lurb blue cases show C-001)" 'prueba.txt'
    # Una evidencia que apunta fuera del laboratorio no se copia
    _lurb blue link add uno --copy >/dev/null; printf 'evidence=../../urb.conf\n' >>labs/uno/findings/F-001.finding
    assert_contains "$(_lurb blue link copy F-001 --case C-001 2>&1)" 'no está en el laboratorio'
    _lurb blue workspace sensitive off >/dev/null
    assert_contains "$(_lurb blue workspace sensitive)" 'sin marcar'
}
