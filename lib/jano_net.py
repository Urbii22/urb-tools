#!/usr/bin/env python3
"""Los hechos de JANO que salen de la red y de las peticiones web.

Mismo trato que jano_facts: eventos ya leídos, hechos de vuelta, sin abrir nada.
«Nuevo» y «lo habitual» se refieren siempre a lo que hay en la captura.
"""
import ipaddress
import statistics
from collections import Counter, defaultdict

from jano_facts import Fact, amount, count, guess, lapse, some, split_gaps

INFRA = {53, 67, 68, 123, 137, 138, 546, 547, 1900, 5353, 5355}
WEB = {80, 443, 8080, 8443}
SERVICES = {22: "SSH", 135: "RPC", 445: "SMB", 3389: "RDP", 5985: "WinRM", 5986: "WinRM"}
NAMES = {"ssh": "SSH", "ftp": "FTP", "telnet": "Telnet", "rdp": "RDP"}      # lo que se reconoce por cómo habla, no por el puerto
INSIDE = {"orden": ("mete una orden del sistema en la dirección de", "la dirección lleva una orden dentro de un parámetro"),
          "fichero": ("pide un fichero del sistema a través de", "la dirección lleva la ruta de un fichero del sistema")}
PROGRAM = "un programa que llama a su servidor"
LEAK = "salida de datos"
RECON = "reconocimiento"
MOVE = "movimiento entre equipos"


class Net:
    """Las conexiones y peticiones, agrupadas una sola vez para todas las reglas."""

    def __init__(self, events, ctx):
        self.ctx = ctx
        self.conns = [e for e in events if e.type == "conn"]
        self.queries = [e for e in events if e.type == "dns"]
        self.web = [e for e in events if e.type in ("http", "web")]
        self.logins = [e for e in events if e.label == "LOG" and e.result == "success" and e.ip]
        network = self.conns + self.queries
        self.begin = min((e.t for e in network), default=0)
        self.told = defaultdict(list)      # (origen, destino) → qué más se sabe
        self.beats = set()                 # (origen, destino) que se repiten a ritmo fijo
        self.used = set()                  # eventos que ya cuenta un hecho mejor
        self.streams = {(e.source, e.stream) for e in self.web if e.stream}
        self.groups, self.first = defaultdict(list), {}
        for e in self.conns:
            self.groups[(e.ip, self.target(e), e.dport, e.proto)].append(e)
            self.first.setdefault(self.target(e), e.t)
            self.first.setdefault(e.dst, e.t)

    def target(self, e):
        return e.name or e.dst

    def shown(self, e):
        return e.name or self.ctx.show(e.dst)

    def new(self, value):
        return self.first.get(value, 0) - self.begin > self.ctx.number("NUEVO_SEGUNDOS")

    def outside(self, ip):
        return not self.ctx.internal(ip) and not special(ip)

    def listed(self, e):
        return self.ctx.listed(e.name) or self.ctx.listed(e.dst)


def special(ip):
    try:
        address = ipaddress.ip_address(ip)
    except ValueError:
        return True
    return address.is_multicast or address.is_unspecified or ip == "255.255.255.255" or (address.version == 4 and ip.endswith(".255"))


def alive(e):
    return e.state in ("abierta", "contesta", "a medias")


def loopback(ip):
    try:
        return ipaddress.ip_address(ip).is_loopback
    except ValueError:
        return False


def port(e):
    return "" if e.dport is None else f":{e.dport}"


def runs(items, seconds, value, minimum):
    """Tramos de `seconds` con al menos `minimum` valores distintos. Une los que se pisan."""
    found, seen, left = [], Counter(), 0
    for right, item in enumerate(items):
        seen[value(item)] += 1
        while item.t - items[left].t > seconds:
            key = value(items[left])
            seen[key] -= 1
            if not seen[key]:
                del seen[key]
            left += 1
        if len(seen) >= minimum:
            if found and left <= found[-1][1]:
                found[-1][1] = right
            else:
                found.append([left, right])
    return [items[a:b + 1] for a, b in found]


# --- Escaneos -------------------------------------------------------------------------
def scans(net):
    ctx, facts = net.ctx, []
    seconds = ctx.number("ESCANEO_SEGUNDOS")
    pairs, sweeps = defaultdict(list), defaultdict(list)
    for e in net.conns:
        if special(e.dst) or e.app == "ftp-data":
            continue                        # un envío de FTP abre un puerto cada vez: no es un servicio
        # traceroute recorre estos puertos UDP y no es un escaneo
        if e.dport is not None and not (e.proto == "udp" and 33434 <= e.dport <= 33700):
            pairs[(e.ip, e.dst)].append(e)
        # Abrir muchas páginas toca muchos servidores: fuera solo cuentan los que fallan
        if ctx.internal(e.dst) and e.dport not in INFRA or not alive(e) and e.proto == "tcp":
            sweeps[(e.ip, e.proto, e.dport)].append(e)
    for (who, dst), items in sorted(pairs.items()):
        for group in runs(items, seconds, lambda e: (e.proto, e.dport), ctx.number("ESCANEO_PUERTOS")):
            ports = sorted({e.dport for e in group})
            opened = sorted({e.dport for e in group if e.state in ("abierta", "contesta")})
            if len(opened) > len(ports) / 2 and not ctx.listed(who):
                continue                    # casi todo contesta: es uso normal, no una búsqueda
            # Volver a un puerto que ya había contestado, y hablar, no es escanear
            seen, after = set(), []
            for e in items:
                if e.t >= group[0].t and e.dport in seen and e.state == "abierta" and e.out + e.back:
                    after.append(e)
                elif e.dport in opened:
                    seen.add(e.dport)
            later = {e.id for e in after}
            group = [e for e in group if e.id not in later]
            text = f"{ctx.show(who)} prueba {count(len(ports), 'puerto', 'puertos')} de {ctx.show(dst)} en {lapse(group[-1].t - group[0].t)}"
            text += f" ({count(len(opened), 'abierto', 'abiertos')}: {some_ports(opened)})" if opened else " (ninguno abierto)"
            fact = Fact(f"escaneo|{who}|{dst}|{group[0].id}", "escaneo", group[0].t, group[-1].t, ctx.show(who), text, group,
                        [f"{len(ports)} puertos distintos en {lapse(group[-1].t - group[0].t)}"], about=(who, dst))
            fact.clues = [f"{len(ports)} puertos distintos del mismo equipo", f"{len(ports) - len(opened)} no estaban abiertos"]
            if after:
                fact.clues.append(f"después conecta con el puerto {after[0].dport}, que había encontrado abierto")
            recon(fact)
            facts.append(fact)
            net.used.update(e.id for e in group)
    for (who, proto, dport), items in sorted(sweeps.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2] or 0)):
        for group in runs(items, seconds, lambda e: e.dst, ctx.number("ESCANEO_EQUIPOS")):
            hosts = {e.dst for e in group}
            answered = {e.dst for e in group if alive(e)}
            if len(answered) > len(hosts) / 2 and not ctx.listed(who):
                continue
            what = "con ping" if dport is None else f"por el puerto {dport}"
            text = f"{ctx.show(who)} busca equipos {what}: prueba {len(hosts)} en {lapse(group[-1].t - group[0].t)} y contestan {len(answered)}"
            fact = Fact(f"barrido|{who}|{proto}|{dport}|{group[0].id}", "escaneo", group[0].t, group[-1].t, ctx.show(who), text, group,
                        [f"{len(hosts)} equipos distintos en {lapse(group[-1].t - group[0].t)}"], about=(who,))
            fact.clues = [f"{len(hosts)} equipos distintos en poco tiempo", f"{len(hosts) - len(answered)} no contestaron"]
            recon(fact)
            facts.append(fact)
            net.used.update(e.id for e in group)
    return facts


def recon(fact):
    fact.suggestion = RECON
    fact.other = "un inventario o una prueba autorizada de la red, o un programa que busca impresoras y otros equipos"


def some_ports(ports, limit=6):
    return ", ".join(map(str, ports[:limit])) + (f" y {len(ports) - limit} más" if len(ports) > limit else "")


# --- Conexiones periódicas ----------------------------------------------------------------
def rhythm(items, ctx):
    """(segundos, intervalos iguales, intervalos) si se repite a ritmo casi fijo."""
    times = []
    for e in items:
        if not times or e.t - times[-1] >= 1:      # varias a la vez cuentan como una
            times.append(e.t)
    if len(times) < ctx.number("PERIODICA_VECES"):
        return None
    gaps = [b - a for a, b in zip(times, times[1:])]
    middle = statistics.median(gaps)
    equal = sum(abs(g - middle) <= middle * ctx.number("PERIODICA_MARGEN") for g in gaps)
    if middle < ctx.number("PERIODICA_MIN_SEGUNDOS") or equal < len(gaps) * ctx.number("PERIODICA_IGUALES"):
        return None
    return middle, equal, len(gaps)


def periodic(net):
    ctx, facts, done = net.ctx, [], set()
    ignored = ctx.ports("PERIODICA_IGNORA")
    asked = defaultdict(list)
    for e in net.web:
        asked[(e.ip, e.name or e.dst or e.host, e.path.split("?")[0], e.method)].append(e)
    candidates = [((ip, target, dport), items, "") for (ip, target, dport, _), items in sorted(net.groups.items(), key=lambda kv: str(kv[0]))
                  if dport not in ignored and dport is not None and not special(items[0].dst)]
    candidates += [((ip, target, path), items, path) for (ip, target, path, _), items in sorted(asked.items())]
    for (who, target, what), items, path in candidates:
        items = [e for e in items if e.id not in net.used]
        beat = rhythm(items, ctx) if (who, target) not in done else None
        if not beat:
            continue
        done.add((who, target))
        seconds, equal, total = beat
        first = items[0]
        shown = net.shown(first) if first.type == "conn" else first.name or ctx.show(first.dst) if first.dst else first.host
        text = f"{ctx.show(who)} pide {path} a {shown}" if path else f"{ctx.show(who)} conecta con {shown}{port(first)}"
        text += f" cada {lapse(seconds)}, {len(items)} veces"
        fact = Fact(f"periodica|{who}|{target}|{what}", "periodica", first.t, items[-1].t, ctx.show(who), text, items,
                    [f"se repite a un ritmo casi fijo: {equal} de {total} intervalos duran unos {lapse(seconds)}"], about=(who, target))
        if first.dst and net.outside(first.dst):
            fact.clues = [f"{len(items)} conexiones a intervalos regulares"]
            if net.new(target):
                fact.clues.append(f"destino nuevo: no aparece en los primeros {lapse(net.first[target] - net.begin)} de la captura")
            if net.listed(first):
                fact.clues.append(net.listed(first))
            sizes = [e.out for e in items if e.type == "conn"]
            if len(sizes) > 4 and statistics.median(sizes) and sum(abs(s - statistics.median(sizes)) <= statistics.median(sizes) * 0.1 for s in sizes) > len(sizes) * 0.8:
                fact.clues.append(f"casi siempre envía lo mismo, unos {amount(int(statistics.median(sizes)))}")
            if not any(e.name and e.name != e.dst for e in items):
                fact.clues.append("va directo a una IP, sin nombre de dominio")
            if first.dport == 443 and any((e.source, e.stream) in net.streams for e in items):
                fact.clues.append("usa el puerto 443, el de la web cifrada, pero habla sin cifrar")
            if net.listed(first) or len(fact.clues) >= ctx.number("PERIODICA_INDICIOS"):
                fact.suggestion = PROGRAM
                fact.other = "un programa normal que consulta cada cierto tiempo: actualizaciones, correo, mensajería o monitorización"
            else:
                fact.clues = []
        net.beats.add((who, target))
        net.told[(who, target)].append(f"lo repite cada {lapse(seconds)}, {len(items)} veces")
        net.used.update(e.id for e in items if e.type == "conn")
        facts.append(fact)
    return facts


# --- Envío grande --------------------------------------------------------------------------
def uploads(net):
    ctx, facts = net.ctx, []
    sent = defaultdict(lambda: defaultdict(list))
    for e in net.conns:
        if net.ctx.internal(e.ip) and net.outside(e.dst):
            sent[e.ip][net.target(e)].append(e)
    for who, targets in sorted(sent.items()):
        totals = {target: sum(e.out for e in items) for target, items in targets.items()}
        for target, total in sorted(totals.items()):
            if total < ctx.number("ENVIO_MEGAS") * 1e6:
                continue
            others = [v for t, v in totals.items() if t != target]
            usual = statistics.median(others) if others else 0
            if others and total < usual * ctx.number("ENVIO_VECES"):
                continue
            items = [e for e in targets[target] if e.out >= total * 0.01]
            first = items[0]
            why = f"{total / usual:,.0f} veces lo que envía de media a los demás sitios".replace(",", ".") if usual else "es casi todo lo que envía en la captura"
            fact = Fact(f"envio|{who}|{target}", "envio", first.t, max(e.end for e in items), ctx.show(who),
                        f"{ctx.show(who)} envía {amount(total)} a {net.shown(first)}", items, [why], about=(who, target))
            clues = [f"{amount(total)} de una vez: {why}" if len(items) == 1 else f"{amount(total)}: {why}"]
            if net.listed(first):
                clues.append(net.listed(first))
            if net.new(target):
                clues.append(f"destino nuevo: no aparece en los primeros {lapse(net.first[target] - net.begin)} de la captura")
            clues += [f"es el mismo destino que {told}" for told in net.told[(who, target)]]
            if len(clues) > 1:
                fact.suggestion, fact.clues, fact.other = LEAK, clues, "una copia de seguridad, una videollamada o una subida a la nube"
            net.told[(who, target)].append(f"le envía {amount(total)}")
            net.used.update(e.id for e in items)
            facts.append(fact)
    return facts


# --- Entrar en otros equipos -------------------------------------------------------------------
def movement(net):
    ctx, facts = net.ctx, []
    doors, spoken = ctx.ports("PUERTOS_ADMIN"), set()
    reached = defaultdict(dict)
    for e in net.conns:                     # ya van por hora
        fresh = (e.ip, e.dst) not in spoken
        if e.id in net.used or not alive(e):
            continue
        spoken.add((e.ip, e.dst))
        if fresh and (e.dport in doors or e.app == "ssh") and e.state == "abierta" and ctx.internal(e.ip) and ctx.internal(e.dst) and e.t - net.begin > ctx.number("NUEVO_SEGUNDOS"):
            reached[e.ip][e.dst] = e
    for who, found in sorted(reached.items()):
        if len(found) < ctx.number("EQUIPOS_NUEVOS"):
            continue
        items = sorted(found.values(), key=lambda e: e.t)
        ways = some(NAMES.get(e.app) or SERVICES.get(e.dport, str(e.dport)) for e in items)
        names = some(ctx.show(e.dst) for e in items)
        fact = Fact(f"entre-equipos|{who}", "entre-equipos", items[0].t, items[-1].t, ctx.show(who),
                    f"{ctx.show(who)} abre {ways} en {len(items)} equipos con los que antes no hablaba ({names})", items,
                    [f"{len(items)} equipos nuevos para él por puertos de administración"], about=(who, *found))
        clues = [f"{len(items)} equipos nuevos en {lapse(items[-1].t - items[0].t)}", f"son puertos para entrar o administrar: {ways}"]
        inside = [e for e in net.logins if e.ip == who and items[0].t - 60 <= e.t <= items[-1].t + 600]
        if inside:
            clues.append(f"los registros confirman que entra en {some(e.host for e in inside)}")
            fact.events += inside
        fact.suggestion, fact.clues = MOVE, clues
        fact.other = "una persona de sistemas trabajando, una copia de seguridad o un inventario"
        net.told[(who, "")].append("entra en otros equipos")
        net.used.update(e.id for e in items)
        facts.append(fact)
    return facts


# --- Tu lista --------------------------------------------------------------------------------------
def listed(net):
    ctx, groups, facts = net.ctx, defaultdict(list), []
    for e in net.conns + net.queries:
        side = net.listed(e) if e.type == "conn" else ctx.listed(e.name)
        if side:
            groups[(e.ip, net.target(e), "dns" if e.type == "dns" else "conn", side)].append(e)
        elif e.type == "conn" and ctx.listed(e.ip):
            groups[(e.ip, net.target(e), "entra", ctx.listed(e.ip))].append(e)
    for (who, target, kind, why), items in sorted(groups.items()):
        items.sort(key=lambda e: (e.t, e.id))
        first, times = items[0], f", {count(len(items), 'vez', 'veces')}" if len(items) > 1 else ""
        if kind == "dns":
            text = f"{ctx.show(who)} pregunta por {target}, en tu lista{times}"
        elif kind == "conn":
            verb = "conecta con" if any(map(alive, items)) else "intenta conectar con"
            text = f"{ctx.show(who)} {verb} {net.shown(first)}{port(first)}, en tu lista{times}"
        else:
            verb = "conecta con" if any(map(alive, items)) else "intenta conectar con"
            text = f"{ctx.show(who)}, en tu lista, {verb} {net.shown(first)}{port(first)}{times}"
        facts.append(Fact(f"lista|{kind}|{who}|{target}", "lista", first.t, items[-1].t, ctx.show(who), text, items, [why], about=(who, target)))
        net.used.update(e.id for e in items)
    return facts


# --- Web: búsqueda masiva, formularios y visitas ------------------------------------------------------
def server(e):
    return e.name or e.dst or e.host


def web(net):
    ctx, facts, sites = net.ctx, [], defaultdict(list)
    for e in net.web:
        sites[(e.ip, server(e))].append(e)
    for (who, site), items in sorted(sites.items()):
        inside, told = orders(net, who, site, items)
        facts += inside + hunts(net, who, site, items)
        net.used.update(told)
        facts += forms(net, who, site, items)
        rest = [e for e in items if e.id not in net.used]
        for group in split_gaps(rest, 1800):
            pages = {e.path.split("?")[0] for e in group}
            errors = sum(1 for e in group if (e.status or 0) >= 400)
            text = f"{ctx.show(who)} visita {show_site(net, group[0])}: {count(len(group), 'petición', 'peticiones')}, {count(len(pages), 'página', 'páginas')}"
            if len(group) == 1:
                e = group[0]
                text = f"{ctx.show(who)} pide {e.path} a {show_site(net, e)}" + (f" ({e.status})" if e.status else " (sin respuesta)")
            elif errors:
                text += f", {count(errors, 'error', 'errores')}"
            # Visitar webs de fuera es navegar, salvo que con ese sitio pase algo más
            plain = group[0].dst and ctx.internal(who) and net.outside(group[0].dst) and not net.told[(who, site)] and not net.told[(who, group[0].dst)]
            facts.append(Fact(f"visita|{who}|{site}|{group[0].id}", "visita", group[0].t, group[-1].t, ctx.show(who), text, group, noise=bool(plain) or loopback(who), about=(who, site)))
    return facts


def show_site(net, e):
    return e.name or (net.ctx.show(e.dst) if e.dst else e.host)


def orders(net, who, site, items):
    """Direcciones con una orden o un fichero del sistema dentro. ([hechos], eventos que cuentan)."""
    ctx, facts, told = net.ctx, [], set()
    for sign, (verb, why) in INSIDE.items():
        for group in split_gaps([e for e in items if e.notice == sign], 1800):
            pages = sorted({e.path.split("?")[0] for e in group})
            good = sum(1 for e in group if e.status and e.status < 400)
            place = pages[0] if len(pages) == 1 else f"{len(pages)} páginas"
            text = f"{ctx.show(who)} {verb} {place} de {show_site(net, group[0])}" + (f", {len(group)} veces" if len(group) > 1 else "")
            reasons = [why, f"la web responde bien a {good} de {len(group)}: puede haber funcionado" if good else "la web responde siempre con error"]
            facts.append(Fact(f"inyeccion|{who}|{site}|{sign}|{group[0].id}", "inyeccion", group[0].t, group[-1].t, ctx.show(who), text, group, reasons, about=(who, site)))
            told.update(e.id for e in group)
    return facts, told


def tools(items):
    """Programas que se presentan con su nombre."""
    known = ("gobuster", "ffuf", "dirbuster", "nikto", "sqlmap", "wfuzz", "feroxbuster", "dirb", "nmap", "wpscan", "zgrab")
    return sorted({t for a in {e.agent for e in items if e.agent} for t in known if t in a.lower()})


def hunts(net, who, site, items):
    """Muchas páginas distintas en poco tiempo y casi todas dan error."""
    ctx, facts = net.ctx, []
    for group in runs(items, ctx.number("WEB_SEGUNDOS"), lambda e: e.path.split("?")[0], ctx.number("WEB_PETICIONES")):
        errors = [e for e in group if (e.status or 0) >= 400]
        if len(errors) < len(group) * ctx.number("WEB_ERRORES"):
            continue
        group = [e for e in group if e.method != "POST"]
        found = sorted({e.path.split("?")[0] for e in group if e.status and e.status < 400})
        pages = len({e.path.split("?")[0] for e in group})
        text = f"{ctx.show(who)} prueba {count(pages, 'página', 'páginas')} de {show_site(net, group[0])} en {lapse(group[-1].t - group[0].t)} y {len(errors)} dan error"
        fact = Fact(f"busqueda|{who}|{site}|{group[0].id}", "busqueda", group[0].t, group[-1].t, ctx.show(who), text, group,
                    [f"{pages} páginas distintas en {lapse(group[-1].t - group[0].t)}, casi todas con error"], about=(who, site))
        fact.clues = [f"{pages} páginas distintas en poco tiempo", f"{len(errors)} de {len(group)} peticiones dan error"]
        if found:
            fact.clues.append(f"encuentra {some(found)}")
        if tools(group):
            fact.clues.append(f"el programa se presenta como {some(tools(group))}")
        fact.suggestion, fact.other = RECON, "un buscador que recorre enlaces antiguos, una auditoría autorizada o una web con enlaces rotos"
        net.used.update(e.id for e in group)
        facts.append(fact)
    return facts


def answer(e):
    return f"{e.status or 'sin respuesta'}" + (f" a {e.location}" if e.location else "") + (f" de {amount(e.back)}" if e.back and not e.location else "")


def odd(e, usual, size):
    """¿Esta respuesta es distinta de la habitual? Código, redirección y tamaño."""
    if (e.status, e.location) != usual:
        return True
    return size is not None and abs(e.back - size) > max(60, size * 0.1)


def forms(net, who, site, items):
    """Un formulario (o una página con contraseña) probado muchas veces."""
    ctx, facts, pages, loose = net.ctx, [], defaultdict(list), defaultdict(list)
    minimum = int(ctx.number("FALLOS_ACCESO"))
    for e in items:
        if e.id not in net.used:
            pages[(e.method, e.path.split("?")[0])].append(e)
    for (method, path), every in sorted(pages.items()):
        for group in split_gaps(every, ctx.number("VENTANA_ACCESO")):
            usual, times = Counter((e.status, e.location) for e in group).most_common(1)[0]
            if method != "POST" and usual[0] != 401:
                continue
            same = [e for e in group if (e.status, e.location) == usual]
            middle = statistics.median(e.back for e in same)
            # El tamaño solo sirve si la respuesta normal pesa casi siempre lo mismo
            steady = sum(abs(e.back - middle) <= max(60, middle * 0.1) for e in same) >= max(minimum, len(same) * 0.8)
            entry, before = None, []
            for e in group:
                if odd(e, usual, middle if steady else None):
                    if len(before) >= minimum and e.status and 200 <= e.status < 400:
                        entry = e
                        break
                else:
                    before.append(e)
            # Si ya se cuenta como llamada periódica, no se repite como formulario
            same_beat = not entry and {(who, site), (who, group[0].dst)} & net.beats
            verb = "envía datos a" if method == "POST" else "pide, con contraseña,"
            place = f"{path} de {show_site(net, group[0])}"
            tries = before if entry else group
            why = []
            if len(tries) >= minimum and not same_beat:
                why = [f"{len(tries)} envíos al mismo sitio en {lapse(tries[-1].t - tries[0].t)}", f"casi todos con la misma respuesta: {answer(same[0])}"]
            fact = Fact(f"formulario|{who}|{site}|{method}|{path}|{group[0].id}", "formulario", tries[0].t, tries[-1].t, ctx.show(who),
                        f"{ctx.show(who)} {verb} {place}" + (f" {len(tries)} veces" if len(tries) > 1 else ""), tries, why,
                        noise=bool(same_beat) or loopback(who), about=(who, site))
            if why or fact.noise or entry:
                facts.append(fact)
            else:
                loose[verb].append((fact, path))
            net.used.update(e.id for e in tries)
            if entry:
                fact = Fact(f"parece-entrar|{who}|{site}|{path}|{entry.id}", "parece-entrar", entry.t, entry.t, ctx.show(who),
                            f"{ctx.show(who)} parece que entra en {place} tras {len(before)} intentos", [entry],
                            [f"la respuesta es distinta: {answer(entry)}, cuando antes era {answer(before[-1])}"], about=(who, site))
                guess(fact, before, entry, ctx, f"{len(before)} envíos con la misma respuesta y después una distinta")
                net.used.add(entry.id)
                facts.append(fact)
    for verb, parts in sorted(loose.items()):
        facts += spread(net, who, site, verb, parts)
    return facts


def spread(net, who, site, verb, parts, limit=5):
    """Lo que un programa envía a muchas páginas seguidas es un solo hecho, no uno por página."""
    where = {e.id: (fact, path) for fact, path in parts for e in fact.events}
    facts = []
    for group in split_gaps(sorted((e for fact, _ in parts for e in fact.events), key=lambda e: (e.t, e.id)), 1800):
        pages = {where[e.id][1] for e in group}
        if len(pages) <= limit:
            facts += {where[e.id][0].key: where[e.id][0] for e in group}.values()
            continue
        why = [f"{len(pages)} páginas distintas en {lapse(group[-1].t - group[0].t)}"] if len(pages) >= net.ctx.number("WEB_PETICIONES") or tools(group) else []
        if tools(group):
            why.append(f"el programa se presenta como {some(tools(group))}")
        facts.append(Fact(f"envios|{who}|{site}|{verb}|{group[0].id}", "formulario", group[0].t, group[-1].t, net.ctx.show(who),
                          f"{net.ctx.show(who)} {verb} {len(pages)} páginas de {show_site(net, group[0])}, {len(group)} veces", group, why, about=(who, site)))
    return facts


# --- Entradas que se ven en la propia conexión ----------------------------------------------------------
def entrances(net):
    """FTP sin contraseña: la conexión dice el usuario y si lo acepta."""
    ctx, facts, groups = net.ctx, [], defaultdict(list)
    for e in net.conns:
        if e.login:
            groups[(e.ip, e.dst, e.dport)].append(e)
    for (who, dst, dport), every in sorted(groups.items()):
        for items in split_gaps(every, 1800):
            text = f"{ctx.show(who)} entra por FTP en {ctx.show(dst)}{port(items[0])} como anonymous" + (f", {len(items)} veces" if len(items) > 1 else "")
            facts.append(Fact(f"ftp|{who}|{dst}|{dport}|{items[0].id}", "ftp", items[0].t, max(e.end for e in items), ctx.show(who), text, items,
                              ["entra sin contraseña: el servidor acepta a cualquiera"], about=(who, dst)))
            net.used.update(e.id for e in items)
    return facts


# --- El resto de conexiones, los dominios y los equipos --------------------------------------------------
def connections(net):
    ctx, facts = net.ctx, []
    surf, clients, inbound = defaultdict(list), defaultdict(set), defaultdict(list)
    for (who, target, dport, proto), items in net.groups.items():
        if net.outside(who):
            clients[(items[0].dst, dport)].add(who)
            inbound[(items[0].dst, dport)] += items
    for (who, target, dport, proto), items in sorted(net.groups.items(), key=lambda kv: (kv[1][0].t, kv[1][0].id)):
        first, left = items[0], [e for e in items if e.id not in net.used]
        if not left:
            continue            # todas están ya dentro de un hecho que las explica mejor
        good = [e for e in left if alive(e)] or left
        noise = special(first.dst) or special(who) or dport in INFRA or all(e.app == "ftp-data" for e in left) or all(e.state == "resto" for e in left)
        seen = all((e.source, e.stream) in net.streams for e in left)      # ya se cuentan como peticiones web
        if not noise and net.outside(first.dst) and ctx.internal(who) and dport in WEB and any(map(alive, left)) \
                and not (seen and (net.told[(who, target)] or net.told[(who, first.dst)])):
            surf[who] += left
            noise = True
        noise = noise or seen
        if len(clients[(first.dst, dport)]) > 5 and net.outside(who):
            noise = True
        back, out = sum(e.back for e in items), sum(e.out for e in items)
        verb = "conecta con" if any(map(alive, items)) else "intenta conectar, sin respuesta, con" if all(e.state == "sin respuesta" for e in items) else "intenta conectar con"
        talks = next((NAMES[e.app] for e in items if e.app in NAMES), "")
        verb = verb.removesuffix("con") + f"por {talks} con" if talks else verb
        text = f"{ctx.show(who)} {verb} {net.shown(first)}{port(first)}" if proto != "icmp" else f"{ctx.show(who)} hace ping a {net.shown(first)}"
        text += " (UDP)" if proto == "udp" else ""
        text += f", {count(len(items), 'vez', 'veces')}" if len(items) > 1 else ""
        if max(out, back) >= 1e6:
            text += f": envía {amount(out)} y recibe {amount(back)}"
        if net.new(target) and not special(first.dst):
            text += ", primera vez"
        facts.append(Fact(f"conexion|{who}|{target}|{proto}|{dport}", "conexion", left[0].t if not noise else first.t, max(e.end for e in items),
                          ctx.show(who), text, good if not noise else items, noise=noise, group=() if talks else (who, target, proto, dport), about=(who, target)))
    facts += gather(net, facts)
    for (dst, dport), who in sorted(clients.items(), key=lambda kv: (kv[0][0], kv[0][1] or 0)):
        items = sorted((e for e in inbound[(dst, dport)] if e.id not in net.used), key=lambda e: (e.t, e.id)) if len(who) > 5 else []
        if items:
            facts.append(Fact(f"recibe|{dst}|{dport}", "conexion", items[0].t, items[-1].t, ctx.show(dst),
                              f"{ctx.show(dst)}{port(items[0])} recibe conexiones de {len(who)} direcciones de fuera, {len(items)} en total", items, about=(dst,)))
    for who, items in sorted(surf.items()):
        items.sort(key=lambda e: (e.t, e.id))
        for group in split_gaps(items, 1800):
            sites = {net.shown(e) for e in group}
            text = f"{ctx.show(who)} navega por {count(len(sites), 'sitio', 'sitios')} ({some(sites)}): recibe {amount(sum(e.back for e in group))}" \
                   f" y envía {amount(sum(e.out for e in group))}"
            facts.append(Fact(f"navega|{who}|{group[0].id}", "navega", group[0].t, group[-1].t, ctx.show(who), text, group, about=(who,)))
    return facts


def gather(net, facts, limit=5):
    """Un equipo con muchos destinos o puertos parecidos se cuenta en un solo hecho."""
    ctx, extra = net.ctx, []
    for kind in ("puertos", "equipos"):
        groups = defaultdict(list)
        for fact in facts:
            if not fact.noise and fact.group:
                who, target, proto, dport = fact.group
                groups[(who, target if kind == "puertos" else dport, proto)].append(fact)
        for (who, same, proto), parts in sorted(groups.items(), key=lambda kv: str(kv[0])):
            if len(parts) <= limit:
                continue
            items = sorted((e for f in parts for e in f.events), key=lambda e: (e.t, e.id))
            verb = "conecta con" if any(map(alive, items)) else "intenta conectar, sin respuesta, con"
            text = f"{net.shown(items[0])} por {len(parts)} puertos" if kind == "puertos" else \
                f"{len(parts)} equipos" + (f" por el puerto {same}" if same is not None else "") + f" ({some(net.shown(e) for e in items)})"
            extra.append(Fact(f"varias|{kind}|{who}|{same}|{proto}", "conexion", items[0].t, max(f.end for f in parts), ctx.show(who),
                              f"{ctx.show(who)} {verb} {text}, {count(len(items), 'vez', 'veces')}", items, about=(who,)))
            for fact in parts:
                fact.noise = True
    return extra


def domains(net):
    ctx, facts, asked = net.ctx, [], defaultdict(list)
    for e in net.queries:
        if e.id not in net.used:
            asked[(e.ip, e.name)].append(e)
    earliest = {}
    for e in net.queries:
        earliest.setdefault(e.name, e.t)
    for (who, name), items in sorted(asked.items()):
        why = [f"después {told}" for told in net.told.get((who, name), ())]
        new = earliest[name] - net.begin > ctx.number("NUEVO_SEGUNDOS")
        lost = all(e.status == 3 for e in items)
        text = f"{ctx.show(who)} pregunta por {name}" + (", que no existe" if lost else "") + (f", {len(items)} veces" if len(items) > 1 else "")
        facts.append(Fact(f"dominio|{who}|{name}", "dominio", items[0].t, items[-1].t, ctx.show(who), text + (", primera vez" if new and items[0].t == earliest[name] else ""),
                          items, why, noise=not why, about=(who, name)))
    return facts


def hosts(net):
    """Primera vez que un equipo de dentro habla. Si ya estaba al empezar, es ruido."""
    ctx, first = net.ctx, {}
    for e in net.conns:
        for ip, speaks in ((e.ip, True), (e.dst, alive(e))):
            if speaks and ctx.internal(ip) and not special(ip) and ip not in first:
                first[ip] = (e, ip == e.ip)
    facts = []
    for ip, (e, opens) in sorted(first.items()):
        name = f"{ctx.names[ip]} ({ip})" if ip in ctx.names else ip
        facts.append(Fact(f"equipo|{ip}", "equipo", e.t, e.t, ctx.show(ip), f"{name} aparece por primera vez", [e],
                          noise=not (opens and e.t - net.begin > ctx.number("NUEVO_SEGUNDOS")), about=(ip,)))
    return facts


# El orden importa: cada regla deja dicho qué eventos ya ha contado
RULES = (scans, entrances, periodic, uploads, movement, listed, web, connections, domains, hosts)


# --- La misma petición en la captura y en el registro web -----------------------------------------------------
def request_key(e):
    return e.ip, e.method, e.path


def pair(events, margin):
    """Une cada petición de un registro con la suya de la captura, la más cercana en
    hora. Devuelve {id en la captura: evento del registro} y a qué sitio
    corresponde cada registro."""
    waiting = defaultdict(list)
    for e in events:
        if e.type == "http":
            waiting[request_key(e)].append(e)
    twins, sites = {}, defaultdict(Counter)
    for e in events:
        if e.type == "web":
            near = [h for h in waiting[request_key(e)] if h.id not in twins and abs(h.t - e.t) <= margin or h.id not in twins and h.t <= e.t <= h.end + margin]
            if near:
                best = min(near, key=lambda h: (abs(h.end - e.t), h.id))
                twins[best.id] = e
                sites[e.source][best.name or best.dst] += 1
    return twins, {source: names.most_common(1)[0][0] for source, names in sites.items()}


def clock(events, source, widest=26 * 3600):
    """Segundos que habría que sumar al reloj de un registro web para que cuadre con
    la captura: (desfase, coincidencias, peticiones) o None si no está claro."""
    captured, votes, logged = defaultdict(list), Counter(), [e for e in events if e.type == "web" and e.source == source]
    for e in events:
        if e.type == "http":
            captured[request_key(e)].append(e.t)
    differences = []
    for e in logged:
        times = captured[request_key(e)]
        if 0 < len(times) <= 40:
            mine = {round(t - e.t, 3) for t in times if abs(t - e.t) <= widest}
            differences.append(sorted(mine))
            votes.update({second + step for d in mine for second in (int(d // 1),) for step in (0, 1)})
    if not votes:
        return None
    best = max(votes.items(), key=lambda v: (v[1], -abs(v[0])))[0]
    close = [min(ds, key=lambda d: abs(d - best)) for ds in differences if min(abs(d - best) for d in ds) <= 1.5]
    if len(close) < 3 or len(close) < len(differences) * 0.6:
        return None
    # El registro corta los decimales: en promedio, la hora real va medio segundo después
    return round(statistics.median(close) - 0.5), len(close), len(logged)


def network(events, ctx):
    twins, sites = pair(events, ctx.number("MARGEN_RELOJ"))
    joined = {e.id for e in twins.values()}
    for e in events:
        if e.type == "web":
            e.name = e.name or sites.get(e.source, "")
    net = Net([e for e in events if e.id not in joined], ctx)
    facts = [fact for rule in RULES for fact in rule(net)]
    for fact in facts:
        fact.events += [twins[e.id] for e in fact.events if e.id in twins]
    return facts
