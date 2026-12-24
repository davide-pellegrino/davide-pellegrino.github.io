{
const $ = (q, el = document) => el.querySelector(q), $$ = (q, el = document) => [...el.querySelectorAll(q)];
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const still = matchMedia('(prefers-reduced-motion:reduce)').matches;
const num = (v, d) => Math.abs(v).toLocaleString('en-GB', {minimumFractionDigits: d, maximumFractionDigits: d});
const fm = (v, c) => (v < 0 ? '−' : (c.plus && v > 0 ? '+' : '')) + num(v, c.d) + c.u;

/* tooltip */
const tip = $('#tip');
const show = (e, h) => { tip.innerHTML = h; tip.hidden = false; const w = tip.offsetWidth; tip.style.left = Math.min(innerWidth - w - 8, Math.max(8, e.clientX - w / 2)) + 'px'; tip.style.top = Math.max(8, e.clientY - tip.offsetHeight - 16) + 'px'; };
const hide = () => { tip.hidden = true; };

/* column chart */
const column = (s, c) => {
  const W = s.clientWidth, H = +s.getAttribute('height'), v = c.v, n = v.length; if (!W) return;
  const lo = Math.min(0, ...v.map(r => r[1])), hi = Math.max(0, ...v.map(r => r[1])), t = 26, b = 48, y = x => t + (hi - x) / (hi - lo || 1) * (H - t - b), bw = W / n, g = Math.min(8, bw * .22);
  let o = v.map((r, i) => { const h = Math.max(1, Math.abs(y(r[1]) - y(0))); return `<rect x="${i * bw + g / 2}" y="${y(Math.max(0, r[1]))}" width="${Math.max(1, bw - g)}" height="${h}" rx="${Math.min(3, (bw - g) / 3)}" fill="var(--${r[2] ? 'acc' : 'ctx'})"/>`; }).join('');
  o += `<line x1="0" x2="${W}" y1="${y(0)}" y2="${y(0)}" stroke="var(--mute)"/>`;
  const by = v.map((r, i) => [Math.abs(r[1]), i]).sort((a, z) => z[0] - a[0]);
  const want = bw >= 62 ? v.map((_, i) => i) : [...by.filter(a => v[a[1]][2]).slice(0, W < 420 ? 1 : 2).map(a => a[1]), ...(n < 24 ? [by[0][1]] : [])];
  const lab = []; [...new Set(want)].forEach(i => { if (!lab.some(q => Math.abs(q - i) * bw < 60)) lab.push(i); });
  lab.forEach(i => { const r = v[i], x = Math.min(W - 28, Math.max(28, (i + .5) * bw)); o += `<text class="k" text-anchor="middle" x="${x}" y="${r[1] < 0 ? y(r[1]) + 17 : y(r[1]) - 8}">${fm(r[1], c)}</text>`; });
  const every = Math.max(1, Math.ceil(n / Math.max(2, Math.floor(W / 96)))), last = n - 1;
  v.forEach((r, i) => { const end = i === last, ok = i % every === 0 && (last - i) * bw > (bw > 92 ? 84 : 122); if (!(ok || end)) return; const wide = bw > 92; o += `<text x="${wide ? (i + .5) * bw : i === 0 ? 0 : end ? W : (i + .5) * bw}" y="${H - 6}" text-anchor="${wide ? 'middle' : i === 0 ? 'start' : end ? 'end' : 'middle'}">${esc(r[0])}</text>`; });
  s.innerHTML = o;
  s.onpointermove = e => { const q = s.getBoundingClientRect(), i = Math.max(0, Math.min(n - 1, Math.floor((e.clientX - q.left) / bw))); show(e, `${esc(v[i][0])}<br><b>${fm(v[i][1], c)}</b>`); };
  s.onpointerleave = hide;
};

/* line chart */
const line = (s, c) => {
  const W = s.clientWidth, H = +s.getAttribute('height'), v = c.v, n = v.length, m = c.names.length; if (!W) return;
  const all = v.flatMap(r => r.slice(1)), mx = Math.max(...all), mn = c.zero ? 0 : Math.min(...all), raw = (mx - mn) / 4, p10 = 10 ** Math.floor(Math.log10(raw)), st = [1, 2, 2.5, 5, 10].map(k => k * p10).find(k => k >= raw), hi = mx + (mx - mn) * .07, lo = c.zero ? 0 : Math.floor(mn / st) * st;
  const t = 20, b = 34, rp = m > 1 ? 92 : 70, lp = 44, x = i => lp + i / (n - 1) * (W - rp - lp), y = q => t + (hi - q) / (hi - lo) * (H - t - b);
  let o = ''; const gd = st % 1 ? 1 : 0;
  for (let g = Math.ceil(lo / st) * st; g < hi; g += st) o += `<line x1="0" x2="${W - rp}" y1="${y(g)}" y2="${y(g)}" stroke="var(--rule)"/><text x="0" y="${y(g) - 6}">${g < 0 ? '−' : ''}${num(g, gd)}</text>`;
  const tk = c.ticks && c.ticks.length ? c.ticks : [0, .25, .5, .75, 1].map(k => v[Math.round(k * (n - 1))][0]);
  (W < 560 ? tk.filter((_, i) => i % 2 === 0) : tk).forEach((k, j) => { const i = v.findIndex(r => r[0] === k); if (i >= 0) o += `<text x="${x(i)}" y="${H - 6}" text-anchor="${j === 0 ? 'start' : i > n * .93 ? 'end' : 'middle'}">${esc(k)}</text>`; });
  const ends = c.names.map((k, j) => [j, y(v[n - 1][j + 1])]).sort((a, z) => a[1] - z[1]); for (let i = 1; i < ends.length; i++) if (ends[i][1] - ends[i - 1][1] < 38) ends[i][1] = ends[i - 1][1] + 38;
  const low = ends[ends.length - 1][1] - (H - b - 18); if (m > 1 && low > 0) ends.forEach(e => { e[1] -= low; });
  const col = j => `var(--${['acc', 'mute', 'ctx'][j] || 'ctx'})`;
  for (let j = 0; j < m; j++) o += `<path d="${v.map((r, i) => (i ? 'L' : 'M') + x(i).toFixed(1) + ' ' + y(r[j + 1]).toFixed(1)).join('')}" fill="none" stroke="${col(j)}" stroke-width="2.5" stroke-linejoin="round"/><circle cx="${x(n - 1)}" cy="${y(v[n - 1][j + 1])}" r="5" fill="${col(j)}"/>`;
  ends.forEach(([j, yy]) => { const val = fm(v[n - 1][j + 1], c); o += m > 1 ? `<text class="k" x="${x(n - 1) + 12}" y="${yy - 1}">${esc(c.names[j])}</text><text x="${x(n - 1) + 12}" y="${yy + 16}">${val}</text>` : `<text class="k" x="${x(n - 1) + 12}" y="${yy + 5}">${val}</text>`; });
  if (m === 1) { let k = 0; v.forEach((r, i) => { if (r[1] > v[k][1]) k = i; }); if (n - k > n * .08) o += `<circle cx="${x(k)}" cy="${y(v[k][1])}" r="4.5" fill="var(--acc)"/><text class="k" x="${x(k) + 11}" y="${y(v[k][1]) + 2}">${fm(v[k][1], c)}, ${esc(v[k][0])}</text>`; }
  s.innerHTML = o + `<line class="cr" y1="${t}" y2="${H - b}" stroke="var(--ink)" visibility="hidden"/>`;
  const cr = $('.cr', s);
  s.onpointermove = e => { const q = s.getBoundingClientRect(), i = Math.max(0, Math.min(n - 1, Math.round((e.clientX - q.left - lp) / (W - rp - lp) * (n - 1)))); cr.setAttribute('x1', x(i)); cr.setAttribute('x2', x(i)); cr.setAttribute('visibility', 'visible'); show(e, esc(v[i][0]) + c.names.map((k, j) => `<br>${m > 1 ? esc(k) + ' ' : ''}<b>${fm(v[i][j + 1], c)}</b>`).join('')); };
  s.onpointerleave = () => { hide(); cr.setAttribute('visibility', 'hidden'); };
};

const paint = new Map(), ro = new ResizeObserver(es => es.forEach(e => paint.get(e.target)?.()));
const live = (s, f) => { paint.set(s, f); f(); ro.observe(s); };
$$('svg[data-c]').forEach(s => { const c = C[s.dataset.c]; live(s, () => (c.t === 'line' ? line : column)(s, c)); });

/* the event window: drag it and the abnormal return is computed again */
const lab = $('#lab');
if (lab) {
  const D = LAB.days, n = D.length, H = +lab.getAttribute('height'), t = 40, b = 46, hi = Math.max(...D.map(d => d.ar)), lo = Math.min(...D.map(d => d.ar));
  let a = LAB.from, z = LAB.to, W = 0, bw = 0, parts = {};
  const y = q => t + (hi - q) / (hi - lo) * (H - t - b);
  const read = () => {
    const w = D.slice(a, z + 1), car = w.reduce((s, d) => s + d.ar, 0), T = car / (LAB.sigma * Math.sqrt(w.length)), sig = Math.abs(T) > 1.96;
    $('#car').textContent = (car < 0 ? '−' : '+') + num(car * 100, 1) + '%';
    $('#lab-say').innerHTML = `${w.length === 1 ? 'Move of BNB' : 'Cumulative move of BNB'} that Bitcoin does not explain, ${w.length === 1 ? 'on ' + w[0].d : w[0].d + ' to ' + w[w.length - 1].d}. <b>${sig ? 'Statistically significant' : 'Not statistically significant'}</b> (t = ${T < 0 ? '−' : ''}${num(T, 2)}).`;
    $$('#pre button').forEach(k => k.setAttribute('aria-pressed', +k.dataset.a === a && +k.dataset.z === z));
  };
  const place = (A = a, Z = z) => {
    parts.win.setAttribute('x', A * bw); parts.win.setAttribute('width', (Z + 1 - A) * bw);
    parts.l.setAttribute('transform', `translate(${A * bw},0)`); parts.r.setAttribute('transform', `translate(${(Z + 1) * bw},0)`);
    parts.bars.forEach((r, i) => r.classList.toggle('in', i >= a && i <= z));
    [[parts.l, a, 'First day'], [parts.r, z, 'Last day']].forEach(([g, i, k]) => { g.setAttribute('aria-valuenow', i); g.setAttribute('aria-valuetext', `${k}: ${D[i].d}`); });
  };
  const grip = k => `<g class="grip" id="g-${k}" role="slider" tabindex="0" aria-label="${k === 'l' ? 'First' : 'Last'} day of the window" aria-valuemin="0" aria-valuemax="${n - 1}"><rect class="hit" x="-22" y="0" width="44" height="${H - b + 14}"/><line y1="10" y2="${H - b + 8}"/><circle cy="10" r="9"/></g>`;
  const draw = () => {
    W = lab.clientWidth; if (!W) return; bw = W / n; const g = bw * .26, e = D.findIndex(d => d.day === 0);
    lab.innerHTML = `<line x1="0" x2="${W}" y1="${y(0)}" y2="${y(0)}" stroke="var(--mute)" opacity=".6"/>` + D.map((d, i) => `<rect class="bar" x="${i * bw + g / 2}" width="${bw - g}" y="${y(Math.max(0, d.ar))}" height="${Math.max(2, Math.abs(y(d.ar) - y(0)))}" rx="2"/>`).join('') +
      `<rect class="win" y="10" height="${H - b - 2}" rx="0"/>` + grip('l') + grip('r') +
      [0, e, n - 1].map((i, j) => `<text x="${j === 0 ? 0 : j === 2 ? W : (i + .5) * bw}" y="${H - 6}" text-anchor="${['start', 'middle', 'end'][j]}">${D[i].d}${j === 1 ? ', the hack' : ''}</text>`).join('');
    parts = {win: $('.win', lab), l: $('#g-l'), r: $('#g-r'), bars: $$('.bar', lab)}; place();
  };
  const set = (A, Z) => { a = Math.max(0, Math.min(A, n - 1)); z = Math.max(a, Math.min(Z, n - 1)); place(); read(); };
  let anim = 0;
  const glide = (A, Z) => { const a0 = a, z0 = z, s = performance.now(); a = A; z = Z; read(); if (still) return place(); cancelAnimationFrame(anim); const f = q => { const k = Math.min(1, (q - s) / 320), h = 1 - (1 - k) ** 3; place(a0 + (A - a0) * h, z0 + (Z - z0) * h); if (k < 1) anim = requestAnimationFrame(f); }; anim = requestAnimationFrame(f); };
  let drag = null; const at = e => (e.clientX - lab.getBoundingClientRect().left) / bw;
  lab.addEventListener('pointerdown', e => { const k = e.target.closest('.grip'); const p = at(e); drag = k ? k.id : e.target.closest('.win') ? 'win' : 'new'; if (drag === 'new') set(Math.floor(p), Math.floor(p)); drag = {k: drag, p, a, z}; lab.setPointerCapture(e.pointerId); if (k) k.focus({preventScroll: true}); });
  lab.addEventListener('pointermove', e => { if (!drag) return; const p = at(e); if (drag.k === 'g-l') set(Math.min(Math.round(p), z), z); else if (drag.k === 'g-r') set(a, Math.max(a, Math.round(p) - 1)); else if (drag.k === 'win') { const s = Math.max(-drag.a, Math.min(n - 1 - drag.z, Math.round(p - drag.p))); set(drag.a + s, drag.z + s); } else set(Math.floor(Math.min(p, drag.p)), Math.floor(Math.max(p, drag.p))); });
  ['pointerup', 'pointercancel', 'lostpointercapture'].forEach(k => lab.addEventListener(k, () => { drag = null; }));
  lab.addEventListener('keydown', e => { const d = {ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1}[e.key], g = e.target.closest('.grip'); if (!d || !g) return; e.preventDefault(); if (g.id === 'g-l') set(Math.min(a + d, z), z); else set(a, Math.max(a, z + d)); });
  $('#pre').addEventListener('click', e => { const k = e.target.closest('button'); if (k) glide(+k.dataset.a, +k.dataset.z); });
  live(lab, draw); read();
}

/* list: theme, search, show all */
const rows = $$('.row'), chips = $('#themes');
if (chips) {
  const q = $('#q'), more = $('#more'), FIRST = 6; let theme = 'All', open = rows.length <= FIRST + 1;
  const list = () => { const k = q.value.trim().toLowerCase(), narrowed = k || theme !== 'All'; let n = 0; rows.forEach(r => { const hit = (theme === 'All' || r.dataset.k === theme) && (!k || r.dataset.s.includes(k)); if (hit) n++; r.hidden = !hit || (!open && !narrowed && n > FIRST); }); more.hidden = open || narrowed; $('#none').hidden = n > 0; };
  chips.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; theme = b.textContent; $$('button', chips).forEach(x => x.setAttribute('aria-pressed', x === b)); list(); });
  q.addEventListener('input', list); more.addEventListener('click', () => { open = true; list(); rows[FIRST].focus(); }); $('.tools').hidden = false; list();
}

/* the backtest: choose a model and a period, see every breach */
const bt = $('#bt');
if (bt) fetch('/backtest.json').then(r => r.json()).then(B => {
  const day = [new Date(B.start + 'T12:00Z')]; for (const g of B.gaps) day.push(new Date(+day[day.length - 1] + g * 864e5));
  const n = day.length, H = +bt.getAttribute('height'), t = 14, b = 30, lp = 44, when = d => d.toLocaleDateString('en-GB', {day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC'});
  let m = 0, year = '';
  const p3 = p => p < .001 ? 'p < 0.001' : 'p = ' + p.toFixed(p < .1 ? 3 : 2);
  const draw = () => {
    const W = bt.clientWidth; if (!W) return;
    const M = B.models[m], own = i => !year || day[i].getUTCFullYear() === +year, a = day.findIndex((_, i) => own(i)); let z = a; while (z + 1 < n && own(z + 1)) z++;
    const k = z - a + 1, bw = (W - lp) / k, x = i => lp + (i - a + .5) * bw, hit = M.b.filter(i => i >= a && i <= z);
    let lo = 0, hi = 0; for (let i = a; i <= z; i++) { lo = Math.min(lo, B.r[i], -M.v[i]); hi = Math.max(hi, B.r[i]); }
    const y = q => t + (hi - q) / (hi - lo) * (H - t - b), st = hi - lo > 1100 ? 500 : 200; let o = '';
    for (let g = Math.ceil(lo / st) * st; g <= hi; g += st) o += `<line x1="0" x2="${W}" y1="${y(g)}" y2="${y(g)}" stroke="var(--rule)"/><text x="0" y="${y(g) - 6}">${g < 0 ? '−' : ''}${Math.abs(g) / 100}%</text>`;
    let bars = '', v = ''; for (let i = a; i <= z; i++) { bars += `M${x(i).toFixed(1)} ${y(0).toFixed(1)}V${y(B.r[i]).toFixed(1)}`; v += `${v ? 'L' : 'M'}${x(i).toFixed(1)} ${y(-M.v[i]).toFixed(1)}`; }
    o += `<path d="${bars}" stroke="var(--ctx)" stroke-width="${Math.max(.7, bw * .7)}"/><path d="${v}" fill="none" stroke="var(--ink)" stroke-width="1.6" stroke-linejoin="round"/>`;
    o += hit.map(i => `<path d="M${x(i)} ${y(0)}V${y(B.r[i])}" stroke="var(--acc)" stroke-width="${Math.max(1.4, bw * .7)}"/><circle cx="${x(i)}" cy="${y(B.r[i])}" r="4.5" fill="var(--acc)"/>`).join('');
    const part = d => year ? d.getUTCMonth() : d.getUTCFullYear(), gap = Math.max(1, Math.ceil(50 / (bw * (year ? 21 : 255))));
    for (let i = year ? a : a + 1; i <= z; i++) { const d = part(day[i]); if ((i === a || d !== part(day[i - 1])) && (year ? d : d + 1) % gap === 0 && x(i) < W - 24) o += `<text x="${x(i)}" y="${H - 6}">${year ? day[i].toLocaleDateString('en-GB', {month: 'short', timeZone: 'UTC'}) : d}</text>`; }
    bt.innerHTML = o + `<line class="cr" y1="${t}" y2="${H - b}" stroke="var(--ink)" visibility="hidden"/>`;
    $('#bt-n').textContent = hit.length;
    $('#bt-say').innerHTML = `${hit.length === 1 ? 'day' : 'days'} beyond the 99% VaR${year ? ' in ' + (year === '2026' ? 'the year' : year) : ''}, where ${num(k / 100, k > 999 ? 0 : 1)} are expected. <b>Over the eight years</b> the number of breaches is ${M.count < .05 ? 'too high' : 'acceptable'} (Kupiec ${p3(M.count)}) and they ${M.apart < .05 ? 'come in clusters' : 'do not clearly cluster'} (Christoffersen ${p3(M.apart)}).`;
    const cr = $('.cr', bt), set = new Set(hit);
    bt.onpointermove = e => { const q = bt.getBoundingClientRect(), i = Math.max(a, Math.min(z, a + Math.floor((e.clientX - q.left - lp) / bw))); cr.setAttribute('x1', x(i)); cr.setAttribute('x2', x(i)); cr.setAttribute('visibility', 'visible'); show(e, `${when(day[i])}<br>Result <b>${B.r[i] < 0 ? '−' : '+'}${num(B.r[i] / 100, 2)}%</b><br>99% VaR <b>${num(M.v[i] / 100, 2)}%</b>${set.has(i) ? '<br><b>Beyond the VaR</b>' : ''}`); };
    bt.onpointerleave = () => { hide(); cr.setAttribute('visibility', 'hidden'); };
  };
  [['#bt-m', k => { m = +k; }], ['#bt-p', k => { year = k; }]].forEach(([id, f]) => $(id).addEventListener('click', e => { const q = e.target.closest('button'); if (!q) return; $$(id + ' button').forEach(u => u.setAttribute('aria-pressed', u === q)); f(q.dataset.k); draw(); }));
  live(bt, draw);
});

/* the cut-off: refuse the riskiest tenths and see what it costs */
const cut = $('#cut');
if (cut) {
  const svg = $('#cut-c'), names = CUT.map((_, i) => i + 1 + (['st', 'nd', 'rd'][i] || 'th')), mean = a => a.reduce((s, r) => s + r[0], 0) / (a.length || 1);
  const draw = () => {
    const k = +cut.value, no = CUT.slice(0, k), yes = CUT.slice(k), all = mean(CUT);
    column(svg, {v: CUT.map((r, i) => [names[i], r[0], i < k ? 1 : 0]), u: '%', d: 1});
    $('#cut-n').textContent = k ? Math.round(CUT[k - 1][1]) + '%' : '0%'; cut.setAttribute('aria-valuetext', k ? `Riskiest ${k * 10}%` : 'None');
    $('#cut-say').innerHTML = k ? `of all defaults avoided by refusing the riskiest ${k * 10}% of loans. Among the loans that remain, <b>${num(mean(yes), 1)}%</b> default instead of ${num(all, 1)}%. The price: <b>${num((k * 100 - k * mean(no)) / (k * mean(no)), 1)}</b> good loans refused for each default avoided.` : `of defaults avoided. Every loan is accepted, and ${num(all, 1)}% of them default.`;
  };
  cut.addEventListener('input', draw); live(svg, draw);
}

/* article: copy the command, save the chart data */
$$('[data-copy]').forEach(b => b.addEventListener('click', async () => { try { await navigator.clipboard.writeText($('#' + b.dataset.copy).textContent); b.textContent = 'Copied'; } catch { b.textContent = 'Select the text to copy it'; } setTimeout(() => { b.textContent = 'Copy'; }, 1800); }));
$$('[data-csv]').forEach(b => b.addEventListener('click', () => { const t = $('table'), cell = s => /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([[...t.rows].map(r => [...r.cells].map(c => cell(c.dataset.v ?? c.textContent)).join(',')).join('\n') + '\n'], {type: 'text/csv'})); a.download = b.dataset.csv + '.csv'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000); }));
}
