#!/usr/bin/env python3
"""Mide cuántas preguntas acierta ODÍN. No forma parte de la suite: con un motor gasta uso de tu cuenta.

  python3 tests/medir_odin.py                          solo el buscador, sin IA
  python3 tests/medir_odin.py claude sonnet            con un motor (claude, codex, claude-api, deepseek, local) y su modelo
  python3 tests/medir_odin.py claude haiku odin_nuevas   solo una tanda

Solo envía las preguntas inventadas y el manual. Acierta si el comando está entre los propuestos;
«primero» cuenta cuántas veces encabeza la lista. Si el modelo pide datos, hace las mismas vueltas que la app.
"""
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS.parent / "lib"))
import odin

SETS = ("odin_sin_ajustar", "odin_nuevas", "odin_ajenas")
STATE = "Estado actual:\nEntorno: terminal normal.\nLaboratorio elegido: ninguno. Espacio de BLUE: ninguno\n\n"


def with_engine(engine, model, question):
    import odin_ai
    import odin_context as ctx
    import odin_engines as engines
    system, messages, thread, tokens = odin_ai.system_prompt("consulta"), [], "", 0
    text = STATE + ctx.fence([ctx.manual_for(question)]) + "\n\nPregunta: " + question
    for _ in range(1 + odin_ai.MAX_ROUNDS):
        messages.append({"role": "user", "content": text})
        reply = engines.ASK[engine](system, messages[-1:] if engine in engines.OWN_THREAD else messages, model, thread)
        thread, tokens = reply.thread, tokens + reply.sent + reply.got
        messages.append({"role": "assistant", "content": reply.text})
        answer = engines.parse(reply.text)
        if not answer["necesita"]:
            break
        pages = [ctx.manual_for(n.split(":", 1)[1]) for n in answer["necesita"] if n.startswith("manual:")]
        missing = [f"- {n}: no hay laboratorio ni espacio activo" for n in answer["necesita"] if not n.startswith("manual:")]
        text = "\n\n".join(filter(None, (ctx.fence(pages) if pages else "", "No disponible:\n" + "\n".join(missing) if missing else "",
                                         "Datos pedidos. Contesta ya a la pregunta: " + question)))
    return [c for c, _ in answer["comandos"]], tokens


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    engine, model, chosen = (sys.argv[1:] + ["", "", ""])[:3]
    sets = {name: [line.rstrip("\n").split("|", 1) for line in (TESTS / f"fixtures/{name}.txt").open(encoding="utf-8") if line.strip() and line[0] != "#"]
            for name in ([chosen] if chosen else SETS)}
    if engine:
        import odin_engines
        model = model or odin_engines.model_of(engine)
        total = sum(map(len, sets.values()))
        print(f"{engine} con el modelo {model or '(sin elegir)'}: {total} preguntas, unos {total * 15} mil tokens de tu cuenta.")
        if input("¿Empiezo? [s/N] ").strip().casefold() not in ("s", "si", "sí"):
            return print("No se ha enviado nada.")
    for name, cases in sets.items():

        def one(case):
            start = time.time()
            try:
                found, tokens = with_engine(engine, model, case[0]) if engine else ([r[0] for r in odin.search(case[0])[:3]], 0)
            except Exception as error:   # un corte no es una respuesta mala: se dice aparte
                return None, str(error), 0, 0
            return [bool(re.search(case[1], c)) for c in found], found, time.time() - start, tokens

        with ThreadPoolExecutor(1 if engine == "local" else 4) as pool:
            rows = list(pool.map(one, cases))
        done = [r for r in rows if r[0] is not None]
        print(f"{name}: {sum(any(r[0]) for r in done)} de {len(done)}, primero {sum(r[0][:1] == [True] for r in done)}"
              + (f" · {sum(r[2] for r in done) / len(done):.1f} s · {sum(r[3] for r in done) // len(done)} tokens" if engine and done else ""))
        for (question, _), row in zip(cases, rows):
            if row[0] is None or not any(row[0]):
                print(f"   {'sin respuesta' if row[0] is None else 'falla'}: {question} → {row[1]}")


if __name__ == "__main__":
    main()
