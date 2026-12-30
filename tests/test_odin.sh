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

test_odin_only_suggests_existing_commands() {
    local word
    while IFS= read -r word; do
        _ourb help "$word" >/dev/null 2>&1 || [[ "$word" == dashboard ]] || _fail "unknown command in the manual: urb $word"
    done < <(python3 -B -c '
import sys; sys.path.insert(0, sys.argv[1] + "/lib")
import odin
print("\n".join(sorted({path.split()[1] for path in odin.corpus()})))' "$URB_HOME")
}
