#!/usr/bin/env python3
"""Aplica una regla de VULCANO y guarda sus alertas, conservando los IDs."""
from blue_store import now
from vulcano_rules import bursts, groups, matches, text


def remember(db, rule):
    """Guarda la regla tal como es en esta versión, para explicar sus alertas."""
    row = db.execute('SELECT text FROM rule_versions WHERE name=? AND version=?', (rule.name, rule.version)).fetchone()
    if row is None:
        db.execute('INSERT INTO rule_versions VALUES(?,?,?,?)', (rule.name, rule.version, text(rule), now()))
    elif row[0] != text(rule):
        raise ValueError(f'la regla {rule.name} ha cambiado y sigue en la versión {rule.version}: súbela en su archivo, o cámbiala con urb vulcano')


def run(db, rule, temporary=False):
    """Devuelve alertas creadas, ampliadas y unidas, y eventos sin hora o sin grupo."""
    db.execute('BEGIN IMMEDIATE')
    try:
        # Con otros números puntuales (--threshold) la versión guardada sigue siendo la suya
        if not temporary:
            remember(db, rule)
        db.execute('CREATE TEMP TABLE IF NOT EXISTS blue_match_ids (id INTEGER PRIMARY KEY)')
        found, unusable = matches(db, rule)
        # Connected components of overlapping triggering windows. A bridge merges
        # old alerts into the lowest ID; old IDs and case references remain valid.
        made = updated = merged = 0
        for events in groups(found):
            who = events[0][1]
            for left, right, _ in bursts(events, rule.count, rule.seconds):
                part = events[left:right + 1]
                ids = [x[0] for x in part]
                db.execute('DELETE FROM blue_match_ids')
                db.executemany('INSERT INTO blue_match_ids VALUES(?)', ((eid,) for eid in ids))
                existing = db.execute(
                    "SELECT DISTINCT a.id FROM alerts a JOIN alert_events ae ON ae.alert_id=a.id JOIN blue_match_ids m ON m.id=ae.event_id "
                    "WHERE a.rule=? AND a.rule_version=? AND a.threshold=? AND a.window_seconds=? AND a.group_field=? AND a.group_value=? "
                    "AND a.merged_into IS NULL ORDER BY a.id",
                    (rule.name, rule.version, rule.count, rule.seconds, rule.group, who)).fetchall()
                if existing:
                    aid = existing[0][0]
                    for (old,) in existing[1:]:
                        db.execute('INSERT OR IGNORE INTO alert_events SELECT ?,event_id FROM alert_events WHERE alert_id=?', (aid, old))
                        db.execute('UPDATE alerts SET merged_into=? WHERE id=?', (aid, old))
                        db.execute("INSERT INTO history(object_type,object_id,created,action) VALUES('alert',?,?,?)", (old, now(), f'merged into A-{aid:03d}'))
                        merged += 1
                    old_count = db.execute('SELECT COUNT(*) FROM alert_events WHERE alert_id=?', (aid,)).fetchone()[0]
                    for eid in ids:
                        db.execute('INSERT OR IGNORE INTO alert_events VALUES(?,?)', (aid, eid))
                    new_count = db.execute('SELECT COUNT(*) FROM alert_events WHERE alert_id=?', (aid,)).fetchone()[0]
                    db.execute('UPDATE alerts SET first_time=MIN(first_time,?),last_time=MAX(last_time,?) WHERE id=?', (part[0][2], part[-1][2], aid))
                    if new_count != old_count:
                        db.execute("INSERT INTO history(object_type,object_id,created,action) VALUES('alert',?,?,?)", (aid, now(), f'events updated: {old_count} -> {new_count}'))
                        updated += 1
                else:
                    cur = db.execute("INSERT INTO alerts(rule,rule_version,threshold,window_seconds,group_field,group_value,ip,first_time,last_time,created) "
                                     "VALUES(?,?,?,?,?,?,?,?,?,?)", (rule.name, rule.version, rule.count, rule.seconds, rule.group, who,
                                                                    who if rule.group == 'ip' else '', part[0][2], part[-1][2], now()))
                    aid = cur.lastrowid
                    db.executemany('INSERT INTO alert_events VALUES(?,?)', ((aid, eid) for eid in ids))
                    db.execute("INSERT INTO history(object_type,object_id,created,action) VALUES('alert',?,?,?)", (aid, now(), 'rule matched; not a confirmed incident'))
                    made += 1
        db.commit()
        return made, updated, merged, unusable
    except BaseException:
        db.rollback()
        raise
