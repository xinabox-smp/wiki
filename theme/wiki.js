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
