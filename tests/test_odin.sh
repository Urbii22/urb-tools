#!/usr/bin/env bash
# ODÍN sin IA: buscador del manual. La pantalla se prueba en un tmux propio.

_ourb() { "$URB_HOME/bin/urb" --no-color "$@"; }

test_odin_answers_real_questions() {
    local out
    out="$(python3 -B - "$URB_HOME" <<'P'
import re, sys
sys.path.insert(0, sys.argv[1] + "/lib")
import odin
first = third = total = 0
for line in open(sys.argv[1] + "/tests/fixtures/odin_preguntas.txt", encoding="utf-8"):
    if line.startswith("#") or not line.strip():
        continue
    question, expected = line.rstrip("\n").split("|", 1)
    found = [r[0] for r in odin.search(question)]
    total += 1
    first += bool(found and re.search(expected, found[0]))
    hit = any(re.search(expected, c) for c in found[:3])
    third += hit
    if not hit:
        print("FALLA", question, found)
print("bien" if total >= 20 and third == total and first >= total * 0.8 else f"{first}/{third}/{total}")
P
)"
    assert_eq "$out" bien
}

# Con preguntas que no se han usado para ajustar las palabras, entre los tres primeros: 18 y 17 de 20 el 01/01/2027
test_odin_unseen_questions_and_keywords() {
    local out
    out="$(python3 -B - "$URB_HOME" <<'P'
import re, sys
sys.path.insert(0, sys.argv[1] + "/lib")
import odin
for name, least in (("odin_sin_ajustar", 17), ("odin_nuevas", 16)):
    cases = [l.rstrip("\n").split("|", 1) for l in open(f"{sys.argv[1]}/tests/fixtures/{name}.txt", encoding="utf-8") if l.strip() and l[0] != "#"]
    hits = sum(any(re.search(e, r[0]) for r in odin.search(q)[:3]) for q, e in cases)
    print("bien" if hits >= least else f"{hits} de {len(cases)}")
print("sobran:", *sorted(set(odin.asked_as()) - set(odin.corpus())))
P
)"
    assert_eq "$out" $'bien\nbien\nsobran:'
}

# La IA solo conoce los comandos de odin.index: uno nuevo del manual tiene que estar ahí
test_odin_index_covers_the_manual() {
    local out
    out="$(python3 -B - "$URB_HOME" <<'P'
import sys
sys.path.insert(0, sys.argv[1] + "/lib")
import odin
ALIAS = set("""ari|backup|blue --help|blue detect|blue ingest|blue rules|blue timeline|blue workspace|config|ctf|demo --comprobar|god --help|god ask
god recall|help guide|help red|help serve|jan|jano demo|logs|network|odi|palette atajos|palette cpu|palette rutas|red campaign|red recon
red recon full versions scripts|red recon quick full|red recon quick versions|red recon slow versions|red recon versions quick|serve --bind|serve --dir
serve --port|sessions popup|tasks --general|tasks --workspace|blue isolate|god isolate|red isolate|vul|vulcano paginas-a-ciegas|workspace""".replace("\n", "|").split("|"))
index, manual = odin.index(), set(odin.corpus())
print("faltan:", *sorted(c for c in manual - set(index) if c[4:] not in ALIAS))
print("sobran:", *sorted(set(index) - manual))
print("vacíos:", *(c for c, (_, text) in index.items() if len(text) < 10 or len(text) > 130))
P
)"
    assert_eq "$out" $'faltan:\nsobran:\nvacíos:'
}

test_odin_only_suggests_existing_commands() {
    local word
    while IFS= read -r word; do
        _ourb help "$word" >/dev/null 2>&1 || [[ "$word" == dashboard ]] || _fail "unknown command in the manual: urb $word"
    done < <(python3 -B -c '
import sys; sys.path.insert(0, sys.argv[1] + "/lib")
import odin
print("\n".join(sorted({path.split()[1] for path in odin.corpus()})))' "$URB_HOME")
}

test_odin_text_ids_and_no_match() {
    local out
    out="$(_ourb odin '¿qué evidencias respaldan f-3?')"
    assert_eq "$(head -n 1 <<<"$out")" 'urb red findings show F-003'
    assert_eq "$(_ourb god ask -n 1 resume C-001 | head -n 1)" 'urb blue cases show C-001'
    assert_eq "$(_ourb odin -n 1 cómo lancé ffmpeg la otra vez | head -n 1)" 'urb mimir ffmpeg'
    assert_status 1 _ourb odin asdf qwerty
    assert_status 2 _ourb odin
    assert_status 2 _ourb odin -n 9 algo
    # Una pregunta es texto, venga lo que venga
    # shellcheck disable=SC2016
    _ourb odin '$(touch pwned)' '`touch pwned`' ../../etc $'\e]0;x\a' >/dev/null 2>&1
    assert_fail test -e pwned
    assert_contains "$(URB_PYTHON=/nonexistent _ourb odin escanear 2>&1)" 'urb manual'
}

test_odin_leaves_the_command_written_up_to_the_first_gap() {
    command -v zsh >/dev/null && command -v tmux >/dev/null || return 0
    source "$URB_HOME/tests/test_mimir.sh"
    _mstart 80 24
    _mkeys 'odin crear un laboratorio nuevo?' Enter
    _mwait 'q salir'
    assert_contains "$(_mscreen)" 'urb red lab new <nombre>'
    assert_eq "$(_mscreen | awk 'length($0) > 80')" ''
    _mkeys Enter
    _mwait '➤ urb red lab new'
    _mkeys -l 'X'; _mwait '➤ urb red lab new X'
    _mkeys C-u; _mkeys 'ask' Enter
    _mwait '¿Qué quieres hacer?'
    _mkeys 'zzzz' Enter; _mwait 'nada claro'
    _mkeys 'comparar escaneos' Enter; _mwait 'scans diff'
    _mkeys C-c; sleep 0.3
    _mkeys 'echo eco-$((40+2))' Enter; _mwait 'eco-42'
    # Las preguntas no llenan la memoria de MÍMIR
    assert_not_contains "$(_murb mimir 2>&1)" 'odin'
    _mstop
}
