#!/usr/bin/env python3
"""Los hechos de JANO: una función por cada tipo.

Cada función recibe los eventos ya leídos y devuelve hechos: hora, frase,
motivo y los eventos de los que sale. No abre ficheros, no usa la red ni IA:
los mismos eventos dan siempre los mismos hechos.
"""
import ipaddress
import statistics
from collections import defaultdict
from dataclasses import dataclass, field

ENGINE = "1"
SERVICE_USERS = {"system", "local service", "network service", "anonymous logon", "-", ""}


@dataclass
class Fact:
    key: str            # estable: el mismo hecho conserva su ID al recalcular
    kind: str
    start: float
    end: float
    who: str
    text: str
    events: list
    why: list = field(default_factory=list)      # con motivo es llamativo (!)
    noise: bool = False                          # se esconde, nunca se borra
    suggestion: str = ""
    clues: list = field(default_factory=list)
    other: str = ""
    about: tuple = ()                            # IP y nombres para cruzar hechos

    @property
    def labels(self):
        order = ("LOG", "WEB", "DNS", "PCAP")
        found = {event.label for event in self.events}
        return "+".join(name for name in order if name in found)


# --- Frases ---------------------------------------------------------------------
def lapse(seconds):
    seconds = max(0, seconds)
    if seconds < 1:
        return "menos de 1 s"
    if seconds < 120:
        return f"{seconds:.0f} s"
    if seconds < 7200:
        return f"{seconds / 60:.0f} min"
    if seconds < 172800:
        return f"{seconds / 3600:.0f} h"
    return f"{seconds / 86400:.0f} días"


def amount(size):
    for unit, value in (("GB", 1e9), ("MB", 1e6), ("KB", 1e3)):
        if size >= value:
            text = f"{size / value:.1f}" if size / value < 10 else f"{size / value:.0f}"
            return text.replace(".", ",").removesuffix(",0") + " " + unit
    return f"{size} bytes"


def count(number, one, many):
    return f"1 {one}" if number == 1 else f"{number:,} {many}".replace(",", ".")


def some(values, limit=3):
    values = sorted(set(v for v in values if v))
    return ", ".join(values[:limit]) + (f" y {len(values) - limit} más" if len(values) > limit else "")


class Context:
    """Límites, redes internas y nombres de equipo."""

    def __init__(self, limits, names=None, watch=None):
        self.limits, self.names = limits, names or {}
        self.listed = watch.find if watch else lambda value: ""
        self.networks = [ipaddress.ip_network(n) for n in limits["INTERNAS"].split()]
        self._internal = {}

    def number(self, key):
        return float(self.limits[key])

    def ports(self, key):
        return {int(p) for p in self.limits[key].split()}

    def internal(self, ip):
        if ip not in self._internal:
            try:
                address = ipaddress.ip_address(ip)
                self._internal[ip] = any(address.version == n.version and address in n for n in self.networks)
            except ValueError:
                self._internal[ip] = False
        return self._internal[ip]

    def show(self, ip):
        return self.names.get(ip) or ip or "un sitio sin IP"


def bursts(items, seconds, enough):
    """Tramos en los que `enough(ventana)` se cumple dentro de `seconds`. Une los
    que se pisan. `items` va por hora; devuelve pares (primero, último)."""
    found, left = [], 0
    for right in range(len(items)):
        while items[right].t - items[left].t > seconds:
            left += 1
        if enough(items[left:right + 1] if right - left < 4000 else items[right - 4000:right + 1]):
            if found and left <= found[-1][1]:
                found[-1] = (found[-1][0], right)
            else:
                found.append((left, right))
    return found


def split_gaps(items, seconds):
    """Parte una lista por los huecos de más de `seconds`."""
    group = []
    for item in items:
        if group and item.t - group[-1].t > seconds:
            yield group
            group = []
        group.append(item)
    if group:
        yield group


# --- Accesos, de los logs de Windows y Linux --------------------------------------
def logins(events, ctx):
    window, minimum = ctx.number("VENTANA_ACCESO"), int(ctx.number("FALLOS_ACCESO"))
    places = defaultdict(list)
    for event in events:
        if event.result in ("success", "failure") and event.label == "LOG":
            # Sin IP no se sabe desde dónde: se agrupa por usuario
            places[(event.host, event.ip or f"?{event.user}")].append(event)
    facts = []
    for (host, place), items in sorted(places.items()):
        origin = "" if place.startswith("?") else f" desde {ctx.show(place)}"
        about = (place, host)
        failures = [e for e in items if e.result == "failure"]
        for group in split_gaps(failures, window):
            users = some(e.user for e in group)
            if len(group) == 1:
                text = f"{users or 'alguien'} no consigue entrar en {host}{origin}"
            else:
                text = f"{count(len(group), 'acceso fallido', 'accesos fallidos')} a {host}{origin} ({users or 'sin usuario'})"
            why = []
            if len(group) >= minimum:
                why.append(f"{len(group)} fallos seguidos en {lapse(group[-1].t - group[0].t)}")
            facts.append(Fact(f"fallos|{host}|{place}|{group[0].id}", "fallos", group[0].t, group[-1].t, host, text, group, why, about=about))
        people = defaultdict(list)
        for event in items:
            if event.result == "success":
                people[event.user].append(event)
        for user, entries in sorted(people.items()):
            service = user.lower() in SERVICE_USERS or user.endswith("$")
            for group in split_gaps(entries, ctx.number("REPITE_ACCESO")):
                first = group[0]
                before = [e for e in failures if first.t - window <= e.t <= first.t]
                text = f"{user or 'alguien'} inicia sesión en {host}{origin}"
                if len(before) >= minimum:
                    fact = Fact(f"entra|{host}|{place}|{first.id}", "acceso-tras-fallos", first.t, group[-1].t, host,
                                f"{text} tras {len(before)} fallos", before + group,
                                [f"{len(before)} fallos desde el mismo sitio en los {lapse(first.t - before[0].t)} anteriores"], about=about)
                    guess(fact, before, first, ctx)
                    facts.append(fact)
                else:
                    if len(group) > 1:
                        text += f" ({len(group)} veces)"
                    facts.append(Fact(f"acceso|{host}|{place}|{user}|{first.id}", "acceso", first.t, group[-1].t, host,
                                      text, group, noise=service, about=about))
    return facts


def guess(fact, before, success, ctx):
    """Muchos fallos y después un acceso: ¿contraseña adivinada?"""
    fact.suggestion = "acceso con contraseña adivinada"
    fact.other = "la persona se equivocó varias veces, o un programa tenía guardada una contraseña antigua"
    fact.clues = [f"{len(before)} fallos y después un acceso correcto desde el mismo sitio"]
    users = {e.user for e in before}
    if len(users) > 1:
        fact.clues.append(f"probó {len(users)} usuarios distintos")
    gaps = [b.t - a.t for a, b in zip(before, before[1:])]
    if gaps and statistics.median(gaps) < 3:
        fact.clues.append(f"un intento cada {lapse(statistics.median(gaps))}, más rápido de lo que se teclea")
    if ctx.listed(success.ip):
        fact.clues.append(ctx.listed(success.ip))
    if success.ip and not ctx.internal(success.ip):
        fact.clues.append("viene de fuera de la red interna")


# --- Tu lista de IP y dominios -----------------------------------------------------
def watched(events, ctx):
    groups = defaultdict(list)
    for event in events:
        if event.label == "LOG" and event.result and ctx.listed(event.ip):
            groups[("entra en" if event.result == "success" else "intenta entrar en", event.ip, event.host, event.ip)].append(event)
    facts = []
    for (action, who, target, value), items in sorted(groups.items()):
        times = f", {count(len(items), 'vez', 'veces')}" if len(items) > 1 else ""
        facts.append(Fact(f"lista|{action}|{who}|{target}|{value}", "lista", items[0].t, items[-1].t, ctx.show(who),
                          f"{ctx.show(who)}, en tu lista, {action} {target}{times}", items, [ctx.listed(value)], about=(who, value)))
    return facts


RULES = (logins, watched)


def build(events, ctx):
    """Todos los hechos, por hora. Los eventos sin hora fiable no entran."""
    timed = sorted((e for e in events if e.t is not None), key=lambda e: (e.t, e.id))
    facts = [fact for rule in RULES for fact in rule(timed, ctx)]
    facts.sort(key=lambda f: (f.start, f.kind, f.key))
    return facts
