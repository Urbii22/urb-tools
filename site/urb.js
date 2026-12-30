/* URB-Tools · rediseño. Sin dependencias; todo se lee también sin JavaScript. */
{
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const plain = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');

  // Entradas al hacer scroll. Lo que ya se ve al abrir la página no se toca
  if (!calm) $$('main h2:not(.name), .in > .term, .in > .facts, .words:not(.two), .words.two > div, .cmds tr, .trioc > div, .flow li, .quad .t')
    .forEach((e, i) => { if (!e.closest('[data-r]') && e.getBoundingClientRect().top > innerHeight) { e.dataset.r = ''; e.style.setProperty('--i', i % 3); } });
  const seen = new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) { e.target.classList.add('on'); seen.unobserve(e.target); }
  }), { rootMargin: '0px 0px -8% 0px' });
  $$('[data-r], [data-w]').forEach(e => seen.observe(e));

  // El hilo de Ariadna se tiende con el scroll
  const thread = document.querySelector('.thread');
  if (thread && !calm) {
    const pull = () => {
      const r = thread.getBoundingClientRect(), h = innerHeight;
      thread.style.setProperty('--p', Math.max(0, Math.min(1, (h * .92 - r.top) / (h * .3 + r.height * .7))).toFixed(3));
    };
    addEventListener('scroll', pull, { passive: true }); addEventListener('resize', pull); pull();
  }

  // Copiar
  $$('[data-copy]').forEach(b => b.addEventListener('click', async () => {
    const was = b.textContent;
    try { await navigator.clipboard.writeText(document.getElementById(b.dataset.copy).textContent.replace(/^\$ /gm, '').trim()); b.textContent = 'Copiado'; }
    catch (e) { b.textContent = 'No se pudo copiar'; }
    setTimeout(() => { b.textContent = was; }, 1800);
  }));

  // Muestra de ODÍN: comandos documentados, con las palabras que llevan a cada uno
  const C = [
    ['urb red scans diff S-001 S-003', 'Compara dos escaneos guardados, sin volver a escanear.', 'comparar compara diferencia diff cambios escaneos escaneo dos'],
    ['urb scan 10.10.10.5 --profile quick', 'Escaneo rápido de puertos con nmap.', 'escanear escanea escaneo puertos puerto abiertos rapido nmap maquina host'],
    ['urb red recon full versions scripts', 'Todos los puertos TCP, con versiones y scripts por defecto.', 'escanear todos puertos completo versiones servicios scripts reconocimiento recon'],
    ['urb network discover 192.168.56.0/24', 'Busca equipos en una red privada.', 'descubrir equipos hosts maquinas red dispositivos local quien hay conectado'],
    ['urb network check', 'Comprueba gateway, Internet, DNS y HTTPS.', 'comprobar conexion internet dns gateway funciona red'],
    ['urb logs ssh --user root -n 50', 'Accesos e intentos fallidos por SSH.', 'logs registros ssh accesos intentos fallidos entrar entrado login root quien'],
    ['urb monitor procs -n 15', 'Los procesos que más consumen.', 'procesos cpu memoria ram consume consumen lento monitor sistema'],
    ['urb red lab new htb-lame --target 10.10.10.3', 'Crea un laboratorio con su objetivo.', 'crear nuevo laboratorio lab ctf htb objetivo empezar'],
    ['urb red findings add "FTP anonymous"', 'Apunta un hallazgo en el laboratorio.', 'apuntar anotar guardar hallazgo vulnerabilidad añadir encontrado'],
    ['urb red report generate --map', 'Crea el informe en Markdown, con el mapa incluido.', 'informe reporte generar documento entregar markdown mapa auditoria'],
    ['urb ariadna caminos', 'Lo que queda por probar en la auditoría.', 'pendiente falta queda probar caminos retomar continuar auditoria mapa donde iba'],
    ['urb blue ingest pcap captura.pcap', 'Importa una captura de red en tu caso.', 'importar captura pcap trafico red wireshark incidente analizar'],
    ['urb blue ingest linux ./auth.log', 'Importa un registro de accesos de Linux.', 'importar registro auth log linux accesos analizar incidente'],
    ['urb jano', 'La línea temporal de un caso.', 'linea temporal cronologia incidente paso ocurrio hechos caso investigar reconstruir'],
    ['urb blue detect run --threshold 5 --window 600', 'Busca fuerza bruta en los eventos importados.', 'detectar fuerza bruta ataque contraseñas 4625 windows alertas'],
    ['urb mimir ffmpeg', 'Busca un comando que ya lanzaste.', 'recordar comando lance use anterior historial vez era ffmpeg buscar'],
    ['urb serve --port 8080', 'Comparte la carpeta actual por HTTP, solo en tu equipo.', 'servidor servir http web compartir carpeta archivos ficheros'],
    ['urb theme set matrix', 'Cambia los colores de la terminal.', 'tema colores cambiar apariencia matrix verde'],
    ['urb backup create', 'Copia tus archivos personales de URB.', 'copia seguridad backup guardar respaldo configuracion'],
    ['urb update check', 'Mira si hay una versión nueva.', 'actualizar actualizacion version nueva update'],
    ['urb doctor', 'Comprueba qué tienes instalado y qué falta.', 'dependencias falta instalado comprobar instalar problema doctor'],
    ['urb sessions attach god', 'Vuelve a una sesión que dejaste abierta.', 'volver sesion recuperar abierta sesiones retomar cerre ventana']
  ].map(([c, d, k]) => ({ c, d, k: plain(k).split(' ') }));
  const IDS = { f: ['urb red findings show ', 'Todo lo registrado sobre ese hallazgo.'] };
  const box = document.getElementById('odin-q');
  if (box) {
    const out = document.getElementById('odin-a');
    const line = (tag, text, cls) => { const e = document.createElement(tag); e.textContent = text; if (cls) e.className = cls; return e; };
    const answer = () => {
      const q = plain(box.value), id = q.match(/\bf-\d{3}\b/);
      out.textContent = '';
      if (id) { out.append(line('code', IDS.f[0] + id[0].toUpperCase()), line('p', IDS.f[1])); return; }
      const w = q.split(/[^a-z0-9ñ-]+/).filter(x => x.length > 2);
      const hits = C.map(x => ({ x, n: w.reduce((n, a) => n + (x.k.includes(a) ? 2 : x.k.some(b => a.length > 4 && b.length > 4 && a.slice(0, 5) === b.slice(0, 5)) ? 1 : 0), 0) })).filter(h => h.n).sort((a, b) => b.n - a.n);
      if (!hits.length) { out.append(line('p', w.length ? 'Aquí no encuentro ningún comando para eso. Prueba con otras palabras.' : 'Escribe qué quieres hacer.')); return; }
      out.append(line('code', hits[0].x.c), line('p', hits[0].x.d));
      if (hits[1]) out.append(line('p', 'También: ' + hits[1].x.c, 'more'));
    };
    box.addEventListener('input', answer);
    $$('.try button').forEach(b => b.addEventListener('click', () => { box.value = b.textContent; answer(); }));
    answer();
  }

  // Flujos: una tarea a la vez, con enlace directo
  const tabs = $$('.tabs button');
  if (tabs.length) {
    const show = (id, push) => {
      if (!tabs.some(b => b.dataset.for === id)) return false;
      tabs.forEach(b => b.setAttribute('aria-pressed', b.dataset.for === id));
      $$('.flow').forEach(f => { f.hidden = f.id !== 'f-' + id; });
      if (push) { try { history.replaceState(null, '', '#' + id); } catch (e) { /* marco sin historial */ } }
      return true;
    };
    const fromHash = () => { if (show(location.hash.slice(1))) document.querySelector('.tabs').scrollIntoView(); };
    show(tabs[0].dataset.for);
    tabs.forEach(b => b.addEventListener('click', () => show(b.dataset.for, true)));
    addEventListener('hashchange', fromHash); fromHash();
  }

  // Filtro de comandos
  const find = document.querySelector('.find');
  if (find) {
    const rows = $$('.cmds tbody tr'), none = document.getElementById('nada');
    find.addEventListener('input', () => {
      const w = plain(find.value).split(/\s+/).filter(Boolean); let n = 0;
      rows.forEach(r => { const ok = w.every(x => plain(r.textContent).includes(x)); r.hidden = !ok; n += ok; });
      none.hidden = n > 0;
    });
  }
}
