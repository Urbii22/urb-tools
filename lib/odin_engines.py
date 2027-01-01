"""Motores de ODÍN. Cada uno recibe texto y devuelve texto: ninguno ejecuta nada.

Solo biblioteca estándar. Las claves salen del llavero o del entorno, viajan en
una cabecera y no se escriben en ningún sitio.
"""
import http.client
import ipaddress
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["respuesta", "comandos", "ajustes", "necesita", "fuentes"],
    "properties": {
        "respuesta": {"type": "string"},
        "comandos": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["comando", "para"],
            "properties": {"comando": {"type": "string"}, "para": {"type": "string"}}}},
        "ajustes": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["clave", "valor"],
            "properties": {"clave": {"type": "string"}, "valor": {"type": "string"}}}},
        "necesita": {"type": "array", "items": {"type": "string"}},
        "fuentes": {"type": "array", "items": {"type": "string"}},
    },
}
MAX_REPLY = 4 * 1024 * 1024
ENGINES = {
    "claude-api": ("API de Claude", "Anthropic (api.anthropic.com)"),
    "deepseek": ("API de DeepSeek", "DeepSeek (api.deepseek.com)"),
    "claude": ("Claude Code", "Anthropic, con tu sesión de Claude Code"),
    "codex": ("Codex CLI", "OpenAI, con tu sesión de Codex"),
    "local": ("Modelo local", "Ollama"),
}
KEYS = {"claude-api": "ANTHROPIC_API_KEY", "deepseek": "DEEPSEEK_API_KEY"}
MODELS = {"claude-api": "AI_MODEL_CLAUDE_API", "deepseek": "AI_MODEL_DEEPSEEK", "claude": "AI_MODEL_CLAUDE",
          "codex": "AI_MODEL_CODEX", "local": "AI_LOCAL_MODEL"}


class EngineError(Exception):
    """Fallo que se puede explicar. hint: qué hacer."""
    def __init__(self, text, hint=""):
        super().__init__(text)
        self.hint = hint


class Reply:
    def __init__(self, text, model, sent=0, got=0, cached=0, thread=""):
        self.text, self.model, self.sent, self.got, self.cached, self.thread = text, model, sent or 0, got or 0, cached or 0, thread


def setting(name, default=""):
    return os.environ.get(name, "") or default


def api(name, default):
    """Dirección de la API. Solo se puede cambiar por una de este equipo (pruebas)."""
    other = os.environ.get(name, "")
    return other if re.fullmatch(r"http://127\.0\.0\.1:\d+", other) else default


def model_of(engine):
    # Nunca el que traiga Codex: suele ser el mayor y agota el límite del plan
    return setting(MODELS[engine]) or {"claude-api": "claude-haiku-5-5", "deepseek": "deepseek-flash", "claude": "sonnet", "codex": "gpt-6-luna"}.get(engine, "")


def seconds():
    value = setting("AI_TIMEOUT", "90")
    return min(600, max(10, int(value))) if value.isdigit() else 90


# --- Claves --------------------------------------------------------------------------
def key_of(engine):
    """(clave, de dónde sale). El entorno manda sobre el llavero."""
    value = os.environ.get(KEYS[engine], "").strip()
    if value:
        return value, "entorno"
    if shutil.which("secret-tool"):
        try:
            done = subprocess.run(["secret-tool", "lookup", "service", "urb-tools", "account", engine],
                                  capture_output=True, text=True, timeout=15, stdin=subprocess.DEVNULL)
            if done.returncode == 0 and done.stdout.strip():
                return done.stdout.strip(), "llavero"
        except (OSError, subprocess.TimeoutExpired):
            pass
    return "", ""


def require_key(engine):
    value, _ = key_of(engine)
    if not value:
        raise EngineError(f"falta la clave de la {ENGINES[engine][0]}", f"Guárdala con: odin clave {engine}")
    if not re.fullmatch(r"[\x21-\x7e]{8,500}", value):
        raise EngineError("la clave guardada tiene caracteres que no valen", f"Guárdala otra vez: odin clave {engine}")
    return value


# --- HTTP ----------------------------------------------------------------------------
class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_):
        return None   # una redirección se llevaría la clave a otro sitio


def call(url, headers=None, body=None, direct=False, timeout=None, retry=True):
    handlers = [_NoRedirect] + ([urllib.request.ProxyHandler({})] if direct else [])
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(url, data, {"Content-Type": "application/json", "User-Agent": "urb-tools", **(headers or {})})
    try:
        with urllib.request.build_opener(*handlers).open(request, timeout=timeout or seconds()) as response:
            raw = response.read(MAX_REPLY + 1)
    except urllib.error.HTTPError as error:
        detail = problem(error.read(65536))
        if retry and error.code in (429, 500, 502, 503, 529):
            wait = error.headers.get("retry-after", "")
            wait = float(wait) if re.fullmatch(r"\d+(\.\d+)?", wait) else 2
            if wait <= 8:
                time.sleep(wait)
                return call(url, headers, body, direct, timeout, False)
        raise EngineError(*explain(error.code, detail)) from None
    except TimeoutError:
        raise EngineError(f"no ha contestado en {timeout or seconds()} s", "Prueba otra vez o sube AI_TIMEOUT") from None
    except (urllib.error.URLError, http.client.HTTPException, OSError) as error:
        if isinstance(getattr(error, "reason", None), TimeoutError):
            raise EngineError(f"no ha contestado en {timeout or seconds()} s", "Prueba otra vez o sube AI_TIMEOUT") from None
        raise EngineError(f"no se puede conectar con {urllib.parse.urlsplit(url).netloc}", "Comprueba la red: urb network check") from None
    if len(raw) > MAX_REPLY:
        raise EngineError("la respuesta es demasiado grande")
    try:
        return json.loads(raw)
    except ValueError:
        raise EngineError("la respuesta no es JSON: puede que esa dirección no sea la del motor") from None


def problem(raw):
    try:
        error = json.loads(raw).get("error", "")
        text = error.get("message", "") if isinstance(error, dict) else str(error)
    except (ValueError, AttributeError):
        text = ""
    return " ".join("".join(c if c.isprintable() else " " for c in text).split())[:300]


def explain(code, detail):
    known = {400: ("no acepta la petición", "Comprueba el modelo elegido: odin ajustes"), 401: ("la clave no vale", "Guárdala otra vez en: odin ajustes"),
             402: ("no queda saldo en esa cuenta", "Recárgala en la web del proveedor o cambia de motor"),
             403: ("esa clave no tiene permiso", "Mira los permisos de la clave en la web del proveedor"),
             404: ("ese modelo no existe o no está en tu cuenta", "Elige otro: odin ajustes"), 413: ("el texto es demasiado largo", "Empieza de cero: odin nuevo"),
             422: ("no acepta la petición", "Comprueba el modelo elegido: odin ajustes"), 429: ("has llegado al límite de uso", "Espera un poco o cambia de motor")}
    text, hint = known.get(code, ("el servicio falla ahora mismo", "Prueba en unos minutos"))
    return f"{text} (HTTP {code})" + (f": {detail}" if detail else ""), hint


def field(data, *path, default=None):
    for step in path:
        try:
            data = data[step]
        except (KeyError, IndexError, TypeError):
            return default
    return data


# --- API de Claude -------------------------------------------------------------------
def claude_headers():
    return {"x-api-key": require_key("claude-api"), "anthropic-version": "2026-10-21"}


def ask_claude_api(system, messages, model, thread):
    body = {"model": model, "max_tokens": 16000, "messages": messages,
            "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            "cache_control": {"type": "ephemeral"},
            "output_config": {"format": {"type": "json_schema", "schema": SCHEMA}}}
    headers = claude_headers()
    if "haiku-4" not in model and "sonnet-4-5" not in model:
        body["output_config"]["effort"] = "low"
    # Estos modelos pueden rechazar preguntas de seguridad legítimas; la API repite
    # la misma petición en otro modelo de Claude y la respuesta dice en cuál.
    if re.fullmatch(r"claude-(opus-5(-5|-6)?|sonnet-5-[56]|fable-5-[12])", model):
        body["fallbacks"] = "default"
        headers["anthropic-beta"] = "server-side-fallback-2026-07-01"
    data = call(api("URB_ODIN_CLAUDE_URL", "https://api.anthropic.com") + "/v1/messages", headers, body)
    stop, usage = data.get("stop_reason"), data.get("usage") or {}
    if stop == "refusal":
        raise EngineError("el modelo ha rechazado la pregunta por sus normas de seguridad", "Explica que es un laboratorio autorizado, o elige otro modelo en: odin ajustes")
    if stop == "max_tokens":
        raise EngineError("la respuesta se ha cortado por larga", "Haz una pregunta más concreta")
    if stop != "end_turn":
        raise EngineError(f"la respuesta no ha terminado bien ({str(stop)[:40]})", "Prueba otra vez")
    texts = [b.get("text", "") for b in data.get("content", []) if b.get("type") == "text"]
    cached = usage.get("cache_read_input_tokens") or 0
    sent = (usage.get("input_tokens") or 0) + cached + (usage.get("cache_creation_input_tokens") or 0)
    return Reply(texts[-1] if texts else "", str(data.get("model", model)), sent, usage.get("output_tokens"), cached)


# --- API de DeepSeek -----------------------------------------------------------------
def ask_deepseek(system, messages, model, thread):
    data = call(api("URB_ODIN_DEEPSEEK_URL", "https://api.deepseek.com") + "/chat/completions",
                {"Authorization": "Bearer " + require_key("deepseek")},
                {"model": model, "messages": [{"role": "system", "content": system}, *messages], "stream": False,
                 "max_tokens": 8000, "thinking": {"type": "disabled"}, "response_format": {"type": "json_object"}})
    stop, usage = field(data, "choices", 0, "finish_reason"), data.get("usage") or {}
    if stop == "length":
        raise EngineError("la respuesta se ha cortado por larga", "Haz una pregunta más concreta")
    if stop == "content_filter":
        raise EngineError("DeepSeek ha filtrado la respuesta", "Cambia la pregunta o el motor")
    return Reply(field(data, "choices", 0, "message", "content", default=""), str(data.get("model", model)),
                 usage.get("prompt_tokens"), usage.get("completion_tokens"), usage.get("prompt_cache_hit_tokens"))


# --- Ollama --------------------------------------------------------------------------
def local_url():
    url = setting("AI_LOCAL_URL", "http://127.0.0.1:11434").rstrip("/")
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username or parts.path:
        raise EngineError("la dirección de Ollama no vale", "Ejemplo: urb config set AI_LOCAL_URL http://127.0.0.1:11434")
    return url, parts.hostname


def loopback(host):
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return host == "localhost"


def ask_local(system, messages, model, thread):
    url, _ = local_url()
    if not model:
        raise EngineError("no has elegido modelo local", "Elígelo en: odin ajustes")
    data = call(url + "/api/chat", None, {"model": model, "stream": False, "format": SCHEMA, "keep_alive": setting("AI_LOCAL_KEEP", "5m"),
                "options": {"num_ctx": 16384}, "messages": [{"role": "system", "content": system}, *messages]}, direct=True)
    return Reply(field(data, "message", "content", default=""), str(data.get("model", model)), data.get("prompt_eval_count"), data.get("eval_count"))


# --- Claude Code y Codex ---------------------------------------------------------------
def empty_folder():
    """Carpeta vacía desde la que se lanzan: no ven ningún proyecto tuyo."""
    path = Path(os.environ.get("XDG_DATA_HOME") or "~/.local/share").expanduser() / "urb-tools/odin/vacio"
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if any(path.iterdir()):
        raise EngineError(f"la carpeta {path} debería estar vacía", "Mira qué hay dentro y vacíala")
    return path


def program(engine):
    return shutil.which(setting("URB_ODIN_" + engine.upper(), engine))


def run(argv, text, name):
    # ANTHROPIC_API_KEY haría que Claude Code cobrara por la API en vez de usar tu plan
    env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "DEEPSEEK_API_KEY")
           and not k.startswith(("CLAUDECODE", "CLAUDE_CODE_", "URB_"))}
    process = subprocess.Popen(argv, cwd=empty_folder(), env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               start_new_session=True)
    try:
        out, err = process.communicate(text.encode("utf-8"), timeout=seconds())
    except BaseException as error:
        try:
            os.killpg(process.pid, signal.SIGTERM)
            process.wait(3)
        except (OSError, subprocess.TimeoutExpired):
            process.kill()
        if isinstance(error, subprocess.TimeoutExpired):
            raise EngineError(f"{name} no ha contestado en {seconds()} s", "Prueba otra vez o sube AI_TIMEOUT") from None
        raise
    return process.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace")


def last_line(text):
    lines = [" ".join("".join(c if c.isprintable() else " " for c in l).split()) for l in text.splitlines() if l.strip()]
    return lines[-1][:300] if lines else "sin explicación"


def ask_claude(system, messages, model, thread):
    exe = program("claude")
    if not exe:
        raise EngineError("Claude Code no está instalado", "Instálalo y entra con tu cuenta, o elige otro motor: odin ajustes")
    new = thread or str(uuid.uuid4())
    argv = [exe, "-p", "--output-format", "json", "--tools", "", "--strict-mcp-config", "--safe-mode", "--disable-slash-commands",
            "--system-prompt", system, "--json-schema", json.dumps(SCHEMA)]
    argv += ["--model", model] if model else []
    argv += ["--resume", thread] if thread else ["--session-id", new]
    code, out, err = run(argv, messages[-1]["content"], "Claude Code")
    try:
        data = json.loads(out)
        data = data[-1] if isinstance(data, list) else data
    except (ValueError, IndexError):
        raise EngineError("Claude Code ha fallado: " + last_line(err or out), "Comprueba que funciona solo: claude -p hola") from None
    if code or data.get("is_error"):
        raise EngineError("Claude Code ha fallado: " + last_line(str(data.get("result") or err)), "Comprueba que funciona solo: claude -p hola")
    usage = data.get("usage") or {}
    cached = usage.get("cache_read_input_tokens") or 0
    sent = (usage.get("input_tokens") or 0) + cached + (usage.get("cache_creation_input_tokens") or 0)
    answer = data.get("structured_output")
    used = data.get("modelUsage") if isinstance(data.get("modelUsage"), dict) else {}
    return Reply(json.dumps(answer) if isinstance(answer, dict) else str(data.get("result", "")), next(iter(used), model or "el de tu sesión"),
                 sent, usage.get("output_tokens"), cached, str(data.get("session_id") or new))


CODEX_OFF = ("shell_tool", "unified_exec", "apps", "plugins", "hooks", "multi_agent_v2", "image_generation", "view_image", "browser_use", "computer_use")


def ask_codex(system, messages, model, thread):
    exe = program("codex")
    if not exe:
        raise EngineError("Codex no está instalado", "Instálalo y entra con tu cuenta, o elige otro motor: odin ajustes")
    with tempfile.TemporaryDirectory(prefix="urb-odin-") as temp:
        schema = Path(temp) / "formato.json"
        schema.write_text(json.dumps(SCHEMA), "utf-8")
        argv = [exe, "exec"] + (["resume"] if thread else ["--sandbox", "read-only", "--color", "never"])
        argv += ["--json", "--skip-git-repo-check", "--ignore-user-config", "--ignore-rules", "--web-search", "disabled",
                 "--effort", "low", "-c", 'sandbox_mode="read-only"', "--output-schema", str(schema)]
        for feature in CODEX_OFF:
            argv += ["--disable", feature]
        argv += ["--model", model] if model else []
        argv += [thread, "-"] if thread else ["-"]
        text = messages[-1]["content"] if thread else system + "\n\n" + messages[-1]["content"]
        code, out, err = run(argv, text, "Codex")
    answer, usage, failure = "", {}, ""
    for line in out.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        kind = event.get("type")
        if kind == "thread.started":
            thread = str(event.get("thread_id", thread))
        elif kind == "item.completed" and field(event, "item", "type") == "agent_message":
            answer = str(field(event, "item", "text", default=""))
        elif kind == "turn.completed":
            usage = event.get("usage") or {}
        elif kind in ("turn.failed", "error"):
            failure = str(field(event, "error", "message", default="") or event.get("message", ""))
    if code or not answer:
        raise EngineError("Codex ha fallado: " + last_line(failure or err), "Comprueba que funciona solo: codex exec hola")
    return Reply(answer, model or "el de Codex", usage.get("input_tokens"), usage.get("output_tokens"), usage.get("cached_input_tokens"), thread)


ASK = {"claude-api": ask_claude_api, "deepseek": ask_deepseek, "local": ask_local, "claude": ask_claude, "codex": ask_codex}
OWN_THREAD = ("claude", "codex")   # guardan la conversación ellos; a los demás se les manda entera


# --- Destino y estado ------------------------------------------------------------------
def external(engine, model=""):
    """¿Salen los datos a un tercero? Ollama también sirve modelos en la nube."""
    return engine != "local" or bool(re.search(r"[:-]cloud$", model))


def destination(engine, model=""):
    if engine != "local":
        return ENGINES[engine][1]
    _, host = local_url()
    if external(engine, model):
        return f"Ollama en la nube, a través de {host}"
    return "este equipo" if loopback(host) else f"{host}, fuera de esta máquina"


def needs_consent(engine, model=""):
    return external(engine, model) or not loopback(local_url()[1])


def ready(engine):
    """(listo, explicación) sin gastar nada."""
    if engine in KEYS:
        _, origin = key_of(engine)
        return bool(origin), {"entorno": f"clave en {KEYS[engine]}", "llavero": "clave en el llavero", "": "sin clave"}[origin]
    if engine in OWN_THREAD:
        return (True, "instalado") if program(engine) else (False, "no instalado")
    try:
        names = models("local")
    except EngineError as error:
        return False, str(error)
    return bool(names), f"{len(names)} modelo(s)" if names else "Ollama responde, pero no tiene modelos"


def models(engine):
    """Modelos que ofrece ese motor a esta cuenta."""
    if engine == "claude-api":
        data = call(api("URB_ODIN_CLAUDE_URL", "https://api.anthropic.com") + "/v1/models?limit=100", claude_headers(), timeout=15)
        names = [m.get("id") for m in data.get("data", [])]
    elif engine == "deepseek":
        data = call(api("URB_ODIN_DEEPSEEK_URL", "https://api.deepseek.com") + "/models", {"Authorization": "Bearer " + require_key("deepseek")}, timeout=15)
        names = [m.get("id") for m in data.get("data", [])]
    elif engine == "local":
        names = [m.get("name") for m in call(local_url()[0] + "/api/tags", direct=True, timeout=5, retry=False).get("models") or []]
    else:
        names = ["sonnet", "haiku"] if engine == "claude" else ["gpt-6-luna"]
    return [n for n in names if isinstance(n, str) and re.fullmatch(r"[A-Za-z0-9_.:/-]{1,100}", n)]


def parse(text):
    """El formato acordado, comprobado campo a campo. Lo que no encaja se descarta."""
    text = (text or "").strip()
    fence = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.S)
    try:
        data = json.loads(fence[1] if fence else text)
    except ValueError:
        data = None
    if not isinstance(data, dict) or not isinstance(data.get("respuesta"), str):
        raise EngineError("el modelo no ha contestado con el formato acordado", "Prueba otra vez o elige un modelo mayor: odin ajustes")
    def pairs(name, a, b):
        rows = data.get(name) if isinstance(data.get(name), list) else []
        return [(r[a].strip(), str(r.get(b, "")).strip()) for r in rows if isinstance(r, dict) and isinstance(r.get(a), str) and r[a].strip()]
    def words(name):
        return [w.strip() for w in (data.get(name) if isinstance(data.get(name), list) else []) if isinstance(w, str) and w.strip()]
    return {"respuesta": data["respuesta"].strip()[:20000], "comandos": pairs("comandos", "comando", "para")[:5],
            "ajustes": pairs("ajustes", "clave", "valor")[:8], "necesita": words("necesita")[:6], "fuentes": words("fuentes")[:20]}
