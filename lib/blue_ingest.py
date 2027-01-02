#!/usr/bin/env python3
"""Streaming source snapshots and event parsing for BLUE."""
import csv
import datetime as dt
import errno
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

from blue_store import clean, normalize_ip, now, parse_time, parse_timezone

csv.field_size_limit(1024 * 1024)


def snapshot(source, directory):
    """Copy once, hashing the exact bytes preserved; reject changing input."""
    try:
        # Un enlace podría traer a la evidencia un archivo que nadie ha elegido
        origin = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError as error:
        if error.errno == errno.ELOOP:
            raise ValueError('source is a symbolic link; use the real file: readlink -f ' + clean(str(source))) from None
        raise
    try:
        fd, temp = tempfile.mkstemp(prefix='.source-', dir=directory)
    except BaseException:
        os.close(origin)
        raise
    digest = hashlib.sha256()
    try:
        with os.fdopen(origin, 'rb') as src, os.fdopen(fd, 'wb') as dst:
            before = os.fstat(src.fileno())
            if not __import__('stat').S_ISREG(before.st_mode):
                raise ValueError('source must be a regular file')
            remaining = before.st_size
            while remaining:
                block = src.read(min(1024 * 1024, remaining))
                if not block:
                    raise ValueError('source changed during import; retry')
                remaining -= len(block)
                digest.update(block)
                dst.write(block)
            after = os.fstat(src.fileno())
            if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (after.st_size, after.st_mtime_ns, after.st_ctime_ns):
                raise ValueError('source changed during import; retry')
            dst.flush()
            os.fsync(dst.fileno())
        return Path(temp), digest.hexdigest()
    except BaseException:
        try:
            os.close(fd)
        except OSError:
            pass
        Path(temp).unlink(missing_ok=True)
        raise


def windows_rows(path, timezone):
    with open(path, encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, strict=True)
        if not reader.fieldnames:
            raise ValueError('CSV has no header')
        names = {x.strip().lower(): x for x in reader.fieldnames if x is not None}
        if len(names) != len(reader.fieldnames):
            raise ValueError('CSV contains duplicate or invalid headers')
        if 'eventid' not in names or 'timestamp' not in names:
            raise ValueError('Windows CSV requires Timestamp and EventID headers')
        def value(row, *keys):
            for key in keys:
                if key in names:
                    return clean(row.get(names[key], ''))
            return ''
        for record, row in enumerate(reader, 2):
            if None in row or any(value is None for value in row.values()):
                yield record, None
                continue
            eventid = value(row, 'eventid')
            stamp = row.get(names['timestamp'], '') or ''
            if not eventid.isdigit():
                yield record, None
                continue
            result = {'4624': 'success', '4625': 'failure'}.get(eventid, '')
            yield record, (stamp, parse_time(stamp, timezone, require_seconds=True), value(row, 'host', 'computer'),
                           eventid, value(row, 'user', 'username'), normalize_ip(value(row, 'ip', 'ipaddress', 'sourceip')),
                           result, row.get(names.get('message', ''), '') or '')


_SYSLOG = re.compile(r'^(?P<month>Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(?P<day>\d{1,2})\s+(?P<time>\d\d:\d\d:\d\d)\s+(?P<host>\S+)\s+(?P<msg>.*)$')
_ISO = re.compile(r'^(?P<stamp>\d{4}-\d\d-\d\dT\S+)\s+(?P<host>\S+)\s+(?P<msg>.*)$')
_SSH = re.compile(r'\b(?P<result>Failed|Accepted) (?:password|publickey) for (?:invalid user )?(?P<user>\S+) from (?P<ip>\S+)')


def linux_rows(path, timezone, year):
    with open(path, encoding='utf-8-sig', errors='strict') as f:
        for record, raw in enumerate(f, 1):
            line = raw.rstrip('\r\n')
            m = _ISO.match(line)
            legacy = None if m else _SYSLOG.match(line)
            if not m and not legacy:
                yield record, None
                continue
            if legacy:
                stamp = line[:legacy.start('host')].rstrip()
                normalized = None
                if year and timezone:
                    try:
                        month = ('Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec').index(legacy['month']) + 1
                        hour, minute, second = map(int, legacy['time'].split(':'))
                        parsed = dt.datetime(year, month, int(legacy['day']), hour, minute, second)
                        normalized = parsed.replace(tzinfo=timezone).astimezone(dt.timezone.utc).isoformat(timespec='microseconds')
                    except ValueError:
                        pass
                host, message = legacy['host'], legacy['msg']
            else:
                stamp = m['stamp']
                normalized = parse_time(stamp, timezone, require_seconds=True)
                host, message = m['host'], m['msg']
            ssh = _SSH.search(message)
            result = ('failure' if ssh['result'] == 'Failed' else 'success') if ssh else ''
            yield record, (clean(stamp), normalized, clean(host), 'ssh_auth' if ssh else 'auth',
                           clean(ssh['user']) if ssh else '', normalize_ip(ssh['ip']) if ssh else '', result, message)


# Apache y Nginx, formatos «common» y «combined», con el servidor delante o sin él
_WEB = re.compile(r'^(?:(?P<vhost>[A-Za-z0-9._-]+)(?::\d+)? )?(?P<ip>[0-9A-Fa-f.:]+) \S+ (?P<user>.{0,200}?) \[(?P<stamp>[^\]]{1,40})\] '
                  r'"(?P<request>(?:[^"\\]|\\.)*)" (?P<status>\d{3}) (?P<size>\d+|-)(?: "(?:[^"\\]|\\.)*" "(?P<agent>(?:[^"\\]|\\.)*)")?')
_WEB_TIME = re.compile(r'(\d{2})/(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)/(\d{4}):(\d{2}:\d{2}:\d{2}) ([+-]\d{2})(\d{2})')


def web_rows(path, host):
    """Peticiones de un registro web. De la dirección no se guardan los valores."""
    from blue_pcap import notice, safe_agent, safe_path
    with open(path, encoding='utf-8-sig', errors='replace') as f:
        for record, raw in enumerate(f, 1):
            m = _WEB.match(raw.rstrip('\r\n'))
            when = _WEB_TIME.fullmatch(m['stamp']) if m else None
            ip = normalize_ip(m['ip']) if m else ''
            if not when or not ip:
                yield record, None
                continue
            month = ('Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec').index(when[2]) + 1
            stamp = parse_time(f'{when[3]}-{month:02d}-{when[1]}T{when[4]}{when[5]}:{when[6]}')
            method, _, rest = m['request'].partition(' ')
            # Una petición que no es HTTP (un ataque, un TLS mal dirigido) también cuenta
            known = re.fullmatch(r'[A-Z]{3,20}', method) and rest
            method, target = (method, safe_path(rest.rsplit(' HTTP/', 1)[0])) if known else ('', '(petición ilegible)')
            sign = notice(rest) if known else ''
            status, size = int(m['status']), int(m['size']) if m['size'] != '-' else 0
            user = '' if m['user'] == '-' else clean(m['user'])[:100]
            yield record, {'timestamp_original': clean(m['stamp']), 'timestamp_utc': stamp, 'host': clean(m['vhost'] or host), 'event_type': 'web',
                           'username': user, 'ip': ip, 'result': '', 'message': f'{ip} {method} {target} → {status}, {size} bytes'.replace('  ', ' '),
                           'proto': 'tcp', 'method': method, 'path': target, 'status': status, 'bytes_in': size,
                           'detail': json.dumps({'agente': safe_agent(m['agent'] or ''), **({'aviso': sign} if sign else {})}, ensure_ascii=False)}


def insert(db, source_id, record, event):
    """Guarda un evento: tupla (accesos) o diccionario (red y web)."""
    if isinstance(event, tuple):
        event = dict(zip(('timestamp_original', 'timestamp_utc', 'host', 'event_type', 'username', 'ip', 'result', 'message'), event))
    event = {'source_id': source_id, 'record': record, **event}
    db.execute(f"INSERT INTO events({','.join(event)}) VALUES({','.join('?' * len(event))})", tuple(event.values()))


def ingest(db, workspace, kind, source, zone, year, scope=None, seconds=900, host=''):
    if str(source).lower().endswith('.evtx'):
        raise ValueError('binary EVTX is not supported; export Windows events to CSV first')
    tz = parse_timezone(zone)
    directory = workspace / 'sources'
    temp, sha = snapshot(source, directory)
    final = directory / (sha + '.source')
    try:
        limited, rows, unread, coverage, names, tool = str(scope or ''), None, 0, '', {}, ''
        if kind == 'pcap' and not db.execute('SELECT 1 FROM sources WHERE sha256=?', (sha,)).fetchone():
            # Puede tardar minutos: se lee antes de bloquear la base
            import blue_pcap
            found, covered, names, unread = blue_pcap.read(temp, scope or blue_pcap.Scope(), seconds)
            rows, coverage, tool = enumerate(found, 1), json.dumps(covered, ensure_ascii=False), blue_pcap.version()
        db.execute('BEGIN IMMEDIATE')
        existing = db.execute('SELECT id,kind,timezone,year,scope FROM sources WHERE sha256=?', (sha,)).fetchone()
        if existing:
            db.rollback()
            if (existing[1], existing[2] or '', existing[3], existing[4]) != (kind, zone or '', year, limited):
                raise ValueError('source already imported with different kind, range or time settings; use a new workspace')
            return existing[0], 0, 0, True
        if final.exists():
            # An interrupted prior transaction may have left a snapshot.
            from blue_store import fingerprint
            if final.is_symlink() or final.stat().st_nlink != 1 or fingerprint(final) != sha:
                raise ValueError('existing snapshot does not match source hash')
        else:
            os.link(temp, final)
            os.chmod(final, 0o400)
        cursor = db.execute('INSERT INTO sources(sha256,filename,kind,imported_at,timezone,year,snapshot,scope,tool,coverage,host) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                            (sha, clean(Path(source).name), kind, now(), zone, year, final.name, limited, tool, coverage, host))
        source_id = cursor.lastrowid
        accepted, rejected = 0, unread
        if rows is None:
            rows = windows_rows(temp, tz) if kind == 'windows' else web_rows(temp, host) if kind == 'web' else linux_rows(temp, tz, year)
        for ip, name in names.items():
            db.execute('INSERT OR IGNORE INTO host_names VALUES(?,?,?)', (ip, name, f'DHCP, SRC-{source_id:03d}'))
        for record, event in rows:
            if event is None:
                rejected += 1
                continue
            insert(db, source_id, record, event)
            accepted += 1
        db.execute('UPDATE sources SET records=?, rejected=? WHERE id=?', (accepted, rejected, source_id))
        db.commit()
        return source_id, accepted, rejected, False
    except BaseException:
        db.rollback()
        raise
    finally:
        temp.unlink(missing_ok=True)
