"""Ajustes que ODÍN puede cambiar: una lista cerrada, con antes, después y vuelta atrás.

Fuera quedan, a propósito, los ajustes de la propia IA, las rutas y los límites de RED.
"""
import os
import re
import subprocess
import tempfile
from pathlib import Path

import odin_store

CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or "~/.config").expanduser() / "urb-tools"
HOME = Path(os.environ.get("URB_HOME") or Path(__file__).resolve().parent.parent)
PLAIN = {
    "ANIMATIONS": ("0", "1"), "MENU_ENGINE": ("builtin", "fzf"), "MENU_MOUSE": ("0", "1"), "START_MODE": ("dashboard", "god", "red", "blue"),
    "LOGO_STYLE": ("block", "figlet"), "GOD_HUD_POSITION": ("top", "bottom"), "GOD_MOUSE": ("0", "1"),
    "REFRESH_INTERVAL": range(1, 61), "MONITOR_INTERVAL": range(1, 61), "MONITOR_PROCS": range(3, 51), "LOGS_LIMIT": range(10, 5001),
}
THEMES = ("classic", "matrix", "blood", "cyberpunk", "arctic", "retro", "minimal")
LOOK = {
    "border": ("thin", "rounded", "double", "heavy", "ascii", "none"), "marker": ("▶", "▸", "❯", "➤", "→", "●", "◆", "»", ">", "*"),
    "density": ("compact", "normal", "wide"), "ornament": ("greek", "roman", "norse", "none"), "logo": ("block", "none"),
    "primary": range(256), "electric": range(256), "deep": range(256), "accent": range(256), "label": range(256),
}
COLOR = {"primary": "URB_C_PRIMARY", "electric": "URB_C_ELECTRIC", "deep": "URB_C_DEEP", "accent": "URB_C_GREEN", "label": "URB_C_LABEL",
         "border": "URB_BORDER", "marker": "URB_MARKER", "density": "URB_DENSITY", "ornament": "URB_ORNAMENT", "logo": "URB_LOGO"}


def describe():
    def options(values):
        return f"{values[0]}-{values[-1]}" if isinstance(values, range) else "|".join(values)
    return ("; ".join(f"{k}={options(v)}" for k, v in PLAIN.items()) + f"; <donde>.tema={options(THEMES)}; <donde>.estilo=mitico|sobrio; "
            + "; ".join(f"<donde>.{k}={options(v)}" for k, v in LOOK.items())
            + ". <donde> es red, blue, god o comun. Los colores son de la paleta de 256 de la terminal.")


def check(key, value):
    """(donde, clave, valor) si el cambio está en la lista; si no, ValueError."""
    if key in PLAIN:
        allowed, where = PLAIN[key], ""
    else:
        where, _, key = key.lower().partition(".")
        if where not in ("red", "blue", "god", "comun") or key not in ("tema", "estilo", *LOOK):
            raise ValueError("no es un ajuste que ODÍN pueda cambiar")
        allowed = ("mitico", "sobrio") if key == "estilo" else LOOK.get(key) or (*THEMES, *(p.stem for p in (CONFIG / "themes").glob("*.theme")))
    good = value.isascii() and value.isdigit() and int(value) in allowed if isinstance(allowed, range) else value in allowed
    if not good:
        raise ValueError(f"{value!r} no vale para {key}")
    return where, key, value


def look(where):
    """Lo que se ve ahora en un entorno."""
    script = '. "$1/lib/appearance.sh"; urb_appearance; [ "$URB_APPEARANCE" != classic ] || _urb_palette "$URB_PROFILE"; printf "%s\\n" "$URB_APPEARANCE" "$URB_STYLE" ' + " ".join(f'"${v}"' for v in COLOR.values())
    done = subprocess.run(["bash", "-c", script, "-", str(HOME)], capture_output=True, text=True, timeout=10,
                          env={**os.environ, "URB_PROFILE": "" if where == "comun" else where})
    return dict(zip(("tema", "estilo", *COLOR), done.stdout.split("\n")))


def current(where, key):
    if where:
        return look(where).get(key) or "el de fábrica"
    for path in (Path(os.environ.get("URB_CONFIG_FILE") or CONFIG / "urb.conf"), HOME / "config/default.conf"):
        found = re.findall(rf'^\s*{key}\s*=\s*"?([^"\n]*)"?', odin_store.content(path) or "", re.M)
        if found:
            return found[-1]
    return "?"


def manual_way(where, key, value):
    """El comando con el que harías tú ese cambio."""
    place = "" if where in ("", "comun") else f" --en {where}"
    if not where:
        return f"urb config set {key} {value}"
    return f"urb theme set {value}{place}" if key == "tema" else f"urb theme style {value}{place}" if key == "estilo" else "urb theme edit"


def put(path, text):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".odin-", dir=path.parent)
    with os.fdopen(fd, "w", encoding="utf-8") as out:
        out.write(text)
    os.replace(temp, path)


def apply(changes):
    """Hace los cambios ya comprobados y los apunta para poder deshacerlos."""
    config = Path(os.environ.get("URB_CONFIG_FILE") or CONFIG / "urb.conf")
    files = [config] + [CONFIG / f"{kind}{end}" for kind in ("theme", "style") for end in ("", "-red", "-blue", "-god")]
    files += [CONFIG / "themes" / f"odin-{w}.theme" for w in ("red", "blue", "god", "comun")]
    before = {str(f): odin_store.content(f) for f in files}
    try:
        for where, key, value in changes:
            end = "" if where == "comun" else f"-{where}"
            if not where:
                done = subprocess.run([str(HOME / "bin/urb"), "--no-color", "config", "set", key, value], capture_output=True, text=True, timeout=20)
                if done.returncode:
                    raise OSError((done.stderr or done.stdout).strip()[:200])
            elif key in ("tema", "estilo"):
                put(CONFIG / f"{'theme' if key == 'tema' else 'style'}{end}", value + "\n")
            else:
                own = CONFIG / "themes" / f"odin-{where}.theme"
                now = look(where)["tema"]
                if now != own.stem:   # parte de lo que ves, sin tocar tu tema
                    source = odin_store.content(CONFIG / "themes" / f"{now}.theme")
                    put(own, source if source is not None else f"base={where if now == 'classic' and where != 'comun' else now}\n")
                lines = [l for l in odin_store.content(own).splitlines() if not l.startswith(key + "=")]
                put(own, "\n".join(lines + [f"{key}={value}"]) + "\n")
                put(CONFIG / f"theme{end}", own.stem + "\n")
    finally:
        text = ", ".join(f"{w + '.' if w else ''}{k}={v}" for w, k, v in changes)
        odin_store.remember(text, before)
