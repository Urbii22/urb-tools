"""Vínculos de BLUE con laboratorios de RED y marca «sensible».

Un espacio de BLUE solo lee un laboratorio si lo has vinculado. El vínculo vive
en el espacio (.urb-links); el laboratorio no se toca. Se reconoce por su ruta
y su fecha de creación: otro con el mismo nombre no hereda el permiso.
"""
import json
import os
import re
import tempfile
from pathlib import Path

from blue_store import clean, fingerprint, now

LABS = Path(os.environ.get('URB_LABS_ROOT') or '~/urb-labs').expanduser()
FINDING = re.compile(r'F-?(\d{1,6})', re.I)
COPY_MAX = 200 * 1024 * 1024


def lab_meta(lab):
    """Claves de .urb-lab; vacío si ya no es un laboratorio."""
    marker = Path(lab) / '.urb-lab'
    try:
        if marker.is_symlink() or not marker.is_file():
            return {}
        lines = marker.read_text('utf-8', 'replace')[:65536].splitlines()
    except OSError:
        return {}
    meta = {}
    for line in lines:
        key, sep, value = line.rstrip('\r').partition('=')
        if sep:
            meta.setdefault(key, value)
    return meta or {'name': ''}


def lab_name(lab):
    return clean(lab_meta(lab).get('name') or Path(lab).name)


def lab_sensitive(lab):
    return lab_meta(lab).get('sensitive') == '1'


def find_lab(text):
    """Un nombre de tu carpeta de laboratorios o una ruta."""
    path = Path(text).expanduser() if '/' in text else LABS / text
    path = path.resolve()
    if not lab_meta(path):
        raise ValueError(f'no existe el laboratorio {clean(text)}; los tuyos: urb red lab list')
    return path


# --- Marca sensible del espacio ------------------------------------------------------
def workspace_sensitive(path):
    try:
        return 'sensitive=1' in (path / '.urb-blue').read_text('utf-8').splitlines()
    except OSError:
        return False


def set_sensitive(path, on):
    lines = [l for l in (path / '.urb-blue').read_text('utf-8').splitlines() if not l.startswith('sensitive=')]
    _write(path / '.urb-blue', '\n'.join(lines + (['sensitive=1'] if on else [])) + '\n')


def _write(file, text):
    fd, tmp = tempfile.mkstemp(prefix=file.name + '-', dir=file.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as out:
            out.write(text)
        os.replace(tmp, file)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


# --- Vínculos ------------------------------------------------------------------------
def read(path):
    file = path / '.urb-links'
    if not file.exists():
        return {'version': 1, 'links': [], 'copies': []}
    if file.is_symlink() or file.stat().st_size > 4 * 1024 * 1024:
        raise ValueError('fichero de vínculos no válido: ' + str(file))
    try:
        data = json.loads(file.read_text('utf-8'))
        ok = data['version'] == 1 and all(isinstance(l['lab'], str) for l in data['links']) and isinstance(data['copies'], list)
    except (ValueError, KeyError, TypeError):
        ok = False
    if not ok:
        raise ValueError('fichero de vínculos dañado; no se concede ningún acceso: ' + str(file))
    return data


def save(path, data):
    _write(path / '.urb-links', json.dumps(data, ensure_ascii=False, indent=1) + '\n')


def reachable(link):
    """¿Sigue ahí el mismo laboratorio, y no otro con su nombre?"""
    meta = lab_meta(link['lab'])
    return bool(meta) and meta.get('created', '') == link.get('created', '')


def allowed(path, copy=False):
    """Laboratorios que este espacio puede leer (o copiar) ahora mismo."""
    return [l for l in read(path)['links'] if not l.get('revoked') and reachable(l) and (l.get('copy') or not copy)]


def may_read(path, lab):
    return any(Path(l['lab']) == Path(lab) for l in allowed(path))


def add(path, text, copy):
    lab, data = find_lab(text), read(path)
    meta = lab_meta(lab)
    data['links'] = [l for l in data['links'] if l['lab'] != str(lab) or l.get('revoked')]
    data['links'].append({'lab': str(lab), 'name': lab_name(lab), 'created': meta.get('created', ''), 'copy': copy, 'since': now(), 'revoked': None})
    save(path, data)
    return lab


def remove(path, text):
    data, done = read(path), None
    for link in data['links']:
        if not link.get('revoked') and text in (link['name'], link['lab']):
            link['revoked'], done = now(), link
    if done is None:
        raise ValueError(f'no hay ningún vínculo con {clean(text)}; míralos con: urb blue link')
    save(path, data)
    return done, [c for c in data['copies'] if c['lab'] == done['lab']]


def finding(path, ident, lab=None, copy=False):
    """(laboratorio, F-NNN, campos). Si dos vinculados lo tienen, hay que elegir."""
    match = FINDING.fullmatch(ident.strip())
    if not match:
        raise ValueError('el hallazgo se escribe F-001')
    ident = f'F-{int(match[1]):03d}'
    data = read(path)
    if lab:
        known = [l for l in data['links'] if lab in (l['name'], l['lab'])]
        if not known:
            raise ValueError(f'este espacio no está vinculado a {clean(lab)}. Para leerlo: urb blue link add {clean(lab)}')
    else:
        known = data['links']
        if not known:
            raise ValueError('este espacio no está vinculado a ningún laboratorio: urb blue link add <laboratorio>')
    live = [l for l in known if not l.get('revoked')]
    if not live:
        raise ValueError(f'el vínculo con {known[-1]["name"]} se retiró el {known[-1]["revoked"][:10]}')
    here = [l for l in live if reachable(l)]
    if not here:
        raise ValueError(f'{live[0]["name"]} ya no está donde estaba, o es otro con el mismo nombre')
    hits = [l for l in here if (Path(l['lab']) / 'findings' / f'{ident}.finding').is_file()]
    if not hits:
        raise ValueError(f'{ident} no existe en ' + ', '.join(l['name'] for l in here))
    if len(hits) > 1:
        raise ValueError(f'{ident} existe en varios laboratorios vinculados. Añade --lab con uno de estos: ' + ', '.join(l['name'] for l in hits))
    if copy and not hits[0].get('copy'):
        raise ValueError(f'el vínculo con {hits[0]["name"]} es solo de lectura. Para copiar: urb blue link add {hits[0]["name"]} --copy')
    return Path(hits[0]['lab']), ident, read_finding(Path(hits[0]['lab']), ident)


def read_finding(lab, ident):
    fields = []
    file = lab / 'findings' / f'{ident}.finding'
    if file.is_symlink() or file.stat().st_size > 2 * 1024 * 1024:
        raise ValueError(f'{ident} no es un fichero de hallazgo válido')
    for line in file.read_text('utf-8', 'replace').splitlines():
        key, sep, value = line.partition('=')
        if sep and re.fullmatch(r'[a-z][a-z0-9_]{0,31}', key):
            fields.append((key, clean(value)))
    return fields


def finding_text(lab, ident, fields):
    one = dict(reversed(fields))
    lines = [f'{ident} · {one.get("title", "?")}', f'Procedencia: RED / {lab_name(lab)} / {ident} (solo lectura)',
             f'Estado: {one.get("status", "?")}   Creado: {one.get("created", "?")}   Cambiado: {one.get("updated", "?")}']
    if one.get('desc'):
        lines.append('Descripción: ' + one['desc'])
    for key, label in (('service', 'Servicio'), ('note', 'Nota'), ('evidence', 'Evidencia'), ('log', 'Historial')):
        lines += [f'{label}: {v.replace("|", "  ", 1) if key in ("note", "log") else v}' for k, v in fields if k == key]
    return '\n'.join(lines)


def copy_evidence(db, path, ident, case, lab, add_evidence, history):
    """Copia las evidencias de un hallazgo a un caso, con su procedencia."""
    lab, ident, fields = finding(path, ident, lab, copy=True)
    files = []
    for value in [v for k, v in fields if k == 'evidence']:
        file = (lab / value).resolve()
        if not file.is_relative_to(lab) or not file.is_file() or file.stat().st_size > COPY_MAX:
            raise ValueError(f'no se puede copiar {clean(value)}: no está en el laboratorio o es demasiado grande')
        files.append((value, file))
    if not files:
        raise ValueError(f'{ident} no tiene evidencias que copiar')
    # La marca va antes que los datos: si algo falla a medias, no queda una copia sin ella
    inherited = lab_sensitive(lab) and not workspace_sensitive(path)
    if inherited:
        set_sensitive(path, True)
    data, done = read(path), []
    for value, file in files:
        name = f'RED/{lab_name(lab)}/{ident}/{Path(value).name}'
        digest = fingerprint(file)
        if db.execute('SELECT 1 FROM evidence WHERE case_id=? AND sha256=?', (case, digest)).fetchone():
            done.append((value, digest + ' (ya estaba)'))
            continue
        sha = add_evidence(db, path, case, str(file), name)
        data['copies'].append({'lab': str(lab), 'from': f'{lab_name(lab)}/{ident}', 'file': value, 'sha256': sha, 'case': case, 'when': now()})
        done.append((value, sha))
    fresh = sum(len(sha) == 64 for _, sha in done)
    with db:
        if fresh: history(db, 'case', case, f'copied {fresh} evidence file(s) from RED/{lab_name(lab)}/{ident}')
    save(path, data)
    return lab, ident, done, inherited


def command(db, path, args, ref, add_evidence, history):
    action = args.action
    if action == 'list':
        data = read(path)
        if workspace_sensitive(path):
            print('Espacio sensible: sus datos no salen a la nube')
        if not data['links']:
            print('Sin vínculos. BLUE no lee ningún laboratorio. Para permitirlo: urb blue link add <laboratorio>')
        for l in data['links']:
            state = f'retirado el {l["revoked"][:10]}' if l.get('revoked') else 'inaccesible: ya no está o es otro con su nombre' if not reachable(l) else 'leer y copiar' if l.get('copy') else 'solo leer'
            print(f'{clean(l["name"])} | {state}{" | sensible" if lab_sensitive(l["lab"]) else ""} | {clean(l["lab"])} | desde {l["since"][:10]}')
        for c in data['copies']:
            print(f'Copia: {clean(c["from"])} | {clean(c["file"])} | C-{c["case"]:03d} | sha256={c["sha256"][:16]}…')
        return
    if not args.value:
        raise ValueError(f'uso: urb blue link {action} ' + ('F-001' if action in ('show', 'copy') else '<laboratorio>'))
    if action == 'add':
        lab = add(path, args.value, args.copy)
        print(f'{path.name} puede {"leer y copiar de" if args.copy else "leer"} {lab_name(lab)}. Para retirarlo: urb blue link remove {lab_name(lab)}')
    elif action == 'remove':
        link, copies = remove(path, args.value)
        print(f'Vínculo retirado: {path.name} ya no lee {link["name"]}')
        if copies:
            print(f'Siguen aquí {len(copies)} copia(s) que ya tenías:')
            for c in copies:
                print(f'  C-{c["case"]:03d}  {clean(c["file"])}')
    elif action == 'show':
        print(finding_text(*finding(path, args.value, args.lab)))
    else:
        if not args.case:
            raise ValueError('uso: urb blue link copy F-001 --case C-001')
        lab, ident, done, inherited = copy_evidence(db, path, args.value, ref(db, 'cases', args.case, 'C'), args.lab, add_evidence, history)
        for value, sha in done:
            print(f'Copiado de {lab_name(lab)}/{ident}: {clean(value)} sha256={sha}')
        if inherited:
            print(f'{lab_name(lab)} es sensible: {path.name} queda marcado como sensible')
