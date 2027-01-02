"""Lo que entra y lo que sale de una sesión de TÁRTARO.

Entran copias de archivos normales. Los resultados se leen por un tar que nunca
se extrae: cada archivo se copia con un nombre de URB y solo sale el que se elige.
"""
import errno
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import tarfile
import tempfile
from pathlib import Path

import blue_links
from tartaro_box import BoxError, environment, last, tool, visible

INPUT_MAX, FILES_MAX = 512 * 1024 * 1024, 1000
BLOCK = 1024 * 1024
NOTE = "tartaro-{}.json"


def open_plain(path):
    """Abre un archivo normal sin seguir enlaces ni quedarse esperando en una tubería."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    except OSError as error:
        if error.errno == errno.ELOOP:
            raise BoxError(f"{visible(str(path))} es un enlace", "Usa el archivo al que apunta: readlink -f") from None
        raise BoxError(f"no se puede leer {visible(str(path))}: {error.strerror}") from None
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        os.close(fd)
        raise BoxError(f"{visible(str(path))} no es un archivo normal", "Solo entran archivos. Una carpeta, comprimida: tar czf carpeta.tgz carpeta")
    return os.fdopen(fd, "rb")


def origin(path):
    """(tipo, carpeta, sensible) si el archivo es de un laboratorio o de un espacio de BLUE."""
    for folder in Path(path).resolve().parents:
        if (folder / ".urb-lab").is_file():
            return "red", folder, blue_links.lab_sensitive(folder)
        if (folder / ".urb-blue").is_file():
            return "blue", folder, blue_links.workspace_sensitive(folder)
    return "", None, False


def exported_sensitive(path, sha):
    """¿Salió de una sesión sensible? Lo dice la nota que acompaña a cada exportación."""
    for note in Path(path).resolve().parent.glob(NOTE.format("*")):
        try:
            data = json.loads(note.read_text("utf-8"))
            if data["sensible"] and any(f["sha256"] == sha for f in data["archivos"]):
                return True
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return False


def safe_name(text, used=()):
    """Nombre que no escapa de la carpeta, no se oculta y no engaña en la terminal."""
    text = "".join(c if c.isprintable() and c not in '/\\' and not 0xD800 <= ord(c) <= 0xDFFF else "_" for c in text.strip("/").replace("/", "-"))
    text = re.sub(r"^[.\-\s]+", "_", text).strip() or "_"
    while len(text.encode()) > 180:
        text = text[:-1]
    name, n = text, 1
    while name in used:
        n += 1
        stem, dot, end = text.rpartition(".")
        name = f"{stem}-{n}.{end}" if dot and stem else f"{text}-{n}"
    return name


def take_in(paths, folder, profile):
    """Copia los archivos a la sesión. [{nombre, sha256, bytes}], sensible"""
    folder.mkdir(mode=0o755)
    os.chmod(folder, 0o755)
    rows, used, total, sensitive = [], set(), 0, False
    if len(paths) > 50:
        raise BoxError("son demasiados archivos (máximo 50)", "Júntalos: tar czf archivos.tgz …")
    for path in paths:
        kind, home, secret = origin(path)
        with open_plain(path) as source:
            if profile == "internet" and kind:
                raise BoxError(f"{visible(Path(path).name)} es de {'un laboratorio' if kind == 'red' else 'un espacio de BLUE'} ({visible(home.name)})",
                               "El perfil internet no admite archivos de casos ni de laboratorios. Usa --profile closed")
            name = safe_name(Path(path).name, used)
            used.add(name)
            digest, copied = hashlib.sha256(), 0
            with open(folder / name, "xb") as out:
                while block := source.read(BLOCK):
                    copied += len(block)
                    total += len(block)
                    if total > INPUT_MAX:
                        raise BoxError(f"la entrada pasa de {INPUT_MAX // BLOCK} MB")
                    digest.update(block)
                    out.write(block)
            os.chmod(folder / name, 0o555 if os.fstat(source.fileno()).st_mode & 0o100 else 0o444)
        secret = secret or exported_sensitive(path, digest.hexdigest())
        if secret and profile == "internet":
            raise BoxError(f"{visible(name)} es sensible y no puede entrar en una sesión con internet", "Usa --profile closed")
        sensitive |= secret
        rows.append({"nombre": name, "sha256": digest.hexdigest(), "bytes": copied})
    return rows, sensitive


# --- Resultados ------------------------------------------------------------------------
def snapshot(box, folder, limit):
    """Copia /salida a carpeta con nombres de URB. ([{nombre, archivo, bytes, sha256}], [(nombre, motivo)])"""
    folder.mkdir(mode=0o700)
    good, refused, total, used = [], [], 0, set()
    errors = tempfile.TemporaryFile()
    process = subprocess.Popen([tool("podman") or "podman", "cp", f"{box.name}:/salida/.", "-"], stdout=subprocess.PIPE, stderr=errors,
                               stdin=subprocess.DEVNULL, env=environment())
    try:
        with tarfile.open(fileobj=process.stdout, mode="r|", errors="surrogateescape") as tar:
            for count, item in enumerate(tar):
                shown = visible(re.sub(r"^(\./)+", "", item.name))[:200]
                if item.isdir():
                    continue
                if count > FILES_MAX * 2 or len(good) >= FILES_MAX:
                    refused.append(("…", f"hay más de {FILES_MAX} archivos: solo se leen los primeros"))
                    break
                if item.issym() or item.islnk():
                    refused.append((shown, "es un enlace"))
                    continue
                if not item.isreg() or item.issparse():
                    refused.append((shown, "no es un archivo normal"))
                    continue
                if total + item.size > limit * BLOCK:
                    refused.append((shown, f"con él se pasa de {limit} MB; no se lee nada más"))
                    break
                total += item.size
                name = safe_name(re.sub(r"^(\./)+", "", item.name), used)
                used.add(name)
                target, digest, source = folder / f"{len(good) + 1:04d}", hashlib.sha256(), tar.extractfile(item)
                with open(target, "xb") as out:
                    while block := source.read(BLOCK):
                        digest.update(block)
                        out.write(block)
                good.append({"nombre": name, "dentro": shown, "archivo": target, "bytes": item.size, "sha256": digest.hexdigest()})
    except (tarfile.TarError, EOFError) as error:
        process.kill()
        process.wait()
        errors.seek(0)
        if not good and not refused:
            raise BoxError(f"no se pueden leer los resultados: {last(errors.read()) if process.returncode else error}") from None
        refused.append(("…", "la lectura se ha cortado; puede faltar algo"))
    finally:
        process.stdout.close()
        process.kill()
        process.wait()
        errors.close()
    return good, refused


class Target:
    """Adónde van los resultados: una carpeta, un laboratorio de RED o un caso de BLUE."""
    def __init__(self, text, sensitive):
        self.kind, self.folder, self.case = "folder", None, ""
        if text == "lab" or text.startswith("lab:"):
            lab = text[4:] or os.environ.get("TARTARO_LAB", "")
            if not lab:
                raise BoxError("no hay ningún laboratorio activo", "Elige uno: urb red lab use <nombre>, o usa --to lab:<nombre>")
            try:
                root = blue_links.find_lab(lab)
            except ValueError as error:
                raise BoxError(str(error)) from None
            self.kind, self.folder, self.name = "lab", root / "evidence", f"laboratorio {blue_links.lab_name(root)}"
            self.folder.mkdir(mode=0o700, exist_ok=True)
            self.check(sensitive, blue_links.lab_sensitive(root), "urb red lab sensitive on")
        elif re.fullmatch(r"C-?\d{1,6}", text, re.I):
            self.kind, self.case = "case", "C-" + re.sub(r"\D", "", text).zfill(3)
            self.name = "caso " + self.case
            self.check(sensitive, workspace_sensitive(), "urb blue workspace sensitive on")
            self.blue("cases", "show", self.case)
        else:
            self.folder = Path(text).expanduser()
            self.name = str(self.folder)
        if self.folder is not None and (self.folder.is_symlink() or not self.folder.is_dir()):
            raise BoxError(f"no existe la carpeta {visible(str(self.folder))}", "Créala antes, o usa lab, lab:<nombre> o C-001")

    def check(self, sensitive, marked, command):
        if sensitive and not marked:
            raise BoxError(f"la sesión es sensible y {self.name} no está marcado como sensible", f"Márcalo antes: {command}")

    @staticmethod
    def blue(*words):
        import sys
        done = subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("blue_cli.py")), *words], capture_output=True, text=True,
                              stdin=subprocess.DEVNULL, timeout=120)
        if done.returncode:
            raise BoxError("BLUE no lo acepta: " + last((done.stderr or done.stdout).encode()), "Mira tus casos con: urb blue cases")
        return done.stdout

    def put(self, row):
        """Un archivo a su destino, sin permiso de ejecución y sin pisar nada."""
        if self.kind == "case":
            with tempfile.TemporaryDirectory(prefix="urb-tartaro-") as temp:
                copy = Path(temp) / row["nombre"]
                shutil.copyfile(row["archivo"], copy)
                said = self.blue("cases", "evidence", self.case, str(copy))
            if row["sha256"] not in said:
                raise BoxError(f"el hash de {row['nombre']} no coincide en BLUE")
            return
        place = self.folder / row["nombre"]
        try:
            fd = os.open(place, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        except FileExistsError:
            raise BoxError(f"{row['nombre']} ya existe en {self.name}: no se sobrescribe") from None
        except OSError as error:
            raise BoxError(f"no se puede escribir en {visible(self.name)}: {error.strerror}") from None
        digest = hashlib.sha256()
        try:
            with os.fdopen(fd, "wb") as out, open(row["archivo"], "rb") as source:
                while block := source.read(BLOCK):
                    digest.update(block)
                    out.write(block)
        except OSError as error:
            place.unlink(missing_ok=True)
            raise BoxError(f"no se ha podido copiar {row['nombre']}: {error.strerror}") from None
        if digest.hexdigest() != row["sha256"]:
            place.unlink(missing_ok=True)
            raise BoxError(f"{row['nombre']} ha cambiado durante la copia")

    def sign(self, rows, session):
        """Deja constancia de la procedencia junto a los archivos."""
        if self.kind == "case":
            self.blue("cases", "note", self.case, f"TÁRTARO: {len(rows)} archivo(s) de la sesión {session['id']}, perfil {session['perfil']}"
                      + (", sensible" if session["sensible"] else "") + ": " + ", ".join(r["nombre"] for r in rows)[:1500])
            return
        data = {"sesion": session["id"], "perfil": session["perfil"], "sensible": session["sensible"], "destino": self.name,
                "archivos": [{k: r[k] for k in ("nombre", "sha256", "bytes")} for r in rows]}
        for n in range(1, 1000):
            try:
                fd = os.open(self.folder / NOTE.format(session["id"] + (f"-{n}" if n > 1 else "")), os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            except FileExistsError:
                continue
            with os.fdopen(fd, "w", encoding="utf-8") as out:
                json.dump(data, out, ensure_ascii=False, indent=1)
            return


def workspace_sensitive():
    """¿El espacio activo de BLUE es sensible?"""
    state = Path(os.environ.get("XDG_DATA_HOME") or "~/.local/share").expanduser() / "urb-tools/state/active-blue"
    try:
        name = state.read_text("utf-8").strip()
    except OSError:
        return False
    return blue_links.workspace_sensitive(Path(os.environ.get("URB_BLUE_ROOT") or "~/urb-blue").expanduser() / name)
