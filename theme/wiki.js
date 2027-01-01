// An old or nearly right address, like /player-eli69.html or /player/Louis_CoolSorta: go to the real one
if (document.getElementById('missing')) {
  const real = location.pathname.replace(/\.html$/, '').toLowerCase().replace(/^\/players?[-\/](?=.)/, '/player/').split('/').map(x => x.replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')).filter(Boolean).join('/');
  const to = '/' + (real === 'player' ? 'players' : real === 'index' ? '' : real);
  if (to !== location.pathname) location.replace(to + location.hash);
}

const $ = id => document.getElementById(id), q = $('q'), box = $('results'), menu = $('menu');
menu.onclick = () => menu.setAttribute('aria-expanded', document.body.classList.toggle('open'));
q.oninput = () => {
  const words = q.value.toLowerCase().split(/\s+/).filter(Boolean);
  box.replaceChildren();
  box.hidden = !words.length;
  if (!words.length) return;
  const hits = SEARCH.map(s => {
    const top = (s.p + ' ' + s.h).toLowerCase(), all = top + ' ' + s.t.toLowerCase();
    return [words.every(w => all.includes(w)) ? 1 + words.filter(w => top.includes(w)).length * 5 : 0, s];
  }).filter(h => h[0]).sort((a, b) => b[0] - a[0]).slice(0, 8);
  for (const [, s] of hits) {
    const a = document.createElement('a'), b = document.createElement('strong'), t = document.createElement('span');
    const at = Math.max(0, s.t.toLowerCase().indexOf(words[0]) - 30);
    a.href = s.u; b.textContent = s.h ? s.p + ': ' + s.h : s.p;
    t.textContent = (at ? '…' : '') + s.t.slice(at, at + 100);
    a.append(b, t); box.append(a);
  }
  if (!hits.length) { const p = document.createElement('p'); p.textContent = 'Nothing found. Try another word.'; box.append(p); }
};
q.onkeydown = e => {
  if (e.key === 'Escape') { q.value = ''; q.oninput(); }
  if (e.key === 'Enter' && box.querySelector('a')) box.querySelector('a').click();
};
box.onclick = () => { box.hidden = true; };
document.addEventListener('click', e => { if (!e.target.closest('.search')) box.hidden = true; });

// Events page: what's on, coming up or over, going by today's date on the server (Eastern time)
const now = $('events-now');
if (now) {
  const today = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
  const day = d => new Date(d + 'T12:00:00Z'), left = d => Math.round((day(d) - day(today)) / 864e5);
  const show = d => day(d).toLocaleDateString('en-US', { month: 'long', day: 'numeric', timeZone: 'UTC' });
  const state = e => e.dataset.until < today ? 'over' : e.dataset.from > today ? 'soon' : 'on';
  for (const e of document.querySelectorAll('.event, .events li')) {
    const s = state(e);
    if (s === 'over') continue;
    const b = document.createElement('span');
    b.className = 'state ' + s; b.textContent = s === 'on' ? 'On now' : 'Coming up';
    e.append(b);
  }
  const all = [...document.querySelectorAll('.events li')], on = all.filter(e => state(e) === 'on'), soon = all.filter(e => state(e) === 'soon').reverse();
  const list = (items, text) => {
    const ul = document.createElement('ul');
    for (const e of items) {
      const li = document.createElement('li'), a = document.createElement('a'), from = e.querySelector('a');
      a.href = from.getAttribute('href'); a.textContent = from.textContent;
      li.append(a, text(e)); ul.append(li);
    }
    return ul;
  };
  const title = t => { const p = document.createElement('p'), b = document.createElement('strong'); b.textContent = t; p.append(b); return p; };
  const last = e => left(e.dataset.until) === 0 ? ': today is the last day' : ': until ' + show(e.dataset.until);
  now.replaceChildren(on.length ? title('On now') : document.createElement('p'));
  if (on.length) now.append(list(on, last)); else now.firstChild.textContent = 'No events are running today.';
  if (soon.length) now.append(title('Coming up'), list(soon, e => ': starts ' + (left(e.dataset.from) === 1 ? 'tomorrow' : show(e.dataset.from))));
}

// Player pages: swap in today's numbers from the server. If it doesn't answer, the ones from the last build stay
const card = document.querySelector('.player');
if (card) {
  const n = x => Math.floor(x || 0).toLocaleString('en-US');
  const put = (k, v) => { const e = card.querySelector(`[data-stat="${k}"]`); if (e) e.textContent = v; };
  fetch('https://api.xinabox.net/players/' + encodeURIComponent(card.dataset.player)).then(r => r.ok ? r.json() : null).then(p => {
    if (!p) return;
    if (p.playtime) { put('hours', n(p.playtime.total_minutes / 60)); put('active', n(p.playtime.active_minutes / 60)); }
    if (p.diamonds) put('diamonds', n(p.diamonds.total));
    for (const k of ['fishing', 'mining']) if (p[k]) { put(k, n(p[k].total)); put(k + '-legendary', n(p[k].legendary)); }
    if (p.stats) { put('deaths', n(p.stats.deaths)); put('blocks', n(p.stats.blocks_mined)); put('mobs', n(p.stats.mob_kills)); put('walked', n(p.stats.walked_km) + ' km'); }
    if (p.online) { const o = document.createElement('div'), t = document.createElement('dt'), d = document.createElement('dd'); t.textContent = 'Right now'; d.textContent = 'Online'; d.className = 'online'; o.append(t, d); card.querySelector('dl').prepend(o); }
  }).catch(() => {});
}
