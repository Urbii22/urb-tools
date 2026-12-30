/* URB-Tools · reproduce en un canvas las sesiones grabadas de la terminal (site/demo/*.js).
   Cada toma guarda sus líneas, sus colores y qué cambia en cada momento. Sin dependencias. */
{
  const root = document.getElementById('demo');
  const cv = root.querySelector('canvas'), cx = cv.getContext('2d');
  const play = root.querySelector('.play'), bar = root.querySelector('input'), say = root.querySelector('.now');
  const tabs = [...root.querySelectorAll('.scenes button')];
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, slim = matchMedia('(max-width: 860px)');
  const FONT = '"JetBrains Mono", ui-monospace, Consolas, monospace', TALL = 1.34;
  // Qué se ve en cada momento, en segundos
  const TXT = {
    panel: [[0, 'Escribes urb y se abre el panel. Todo está a una tecla.'], [5.2, 'P abre la paleta. Escribe lo que buscas y se filtra al momento.'], [10.6, 'Enter lanza el comando. Este resume tu red.'], [14.2, 'Al salir vuelves al panel.']],
    god: [[0, 'urb god abre tu Zsh dentro de su propio espacio de trabajo.'], [4.7, 'Dejas algo en marcha. Aquí, un reloj.'], [11.5, 'Ctrl+B d te saca. El programa sigue corriendo.'], [14.6, 'Vuelves a entrar y el reloj no se ha parado.']],
    red: [[0, 'Creas un laboratorio con su objetivo.'], [5.8, 'recon initial lo escanea. No hay que repetir la IP.'], [14.5, 'Puertos, servicios y versiones. El escaneo se queda como S-001.'], [18.4, 'Apuntas lo que encuentras.'], [26.2, 'Y sacas el informe.']],
    blue: [[0, 'Creas un espacio para la investigación.'], [3, 'Importas los accesos de un equipo Windows.'], [7.8, 'BLUE busca fuerza bruta: 1 alerta.'], [12.6, 'La alerta dice de qué IP viene, cuándo y en qué eventos se basa.'], [17.8, 'Abres un caso y le enlazas la alerta.']]
  };
  let name = '', take = null, t = 0, n = 0, rows = [], cur = [-1, -1], on = false, last = 0, cw = 8, ch = 16, wants = false, cols = 80;

  const BOX = { '─': '1010', '│': '0101', '╭': '1001', '╮': '0011', '╯': '0110', '╰': '1100', '├': '1101', '└': '1100' }; // derecha, arriba, izquierda, abajo
  const DBL = { '═': '1010', '║': '0101', '╔': '1001', '╗': '0011', '╝': '0110', '╚': '1100' };
  const glyph = (c, x, y) => {
    const mx = x + cw / 2, my = y + ch / 2, w = Math.max(1, cw * .12);
    if (c === '█') { cx.fillRect(x, y, cw + .5, ch + .5); return; }
    if (c === '▌') { cx.fillRect(x, y, cw / 2, ch); return; }
    if (c === '━') { cx.fillRect(x, my - w, cw + .5, w * 2); return; }
    const b = BOX[c] || DBL[c];
    if (!b) { cx.textAlign = 'center'; cx.fillText(c, mx, my); cx.textAlign = 'left'; return; }
    for (const o of BOX[c] ? [0] : [-w * 1.4, w * 1.4]) {
      if (b[0] === '1') cx.fillRect(mx + o - w / 2, my + o - w / 2, cw / 2 - o + w, w);
      if (b[2] === '1') cx.fillRect(x, my + o - w / 2, cw / 2 + o + w / 2, w);
      if (b[1] === '1') cx.fillRect(mx + o - w / 2, y, w, ch / 2 + o + w / 2);
      if (b[3] === '1') cx.fillRect(mx + o - w / 2, my + o - w / 2, w, ch / 2 - o + w);
    }
  };
  const paintRow = r => {
    const y = r * ch; let col = 0;
    cx.fillStyle = '#0c0c0c'; cx.fillRect(0, y, cv.width, ch + 1);
    const line = take.L[rows[r]] || [];
    for (let i = 0; i < line.length; i += 2) {
      const [fg, bg, bold, dim] = take.S[line[i + 1]], text = [...line[i]], x = col * cw;
      if (bg) { cx.globalAlpha = 1; cx.fillStyle = bg; cx.fillRect(x, y, text.length * cw + .5, ch + 1); }
      cx.fillStyle = fg || '#f2f2f2'; cx.globalAlpha = dim ? .66 : 1;
      cx.font = (bold ? '700 ' : '500 ') + cw / .6 + 'px ' + FONT;
      text.forEach((c, k) => { if (c === ' ') return; if (c > '\u024f') glyph(c, x + k * cw, y); else cx.fillText(c, x + k * cw, y + ch / 2); });
      col += text.length;
    }
    cx.globalAlpha = 1;
    if (cur[1] === r) { cx.fillStyle = '#ffc800'; cx.fillRect(cur[0] * cw, y + ch * .06, cw, ch * .88); }
  };
  const paint = () => { if (take) for (let r = 0; r < take.h; r++) paintRow(r); };
  const size = () => {
    cols = slim.matches ? 64 : 80;
    const w = Math.round(cv.clientWidth * Math.min(3, devicePixelRatio || 1));
    if (!w) return;
    cw = w / cols; ch = Math.round(cw / .6 * TALL);
    cv.width = w; cv.height = ch * (cols === 80 ? 24 : 26); cx.textBaseline = 'middle';
    paint();
  };
  const len = () => take.F[take.F.length - 1][0] + 600;
  const caption = () => { const s = TXT[name].filter(x => x[0] * 1000 <= t).pop()[1]; if (say.textContent !== s) say.textContent = s; };
  // Lleva la pantalla al instante t; hacia atrás, repite desde el principio
  const seek = to => {
    if (to < t || !n) { n = 0; rows = Array(take.h).fill(0); cur = [-1, -1]; }
    t = to; const dirty = new Set(n ? [] : rows.keys());
    while (n < take.F.length && take.F[n][0] <= t) {
      const f = take.F[n++]; dirty.add(cur[1]); cur = [f[1], f[2]]; dirty.add(cur[1]);
      for (let i = 3; i < f.length; i += 2) { rows[f[i]] = f[i + 1]; dirty.add(f[i]); }
    }
    dirty.forEach(r => { if (r >= 0 && r < take.h) paintRow(r); });
    bar.value = Math.round(t / len() * 1000); bar.setAttribute('aria-valuetext', Math.round(t / 1000) + ' de ' + Math.round(len() / 1000) + ' segundos'); caption();
  };
  const label = () => { play.textContent = on ? 'Pausar' : take && t >= len() ? 'Repetir' : 'Reproducir'; };
  const tick = now => {
    if (!on) return;
    seek(Math.min(len(), t + Math.max(0, Math.min(200, now - last)))); last = now;
    if (t >= len()) { on = false; label(); } else requestAnimationFrame(tick);
  };
  const go = () => { if (on || !take) return; if (t >= len()) seek(0); on = true; last = performance.now(); label(); requestAnimationFrame(tick); };
  const stop = () => { on = false; label(); };
  const load = (id, start) => {
    stop(); name = id; root.dataset.scene = id;
    tabs.forEach(b => b.setAttribute('aria-pressed', b.dataset.scene === id));
    const ready = () => {
      if (name !== id) return;
      take = window.URB_DEMO[id][slim.matches ? 64 : 80]; t = 0; n = 0; rows = Array(take.h).fill(0); cur = [-1, -1]; size();
      if (start) { seek(0); go(); } else { seek(len()); label(); }
    };
    if (window.URB_DEMO && window.URB_DEMO[id]) { ready(); return; }
    const s = document.createElement('script'); s.src = 'demo/' + id + '.js'; s.onload = ready;
    s.onerror = () => { say.textContent = 'No se ha podido cargar esta grabación. Recarga la página para intentarlo otra vez.'; };
    document.head.append(s);
  };
  tabs.forEach(b => b.addEventListener('click', () => { wants = true; load(b.dataset.scene, true); }));
  play.addEventListener('click', () => { wants = true; on ? stop() : go(); });
  bar.addEventListener('input', () => { if (take) { stop(); seek(bar.value / 1000 * len()); label(); } });
  slim.addEventListener('change', () => { if (take) load(name, on); });
  new ResizeObserver(size).observe(cv);

  // Carga al acercarse y arranca al verse, salvo que el sistema pida menos movimiento
  const near = new IntersectionObserver(e => {
    if (!e[0].isIntersecting) return;
    near.disconnect(); root.classList.add('live');
    const begin = () => load('panel', false);
    Promise.race([Promise.all([document.fonts.load('500 16px "JetBrains Mono"', 'a│'), document.fonts.load('700 16px "JetBrains Mono"')]), new Promise(r => setTimeout(r, 2500))]).then(begin, begin);
  }, { rootMargin: '900px 0px' });
  near.observe(root);
  if (!calm) new IntersectionObserver(e => {
    if (!e[0].isIntersecting) { if (on) stop(); return; }
    if (!wants) { const wait = setInterval(() => { if (take) { clearInterval(wait); if (!wants) { wants = true; seek(0); go(); } } }, 80); }
  }, { threshold: .55 }).observe(cv);
}
