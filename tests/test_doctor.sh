#!/usr/bin/env bash
# shellcheck shell=bash
# urb doctor lab: dice qué falta antes de empezar y con qué se arregla.

# Un equipo de mentira: solo lo básico y los programas que se pidan
_doctor_bin() {
    local t; mkdir -p "$HOME/bin"
    for t in bash env sh cat sed awk grep head tail id ip df tr cut sort readlink dirname basename mkdir mktemp mv rm uname stat date tput stty wc timeout python3 locale; do
        [[ -e "$HOME/bin/$t" ]] || ln -s "$(command -v "$t")" "$HOME/bin/$t" 2>/dev/null
    done
    # Disco con sitio de sobra: el de verdad depende del equipo
    rm -f "$HOME/bin/df"; _doctor_disk 50000000
    for t in "$@"; do printf '#!/bin/sh\n[ "$1" = -D ] && echo "1. eth0"\nexit 0\n' >"$HOME/bin/$t"; chmod +x "$HOME/bin/$t"; done
}
_doctor_disk() { printf '#!/bin/sh\necho "S 1 1 1 1 M"\necho "/dev/x 90000000 1 %s 1%%%% /"\n' "$1" >"$HOME/bin/df"; chmod +x "$HOME/bin/df"; }
_doctor() { PATH="$HOME/bin" "$URB_HOME/bin/urb" --no-color doctor lab 2>&1; }

test_doctor_lab_without_lab_explains_how_to_start() {
    local out rc
    _doctor_bin nmap tshark dumpcap
    out="$(cd "$HOME" && _doctor)"; rc=$?
    assert_eq "$rc" 1
    assert_contains "$out" 'urb red lab new <nombre> --target <ip>'
    assert_not_contains "$out" 'Objetivo'
}

test_doctor_lab_ready_and_sends_nothing_to_the_target() {
    local out rc urb="$URB_HOME/bin/urb"
    _doctor_bin nmap tshark dumpcap
    rm "$HOME/bin/ip"; printf '#!/bin/sh\necho "$*" >>"$HOME/ip.log"\necho "10.10.10.3 dev tun0 src 10.10.14.2"\n' >"$HOME/bin/ip"; chmod +x "$HOME/bin/ip"
    ( cd "$HOME" && "$urb" red lab new uno --target 10.10.10.3 ) >/dev/null
    out="$(cd "$HOME" && _doctor)"; rc=$?
    assert_eq "$rc" 0 "$out"
    assert_contains "$out" 'Se llega por tun0'; assert_contains "$out" 'Tu usuario puede capturar'; assert_contains "$out" 'Todo listo.'
    assert_eq "$(grep -v 'route get' "$HOME/ip.log")" ''
}

test_doctor_lab_warns_when_the_vpn_is_down() {
    local out
    _doctor_bin nmap tshark dumpcap
    rm "$HOME/bin/ip"; printf '#!/bin/sh\necho "10.10.10.3 via 192.168.1.1 dev eth0"\n' >"$HOME/bin/ip"; chmod +x "$HOME/bin/ip"
    ( cd "$HOME" && "$URB_HOME/bin/urb" red lab new uno --target 10.10.10.3 ) >/dev/null
    out="$(cd "$HOME" && _doctor)"
    assert_eq "$?" 0; assert_contains "$out" 'no está conectada'
    # Los laboratorios también usan las otras redes privadas; una pública es normal
    local net
    for net in 192.168.99.5 172.20.1.1; do
        "$URB_HOME/bin/urb" red target set "$net" >/dev/null
        assert_contains "$(cd "$HOME" && _doctor)" 'no está conectada'
    done
    for net in 172.32.1.1 8.8.8.8; do
        "$URB_HOME/bin/urb" red target set "$net" >/dev/null
        assert_not_contains "$(cd "$HOME" && _doctor)" 'no está conectada'
    done
    "$URB_HOME/bin/urb" red target set 10.10.10.3 >/dev/null
    printf '#!/bin/sh\nexit 2\n' >"$HOME/bin/ip"
    out="$(cd "$HOME" && _doctor)"
    assert_eq "$?" 1; assert_contains "$out" 'No hay camino hasta 10.10.10.3'
}

test_doctor_lab_every_failure_brings_its_command() {
    local out
    _doctor_bin
    out="$(cd "$HOME" && _doctor)"
    assert_contains "$out" 'sudo apt install nmap'
    assert_contains "$out" 'sudo apt install tshark'
    assert_contains "$out" 'sudo apt install wireshark-common'
    if (( EUID != 0 )); then
        printf '#!/bin/sh\nexit 2\n' >"$HOME/bin/dumpcap"; chmod +x "$HOME/bin/dumpcap"
        assert_contains "$(cd "$HOME" && _doctor)" 'wireshark'
    fi
}

test_doctor_lab_looks_at_the_free_space() {
    _doctor_bin nmap tshark dumpcap
    _doctor_disk 3000000; assert_contains "$(cd "$HOME" && _doctor)" '! Disco'
    _doctor_disk 500000;  assert_contains "$(cd "$HOME" && _doctor)" '488 MB libres: es muy poco'
}

test_doctor_lab_target_broken_by_hand() {
    local out
    _doctor_bin nmap tshark dumpcap
    ( cd "$HOME" && "$URB_HOME/bin/urb" red lab new uno --target 10.10.10.3 ) >/dev/null
    find "$HOME" -name .urb-lab -exec sed -i 's/^target=.*/target=$(id)/' {} +
    out="$(cd "$HOME" && _doctor)"
    assert_eq "$?" 1; assert_contains "$out" 'no es válido'
}

test_doctor_rejects_unknown_words_and_keeps_the_general_check() {
    assert_status 2 "$URB_HOME/bin/urb" doctor otro
    assert_status 2 "$URB_HOME/bin/urb" doctor lab otro
    assert_contains "$("$URB_HOME/bin/urb" doctor)" DEPENDENCIES
    assert_contains "$("$URB_HOME/bin/urb" odin todo listo para empezar el laboratorio)" 'urb doctor lab'
}
