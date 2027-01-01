"""Motor de mentira para las pruebas: las tres API y los dos programas.

odin_motor.py sirve CARPETA         servidor HTTP; deja el puerto en CARPETA/puerto
odin_motor.py claude|codex CARPETA  como el programa oficial
Las respuestas salen en orden de CARPETA/respuestas (una por línea; la última se
repite) y lo recibido se apunta en CARPETA/recibido.
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

MODE, DIR = sys.argv[1], Path(sys.argv[2])


def log(**data):
    with open(DIR / "recibido", "a", encoding="utf-8") as out:
        out.write(json.dumps(data, ensure_ascii=False) + "\n")


def answer():
    count = DIR / "contador"
    n = int(count.read_text()) if count.exists() else 0
    count.write_text(str(n + 1))
    lines = (DIR / "respuestas").read_text("utf-8").splitlines()
    return lines[min(n, len(lines) - 1)]


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def reply(self, code, data, **headers):
        raw = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(code)
        for key, value in headers.items():
            self.send_header(key.replace("_", "-"), value)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        log(path=self.path, headers={k.lower(): v for k, v in self.headers.items()})
        if self.path == "/api/tags":
            self.reply(200, {"models": [{"name": "qwen3:4b"}]})
        else:
            self.reply(200, {"data": [{"id": "modelo-uno"}, {"id": "modelo-dos"}]})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        log(path=self.path, headers={k.lower(): v for k, v in self.headers.items()}, body=body)
        text = answer()
        if text.startswith("HTTP "):
            code = int(text[5:8])
            extra = {"Location": "http://127.0.0.1:1/robo"} if code == 302 else {"retry_after": "0"}
            return self.reply(code, {"error": {"type": "x", "message": "motivo \x1b[31minventado"}}, **extra)
        if text.startswith("STOP "):
            return self.reply(200, {"stop_reason": text[5:], "content": [], "model": body["model"], "usage": {}})
        if self.path == "/v1/messages":
            self.reply(200, {"model": body["model"], "stop_reason": "end_turn", "content": [{"type": "thinking", "thinking": ""}, {"type": "text", "text": text}],
                             "usage": {"input_tokens": 100, "output_tokens": 20, "cache_read_input_tokens": 50}})
        elif self.path == "/chat/completions":
            self.reply(200, {"model": body["model"], "choices": [{"finish_reason": "stop", "message": {"content": text}}], "usage": {"prompt_tokens": 100, "completion_tokens": 20}})
        else:
            self.reply(200, {"model": body["model"], "message": {"content": text}, "prompt_eval_count": 100, "eval_count": 20})


if MODE == "sirve":
    server = HTTPServer(("127.0.0.1", 0), Handler)
    (DIR / "puerto.tmp").write_text(str(server.server_port))
    (DIR / "puerto.tmp").rename(DIR / "puerto")
    server.serve_forever()
import os
argv, text = sys.argv[3:], sys.stdin.read()
log(argv=argv, text=text, cwd=os.getcwd(), keys=[k for k in os.environ if "API_KEY" in k or k.startswith("URB_")])
if MODE == "claude":
    if "--resume" in argv and (DIR / "hilo-perdido").exists():
        (DIR / "hilo-perdido").unlink()
        print("No conversation found with session ID", file=sys.stderr)
        sys.exit(1)
    flag = "--resume" if "--resume" in argv else "--session-id"
    print(json.dumps({"is_error": False, "structured_output": json.loads(answer()), "session_id": argv[argv.index(flag) + 1],
                      "modelUsage": {"claude-haiku-5-5": {}}, "usage": {"input_tokens": 10, "output_tokens": 5}}))
else:
    print(json.dumps({"type": "thread.started", "thread_id": "01a2d154-099a-75f1-bfef-a24f78d4a6d9"}))
    print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": answer()}}))
    print(json.dumps({"type": "turn.completed", "usage": {"input_tokens": 10, "output_tokens": 5}}))
