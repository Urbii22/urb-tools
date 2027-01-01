"""Hechos de lo que se hace dentro de un equipo: órdenes como root, cuentas, tareas programadas y registros borrados.

Salen de syslog y de los eventos de Windows. Cada patrón empieza por el programa que escribe
la línea: un usuario o una ruta con texto parecido no puede hacerse pasar por él.
"""
import re
from collections import defaultdict

from blue_store import clean
from jano_facts import Fact, count, some, split_gaps

TAG = r"^{}(?:\[\d+\])?: "
SUDO = re.compile(TAG.format("sudo") + r"\s*(?P<user>\S+) : (?:(?P<bad>(?!TTY=)[^;]{1,120}) ; )?(?:TTY=[^;]* ; )?PWD=.*? ; USER=(?P<as>\S+) ; (?:[A-Z]+=[^;]* ; )*COMMAND=(?P<cmd>.*)$")
SU = (re.compile(TAG.format("su") + r"(?:Successful su for (?P<as>\S+) by (?P<user>\S+)|\(to (?P<as2>\S+)\) (?P<user2>\S+) on \S+)"),
      re.compile(TAG.format("su") + r"(?:FAILED su for (?P<as>\S+) by (?P<user>\S+)|FAILED SU \(to (?P<as2>\S+)\) (?P<user2>\S+) on \S+)", re.I))
CRON = re.compile(r"^/?(?:usr/sbin/)?(?:CRON|cron|crond|CROND)(?:\[\d+\])?: \((?P<user>[^)]+)\) CMD \((?P<cmd>.*)\)$")
CRONTAB = re.compile(TAG.format("crontab") + r"\((?P<user>[^)]+)\) REPLACE \((?P<as>[^)]+)\)")
NEW = re.compile(TAG.format("useradd") + r"new user: name=(?P<who>[^,]+), UID=(?P<uid>\d+)")
GONE = re.compile(TAG.format("userdel") + r"delete user '?(?P<who>[^' ]+)'?")
GROUP = (re.compile(TAG.format("(?:usermod|useradd)") + r"add '?(?P<who>[^' ]+)'? to (?:shadow )?group '?(?P<group>[^' ]+)'?"),
         re.compile(TAG.format("gpasswd") + r"user (?P<who>\S+) added by \S+ to group (?P<group>\S+)"))
PASSWORD = re.compile(TAG.format("(?:passwd|chpasswd|usermod)") + r"(?:pam_unix\([^)]*\): password changed for (?P<who>\S+)|change user '(?P<who2>[^']+)' password)")
POWER = {"sudo", "wheel", "admin", "root", "adm", "docker", "lxd", "shadow", "disk"}
# Órdenes que conviene mirar: no son malas por sí mismas
LOOK = (
    (r"\b(useradd|adduser|usermod|userdel|deluser|gpasswd|groupadd|passwd|chpasswd|visudo)\b|/etc/(passwd|shadow|sudoers)", "toca cuentas o permisos"),
    (r"\b(nc|ncat|netcat|socat)\b.*(-e|-c|exec)|/dev/tcp/", "abre una terminal hacia fuera"),
    (r"\b(curl|wget|scp|ftp|tftp)\b", "trae o envía algo por la red"),
    (r"(rm|truncate|shred)\b.*(/var/log|history)|history -c|journalctl.*--vacuum|(stop|disable|mask)\s+\S*(rsyslog|auditd|journald|fail2ban|ufw|firewalld)|\b(ufw\s+disable|setenforce\s+0)\b",
     "borra registros o apaga defensas"),
    (r"\bcrontab\b|/etc/cron|authorized_keys|systemctl\s+enable|/etc/systemd/system", "deja algo que arranca solo"),
    (r"^\S*/(ba|z|da|k)?sh(\s+-[il]+)?$|^\S*/su\b", "abre una terminal con sus permisos"),
)
WINDOWS = {"4720": "se crea una cuenta", "4726": "se borra una cuenta", "4724": "se cambia la contraseña de otra cuenta", "4728": "se añade a alguien a un grupo",
           "4732": "se añade a alguien a un grupo del equipo", "1102": "se borra el registro de seguridad", "4698": "se crea una tarea programada",
           "7045": "se instala un servicio", "4697": "se instala un servicio"}


# En dos pasos: con un solo patrón, una orden llena de «|» tardaría segundos por línea
FETCH = re.compile(r"\b(curl|wget|fetch|base64)\b")
INTO_SHELL = re.compile(r"\|\s*(?:sudo\s+)?[^\s|]*(?:sh|python\d?|perl)\b")


def suspicious(command):
    if (m := FETCH.search(command)) and INTO_SHELL.search(command, m.end()):
        return "descarga o descifra algo y lo ejecuta"
    return next((why for pattern, why in LOOK if re.search(pattern, command)), "")


def short(command):
    return command if len(command) <= 140 else command[:139] + "…"


def actions(events, ctx):
    facts, routine, crons, groups = [], defaultdict(list), defaultdict(list), {}

    def add(kind, event, text, why=(), noise=False):
        facts.append(Fact(f"{kind}|{event.host}|{event.id}", kind, event.t, event.t, event.host, text, [event], list(why), noise=noise, about=(event.host,)))

    for e in events:
        if e.label != "LOG" or e.result:
            continue
        if e.type in WINDOWS:
            add("sistema", e, f"{WINDOWS[e.type]} en {e.host}" + (f" (consta {e.user})" if e.user else ""), [f"evento {e.type} de Windows"])
            continue
        line = e.message
        if m := SUDO.match(line):
            command = clean(m["cmd"])
            if m["bad"]:
                add("root", e, f"{clean(m['user'])} no consigue usar sudo en {e.host}: {short(command)}", [f"sudo lo rechaza: {clean(m['bad'])}"])
            elif why := suspicious(command):
                add("root", e, f"{clean(m['user'])} ejecuta como {clean(m['as'])} en {e.host}: {short(command)}", [why])
            else:
                routine[(e.host, clean(m["user"]), clean(m["as"]))].append((e, command))
        elif m := SU[1].match(line):
            add("root", e, f"{clean(m['user'] or m['user2'])} no consigue pasar a {clean(m['as'] or m['as2'])} en {e.host}", ["su fallido"])
        elif m := SU[0].match(line):
            add("root", e, f"{clean(m['user'] or m['user2'])} pasa a ser {clean(m['as'] or m['as2'])} en {e.host}", ["cambia de usuario con su"])
        elif m := CRON.match(line):
            crons[(e.host, clean(m["user"]), clean(m["cmd"]))].append(e)
        elif m := CRONTAB.match(line):
            add("sistema", e, f"{clean(m['user'])} cambia las tareas programadas de {clean(m['as'])} en {e.host}", ["deja algo que arranca solo"])
        elif m := NEW.match(line):
            # Los paquetes crean cuentas de servicio, con número menor que 1000
            person = int(m["uid"]) >= 1000 or int(m["uid"]) == 0
            add("sistema", e, f"se crea la cuenta {clean(m['who'])} en {e.host}", ["cuenta nueva" + (" con permisos de root" if int(m["uid"]) == 0 else "")] if person else [])
        elif m := GONE.match(line):
            add("sistema", e, f"se borra la cuenta {clean(m['who'])} en {e.host}", ["cuenta borrada"])
        elif m := PASSWORD.match(line):
            add("sistema", e, f"cambia la contraseña de {clean(m['who'] or m['who2'])} en {e.host}", ["contraseña cambiada"])
        elif m := next(filter(None, (p.match(line) for p in GROUP)), None):
            # usermod escribe dos líneas: el grupo y su copia en gshadow
            who = (e.host, clean(m["who"]), clean(m["group"]))
            if who in groups and e.t - groups[who].end <= 5:
                groups[who].events.append(e)
                groups[who].end = e.t
                continue
            add("sistema", e, f"{who[1]} entra en el grupo {who[2]} en {e.host}", ["ese grupo da permisos de administrador"] if who[2] in POWER else [])
            groups[who] = facts[-1]
    for (host, user, target), items in sorted(routine.items()):
        commands = {e.id: command for e, command in items}
        for group in split_gaps([e for e, _ in items], ctx.number("REPITE_ACCESO")):
            names = some(commands[e.id].split(" ")[0].rpartition("/")[2] for e in group)
            text = f"{user} ejecuta como {target} en {host}: {short(commands[group[0].id])}" if len(group) == 1 else \
                f"{user} ejecuta {len(group)} órdenes como {target} en {host} ({names})"
            facts.append(Fact(f"root|{host}|{user}|{group[0].id}", "root", group[0].t, group[-1].t, host, text, group, about=(host,)))
    for (host, user, command), items in sorted(crons.items()):
        why = "" if "run-parts" in command else suspicious(command)      # lo de cada hora y cada día es del sistema
        text = f"cron ejecuta como {user} en {host}: {short(command)}" + (f" ({count(len(items), 'vez', 'veces')})" if len(items) > 1 else "")
        facts.append(Fact(f"cron|{host}|{user}|{items[0].id}", "cron", items[0].t, items[-1].t, host, text, items, [why] if why else [], noise=True, about=(host,)))
    return facts
