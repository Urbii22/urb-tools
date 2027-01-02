#!/usr/bin/env python3
"""ODÍN sin IA: encuentra en el manual el comando que responde a una pregunta.

Solo propone comandos escritos en docs/. No ejecuta nada ni usa la red.
"""
import math
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANUALS = (("docs/EXAMPLES.md", "ejemplos"), ("docs/COMMANDS.md", "manual"), ("docs/ATAJOS.md", "atajos"))
WORDS = ROOT / "commands/odin.words"
INDEX = ROOT / "commands/odin.index"
STOP = set("""a al algo ahora ante aqui asi como con cual cuales cuando de del desde donde el ella en entre era es esa ese
eso esta este esto estan estoy fue ha hace hacer hacia han has hay he la las le lo los mas me mi mis mucho muy no nos o os
para pero poder por porque puedo que quien quiero se ser si sin sobre son su sus tambien te tiene tu tus un una uno
unos y ya yo urb odin forma manera necesito saber puede quisiera gustaria hago hice cosa cosas todo todos toda todas the""".split())
IDS = {"F": "urb red findings show {}", "S": "urb red scans show {}", "E": "urb blue events show {}",
       "A": "urb blue alerts show {}", "C": "urb blue cases show {}"}
ID_LABEL = {"F": "Hallazgo de RED", "S": "Escaneo de RED", "E": "Evento de BLUE", "A": "Alerta de BLUE", "C": "Caso de BLUE"}
RED = {"lab", "target", "status", "recon", "findings", "flags", "notes", "scans", "services", "report"}
BLUE = {"workspace", "ingest", "sources", "events", "detect", "alerts", "cases"}


def fold(text):
    text = unicodedata.normalize("NFD", text.casefold())
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


def stem(word):
    """Raíz corta: escaneo, escaneos y escanear acaban en lo mismo."""
    return word if len(word) <= 4 or word.isdigit() else word[:6].rstrip("aeos")


def tokens(text):
    return [stem(w) for w in re.findall(r"[a-z0-9]+", fold(text)) if w not in STOP and (len(w) > 1 or w.isdigit())]


def plain(text):
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    return re.sub(r"\s+", " ", re.sub(r"[`*]", "", text)).strip(" .:|-—→")


def commands_in(text):
    """Comandos `urb …` entre comillas invertidas, con | escapada de tabla."""
    return [c.replace("\\|", "|").strip() for c in re.findall(r"`(urb [^`]+)`", text)]


def sentence_for(text, command):
    for sentence in re.split(r"(?<=[.;])\s+(?=[A-ZÁÉÍÓÚ`*])", text):
        if command in sentence.replace("\\|", "|"):
            return sentence
    return text


def parse(path, source):
    """Devuelve entradas (comando, descripción, sección, fuente)."""
    entries, section, prefix = [], ["", "", ""], ""
    fenced, pending, heading_cmds = False, "", []
    for raw in path.read_text("utf-8").splitlines():
        line = raw.rstrip()
        if line.lstrip().startswith("```"):
            fenced, pending = not fenced, ""
            continue
        if fenced:
            command, _, comment = line.strip().partition(" #")
            command, comment = command.strip(), comment.strip("# ")
            if command.startswith("#"):
                pending = command.strip("# ")
                continue
            first = command.split(" ", 1)[0]
            if prefix and first in (RED if prefix == "red" else BLUE):
                command = f"urb {prefix} {command}"
            if command.startswith("urb "):
                entries.append([command, comment or pending, section[:], source, 1.0])
            continue
        match = re.match(r"(#{1,4}) (.*)", line)
        if match:
            level = min(len(match[1]), 3) - 1
            section[level:] = [match[2]] + [""] * (2 - level)
            heading_cmds = [[c, "", section[:], source, 0.9] for c in commands_in(match[2])]
            entries.extend(heading_cmds)
            prefix = "blue" if "BLUE" in line else "red" if "informe" in line else ""
            continue
        if not line.strip():
            continue
        # El primer párrafo tras un título explica su comando
        if heading_cmds and not line.startswith(("|", ">")):
            for entry in heading_cmds:
                entry[1] = plain(line)
            heading_cmds = []
        if line.startswith("|"):
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip("|"))]
            base = commands_in(section[2])
            for command in commands_in(cells[0]):
                entries.append([command, plain(" ".join(cells[1:])), section[:], source, 1.0])
            # Tablas de acciones: | `routes` · `gateway` | … | bajo `urb network`
            if base and not cells[0].startswith("`urb") and re.match(r"`[a-z]", cells[0]):
                root = re.split(r" [\[<{]", base[0])[0]
                for action in re.findall(r"`([a-z][^`]*)`", cells[0]):
                    entries.append([f"{root} {action}".replace("\\|", "|"), plain(" ".join(cells[1:])), section[:], source, 1.0])
            continue
        for command in commands_in(line):
            entries.append([command, plain(sentence_for(line.lstrip("-> "), command)), section[:], source, 0.8])
    return entries


def usable(command):
    return len(command) < 110 and not re.search(r"[…;]|\.\.\.|&&|<Tab>", command) and command != "urb"


def route(command):
    """Parte fija del comando, sin argumentos ni ejemplos: urb red lab new."""
    words = []
    for word in command.split():
        if not re.fullmatch(r"[a-z][a-z-]*", word):
            break
        words.append({"ws": "workspace", "task": "tasks", "man": "manual", "tui": "dashboard", "mim": "mimir"}.get(word, word))
    if words[1:2] == ["layout"] and words[2:3] and words[2] not in ("add", "show", "edit", "reset"):
        return "urb layout"   # urb layout god red: lo que sigue son ventanas
    option = re.match(r"urb \w+ (--[a-z-]+)", command)
    if len(words) == 2 and option:
        return f"{' '.join(words)} {option[1]}"   # urb red --kill no es urb red
    depth = 9 if words[1:3] == ["red", "recon"] else 4 if len(words) > 1 and words[1] in ("red", "blue") else 3
    return " ".join(words[:depth])


def index():
    """Comando → (sintaxis, para qué sirve), de commands/odin.index."""
    known = {}
    if INDEX.is_file():
        for line in INDEX.read_text("utf-8").splitlines():
            syntax, mark, text = line.partition(" :: ")
            if mark and not line.startswith("#"):
                known[route(syntax)] = (syntax, text)
    return known


def corpus():
    """Un documento por comando, con todo lo que el manual dice de él."""
    documents = {}
    for name, source in MANUALS:
        path = ROOT / name
        if not path.is_file():
            continue
        for command, text, section, origin, weight in parse(path, source):
            command = re.sub(r"\s+", " ", command)
            if usable(command) and len(route(command).split()) > 1:
                documents.setdefault(route(command), []).append(
                    (command, text, " / ".join(plain(s) for s in section if s), origin, weight))
    return documents


def representative(uses):
    """La sintaxis si existe (deja huecos que rellenar) y la mejor explicación."""
    syntax = [u for u in uses if re.search(r"[<\[]", u[0])] or uses
    command = min(syntax, key=lambda u: (-u[4], len(u[0])))
    text = max(uses, key=lambda u: (bool(u[1]), u[4], u[0] == command[0], -len(u[1])))
    return command[0], text[1] or text[2].split(" / ")[-1], text[3]


def synonyms():
    """Palabra exacta → raíces equivalentes y su peso. Las líneas con ~ son
    verbos comunes: ayudan a decidir, pero pesan poco."""
    groups = {}
    if WORDS.is_file():
        for line in WORDS.read_text("utf-8").splitlines():
            if not line.strip() or line.startswith(("#", "=")):
                continue
            weight = 0.45 if line.startswith("~") else 0.85
            words = re.findall(r"[a-z0-9]+", fold(line))
            for word in words:
                known = groups.setdefault(word, {})
                for other in words:
                    known[stem(other)] = max(weight, known.get(stem(other), 0))
    return groups


def asked_as():
    """Comando → raíces de las palabras con las que se suele pedir (líneas con =)."""
    known = {}
    if WORDS.is_file():
        for line in WORDS.read_text("utf-8").splitlines():
            if line.startswith("="):
                command, _, words = line[1:].partition(":")
                known[command.strip()] = set(tokens(words))
    return known


def expand(question, groups):
    """Cada palabra de la pregunta con sus equivalentes: {raíz: peso}."""
    terms = {}
    for word in re.findall(r"[a-z0-9]+", fold(question)):
        if word in STOP or (len(word) < 2 and not word.isdigit()):
            continue
        related = groups.get(word, {})
        # Un verbo común cuenta poco también cuando coincide tal cual
        own = 0.45 if related and max(related.values()) < 0.5 else 1.0
        terms[stem(word)] = {**related, stem(word): own}
    return terms


def writable(command):
    """Lo que se deja escrito: hasta el primer hueco que debe rellenar la persona."""
    cut = re.search(r"\s*(?:[<\[{]|\s[A-ZÁÉÍÓÚ_]{3,}\b|\b[a-z]+(?:\|[a-z]+)+)", command)
    return command[:cut.start()].rstrip() + " " if cut and cut.start() > 4 else command


def search(question, limit=5):
    results = []
    for kind, number in re.findall(r"\b([FSEAC])-(\d{1,6})\b", question.upper()):
        ref = f"{kind}-{int(number):03d}"
        results.append((IDS[kind].format(ref), f"{ID_LABEL[kind]} {ref}: todo lo registrado", "referencia"))
    terms = expand(question, synonyms())
    if re.search(r"\b(la otra vez|ultima vez|hice|lance|use|aquel comando|ya hice)\b", fold(question)) and terms:
        words = [w for w in re.findall(r"[\w.-]+", question) if tokens(w) and not re.fullmatch(
            r"(otra|ultima|vez|lance|use|aquel|comando|orden)", fold(w))]
        if words:
            results.append(("urb mimir " + " ".join(words), "Buscarlo en lo que ya lanzaste, tus notas y tus tareas", "MÍMIR"))
    documents = []
    frequency = Counter()
    asked, known = asked_as(), index()
    for path, uses in corpus().items():
        words = tokens(path)
        fields = ((set(words), 1.7), (asked.get(path, set()), 1.6), (set(tokens(known.get(path, ("", ""))[1])), 1.3),
                  (set(tokens(" ".join(u[1] for u in uses))), 1.0),
                  (set(tokens(" ".join(u[2] for u in uses))), 0.5),
                  (set(tokens(" ".join(u[0] for u in uses))), 0.4))
        documents.append((path, uses, fields))
        frequency.update(set().union(*(f[0] for f in fields)))
    total = len(documents)
    scored = []
    for path, uses, fields in documents:
        score = found = 0.0
        for related in terms.values():
            best = 0.0
            for word, factor in related.items():
                hit = max((w for f, w in fields if word in f), default=0)
                if hit:
                    best = max(best, factor * hit * math.log(1 + total / (1 + frequency[word])))
            score += best
            found += max(related.values()) if best else 0
        if found:
            # Gana quien cubre más pregunta con menos palabras de más en el comando
            extra = sum(1 for w in set(tokens(path)) if not any(w in related for related in terms.values()))
            whole = sum(max(related.values()) for related in terms.values())
            score *= (0.3 + 0.7 * found / whole) / (1 + 0.12 * extra)
            scored.append((score, *representative(uses)))
    scored.sort(key=lambda s: (-s[0], len(s[1])))
    floor = scored[0][0] * 0.45 if scored else 0
    seen = {r[0] for r in results}
    for score, command, text, origin in scored:
        key = writable(command).strip()
        if score < floor or key in seen or len(results) >= limit:
            continue
        seen.add(key)
        results.append((command, text, origin))
    return results[:limit]


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    question = " ".join(sys.argv[1:])[:500]
    results = search(question)
    for command, text, origin in results:
        text = text if len(text) <= 240 else text[:239].rsplit(" ", 1)[0] + "…"
        print("\x1f".join((command, writable(command), text, origin)))
    return 0 if results else 1


if __name__ == "__main__":
    sys.exit(main())
