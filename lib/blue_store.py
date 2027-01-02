#!/usr/bin/env python3
"""Offline storage primitives for BLUE. Data imported here is never executable."""
import datetime as dt
import hashlib
import ipaddress
import os
import re
import sqlite3
from pathlib import Path

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS sources (
 id INTEGER PRIMARY KEY AUTOINCREMENT, sha256 TEXT NOT NULL UNIQUE,
 filename TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('windows','linux')),
 imported_at TEXT NOT NULL, timezone TEXT, year INTEGER,
 records INTEGER NOT NULL DEFAULT 0, rejected INTEGER NOT NULL DEFAULT 0,
 snapshot TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS events (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 source_id INTEGER NOT NULL REFERENCES sources(id), record INTEGER NOT NULL,
 timestamp_original TEXT NOT NULL, timestamp_utc TEXT,
 host TEXT NOT NULL, event_type TEXT NOT NULL, username TEXT NOT NULL,
 ip TEXT NOT NULL, result TEXT NOT NULL, message TEXT NOT NULL,
 UNIQUE(source_id, record)
);
CREATE INDEX IF NOT EXISTS events_time ON events(timestamp_utc, id);
CREATE INDEX IF NOT EXISTS events_rule ON events(event_type, ip, timestamp_utc);
CREATE INDEX IF NOT EXISTS events_user ON events(username);
CREATE TABLE IF NOT EXISTS alerts (
 id INTEGER PRIMARY KEY AUTOINCREMENT, rule TEXT NOT NULL,
 threshold INTEGER NOT NULL, window_seconds INTEGER NOT NULL, ip TEXT NOT NULL,
 first_time TEXT NOT NULL, last_time TEXT NOT NULL, created TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','investigating','false_positive','confirmed')),
 merged_into INTEGER REFERENCES alerts(id)
);
CREATE INDEX IF NOT EXISTS alerts_group ON alerts(rule,threshold,window_seconds,ip,first_time,last_time);
CREATE TABLE IF NOT EXISTS alert_events (
 alert_id INTEGER NOT NULL REFERENCES alerts(id), event_id INTEGER NOT NULL REFERENCES events(id),
 PRIMARY KEY(alert_id,event_id)
);
CREATE TABLE IF NOT EXISTS cases (
 id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
 created TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending'
 CHECK(status IN ('pending','investigating','false_positive','confirmed','closed'))
);
CREATE TABLE IF NOT EXISTS case_alerts (
 case_id INTEGER NOT NULL REFERENCES cases(id), alert_id INTEGER NOT NULL REFERENCES alerts(id),
 PRIMARY KEY(case_id,alert_id)
);
CREATE TABLE IF NOT EXISTS case_notes (
 id INTEGER PRIMARY KEY AUTOINCREMENT, case_id INTEGER NOT NULL REFERENCES cases(id),
 created TEXT NOT NULL, text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS evidence (
 id INTEGER PRIMARY KEY AUTOINCREMENT, case_id INTEGER NOT NULL REFERENCES cases(id),
 filename TEXT NOT NULL, sha256 TEXT NOT NULL, path TEXT NOT NULL, created TEXT NOT NULL,
 UNIQUE(case_id, sha256)
);
CREATE TABLE IF NOT EXISTS history (
 id INTEGER PRIMARY KEY AUTOINCREMENT, object_type TEXT NOT NULL CHECK(object_type IN ('alert','case')),
 object_id INTEGER NOT NULL, created TEXT NOT NULL, action TEXT NOT NULL
);
"""

# Versión 2: capturas de red, registro web, hechos de JANO y listas. Se guarda en
# PRAGMA user_version; las bases anteriores tienen un 0. Las columnas nuevas llevan
# valor por defecto, así que la 1.0 puede seguir abriendo una base migrada.
VERSION = 3
KINDS = ('windows', 'linux', 'web', 'pcap')
SOURCES_V2 = """
CREATE TABLE sources_v2 (
 id INTEGER PRIMARY KEY AUTOINCREMENT, sha256 TEXT NOT NULL UNIQUE,
 filename TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('windows','linux','web','pcap')),
 imported_at TEXT NOT NULL, timezone TEXT, year INTEGER,
 records INTEGER NOT NULL DEFAULT 0, rejected INTEGER NOT NULL DEFAULT 0,
 snapshot TEXT NOT NULL UNIQUE,
 host TEXT NOT NULL DEFAULT '', clock_offset REAL NOT NULL DEFAULT 0,
 scope TEXT NOT NULL DEFAULT '', tool TEXT NOT NULL DEFAULT '', coverage TEXT NOT NULL DEFAULT ''
)"""
EVENTS_V2 = ("end_utc TEXT", "proto TEXT NOT NULL DEFAULT ''", "src_port INTEGER", "dst_ip TEXT NOT NULL DEFAULT ''",
             "dst_port INTEGER", "name TEXT NOT NULL DEFAULT ''", "method TEXT NOT NULL DEFAULT ''",
             "path TEXT NOT NULL DEFAULT ''", "status INTEGER", "bytes_out INTEGER", "bytes_in INTEGER",
             "packets INTEGER", "packet INTEGER", "stream TEXT NOT NULL DEFAULT ''", "detail TEXT NOT NULL DEFAULT ''")
TABLES_V2 = (
    """CREATE TABLE ioc_lists (
 id INTEGER PRIMARY KEY AUTOINCREMENT, sha256 TEXT NOT NULL UNIQUE, filename TEXT NOT NULL,
 imported_at TEXT NOT NULL, entries INTEGER NOT NULL, rejected INTEGER NOT NULL
)""",
    """CREATE TABLE iocs (
 list_id INTEGER NOT NULL REFERENCES ioc_lists(id) ON DELETE CASCADE, kind TEXT NOT NULL CHECK(kind IN ('ip','net','domain')),
 value TEXT NOT NULL, note TEXT NOT NULL DEFAULT '', PRIMARY KEY(list_id, value)
)""",
    "CREATE TABLE host_names (ip TEXT PRIMARY KEY, name TEXT NOT NULL, origin TEXT NOT NULL)",
    """CREATE TABLE facts (
 id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT NOT NULL UNIQUE, engine TEXT NOT NULL,
 kind TEXT NOT NULL, start_utc TEXT NOT NULL, end_utc TEXT NOT NULL, who TEXT NOT NULL, text TEXT NOT NULL,
 why TEXT NOT NULL, labels TEXT NOT NULL, noise INTEGER NOT NULL, stale INTEGER NOT NULL DEFAULT 0,
 suggestion TEXT NOT NULL DEFAULT '', clues TEXT NOT NULL DEFAULT '[]', other TEXT NOT NULL DEFAULT '',
 decision TEXT NOT NULL DEFAULT '' CHECK(decision IN ('','accepted','discarded')), reason TEXT NOT NULL DEFAULT ''
)""",
    """CREATE TABLE fact_events (
 fact_id INTEGER NOT NULL REFERENCES facts(id) ON DELETE CASCADE, event_id INTEGER NOT NULL REFERENCES events(id),
 PRIMARY KEY(fact_id, event_id)
) WITHOUT ROWID""",
    """CREATE TABLE case_facts (
 case_id INTEGER NOT NULL REFERENCES cases(id), fact_id INTEGER NOT NULL REFERENCES facts(id),
 created TEXT NOT NULL, PRIMARY KEY(case_id, fact_id)
)""",
    "CREATE TABLE jano_log (id INTEGER PRIMARY KEY AUTOINCREMENT, created TEXT NOT NULL, action TEXT NOT NULL)",
    "CREATE TABLE jano_state (key TEXT PRIMARY KEY, value TEXT NOT NULL)",
)

# Versión 3: reglas de VULCANO. Cada alerta guarda qué regla y versión la creó y
# por qué campo se agrupó; las que ya había son de windows_4625, versión 1, por IP.
CHANGES_V3 = (
    "ALTER TABLE alerts ADD COLUMN rule_version INTEGER NOT NULL DEFAULT 1",
    "ALTER TABLE alerts ADD COLUMN group_field TEXT NOT NULL DEFAULT 'ip'",
    "ALTER TABLE alerts ADD COLUMN group_value TEXT NOT NULL DEFAULT ''",
    "UPDATE alerts SET group_value=ip",
    "ALTER TABLE sources ADD COLUMN normal INTEGER NOT NULL DEFAULT 0",
    """CREATE TABLE case_normal (
 case_id INTEGER NOT NULL REFERENCES cases(id), fact_id INTEGER NOT NULL REFERENCES facts(id),
 created TEXT NOT NULL, PRIMARY KEY(case_id, fact_id)
)""",
    """CREATE TABLE rule_versions (
 name TEXT NOT NULL, version INTEGER NOT NULL, text TEXT NOT NULL, created TEXT NOT NULL,
 PRIMARY KEY(name, version)
)""",
    """CREATE TABLE rule_tests (
 id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, version INTEGER NOT NULL, created TEXT NOT NULL,
 bad INTEGER NOT NULL, bad_hit INTEGER NOT NULL, normal INTEGER NOT NULL, false_alarms INTEGER NOT NULL
)""",
    "CREATE TABLE rule_active (name TEXT PRIMARY KEY, version INTEGER NOT NULL, created TEXT NOT NULL)",
)


def to_v2(db):
    db.execute(SOURCES_V2)
    db.execute('INSERT INTO sources_v2(id,sha256,filename,kind,imported_at,timezone,year,records,rejected,snapshot) '
               'SELECT id,sha256,filename,kind,imported_at,timezone,year,records,rejected,snapshot FROM sources')
    db.execute('DROP TABLE sources')
    db.execute('ALTER TABLE sources_v2 RENAME TO sources')
    for column in EVENTS_V2:
        db.execute('ALTER TABLE events ADD COLUMN ' + column)
    for table in TABLES_V2:
        db.execute(table)


def to_v3(db):
    for change in CHANGES_V3:
        db.execute(change)


def migrate(db, path=None):
    """Lleva la base a VERSION en una sola transacción. Con path, antes la copia."""
    version = db.execute('PRAGMA user_version').fetchone()[0]
    if version == VERSION:
        return False
    if version > VERSION:
        raise ValueError('this workspace was created by a newer URB-Tools; update before opening it')
    db.execute('PRAGMA foreign_keys=OFF')   # no tiene efecto dentro de una transacción
    db.execute('BEGIN IMMEDIATE')
    try:
        version = db.execute('PRAGMA user_version').fetchone()[0]
        if version == VERSION:   # otra terminal llegó antes
            db.rollback()
            return False
        if path is not None:
            backup_database(path, max(1, version))
        if version < 2:
            to_v2(db)
        if version < 3:
            to_v3(db)
        if db.execute('PRAGMA foreign_key_check').fetchone():
            raise ValueError('workspace database has broken references; nothing was changed')
        db.execute(f'PRAGMA user_version={VERSION}')
        db.commit()
        return True
    except BaseException:
        db.rollback()
        raise
    finally:
        db.execute('PRAGMA foreign_keys=ON')


def backup_database(path, version):
    """Copia completa junto a la base, antes de cambiar su formato."""
    stamp = dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    target = path.with_name(f'{path.name}.v{version}-{stamp}.bak')
    os.close(os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
    source, copy = sqlite3.connect(str(path), timeout=15), sqlite3.connect(str(target))
    try:
        source.backup(copy)
        if copy.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise ValueError('could not verify the backup copy; nothing was changed')
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    finally:
        copy.close()
        source.close()
    return target


def open_database(path):
    db = connect(path)
    try:
        migrate(db, path)
        return db
    except BaseException:
        db.close()
        raise


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')


def connect(path):
    old = os.umask(0o077)
    try:
        db = sqlite3.connect(str(path), timeout=15)
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('PRAGMA busy_timeout=15000')
        return db
    finally:
        os.umask(old)


def create_database(path):
    db = connect(path)
    try:
        db.executescript(SCHEMA)
        db.commit()
        migrate(db)
    finally:
        db.close()


def valid_name(name):
    return bool(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}', name)) and name not in ('.', '..')


def clean(text):
    return ''.join(ch if ch.isprintable() else ' ' for ch in str(text or '')).strip()


def normalize_ip(text):
    try:
        return str(ipaddress.ip_address(text))
    except ValueError:
        return ''


def parse_timezone(value):
    if not value:
        return None
    if value in ('Z', 'UTC'):
        return dt.timezone.utc
    match = re.fullmatch(r'([+-])(\d\d):(\d\d)', value)
    if not match or int(match[2]) > 23 or int(match[3]) > 59:
        raise ValueError('timezone must be UTC or an explicit offset such as +01:00')
    offset = dt.timedelta(hours=int(match[2]), minutes=int(match[3]))
    return dt.timezone(offset if match[1] == '+' else -offset)


def parse_time(value, timezone=None, require_seconds=False):
    value = value.strip()
    if not value:
        return None
    if not re.match(r'^\d{4}-\d\d-\d\d[T ]\d\d:\d\d', value):
        return None
    if require_seconds and not re.match(r'^\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d', value):
        return None
    fraction = re.search(r':\d\d[.,](\d+)', value)
    if require_seconds and fraction and len(fraction.group(1)) > 6:
        return None
    try:
        parsed = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        if timezone is None:
            return None
        parsed = parsed.replace(tzinfo=timezone)
    return parsed.astimezone(dt.timezone.utc).isoformat(timespec='microseconds')


def fingerprint(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as f:
        while True:
            block = f.read(1024 * 1024)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def visible(prefix, number):
    return f'{prefix}-{number:03d}'


def parse_id(value, prefix):
    m = re.fullmatch(prefix + r'-(\d+)', value, re.IGNORECASE)
    if not m or int(m[1]) < 1:
        raise ValueError(f'invalid {prefix} ID: {value}')
    return int(m[1])
