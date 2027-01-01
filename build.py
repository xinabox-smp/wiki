"""Builds the wiki into site/. Needs only Python, nothing to install.   python build.py   (python build.py look: also opens it in your browser)"""
import hashlib, html, json, re, shutil, sys
from datetime import date
from pathlib import Path
ROOT = Path(__file__).parent
CONF = json.loads((ROOT / 'wiki.json').read_text(encoding='utf8'))
DATA = {p.stem: json.loads(p.read_text(encoding='utf8')) for p in (ROOT / 'data').glob('*.json')}
OUT = ROOT / 'site'
esc = lambda s: html.escape(str(s), quote=True)
slug = lambda s: re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')
problems = []

# ---------- text inside a line ----------
def inline(text):
    keep = []
    def stash(h): keep.append(h); return f'\0{len(keep) - 1}\0'
    text = re.sub(r'`([^`]+)`', lambda m: stash(f'<code>{esc(m[1])}</code>'), text)
    def link(m):
        url = re.sub(r'^([a-z0-9-]+)\.md(#.*)?$', lambda u: f'{u[1]}.html{u[2] or ""}', m[2])
        if not re.match(r'(https://|[a-z0-9-]+\.html(#|$)|#)', url): problems.append(f'odd link: {m[2]}')
        return stash(f'<a href="{esc(url)}">') + m[1] + stash('</a>')
    text = esc(re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', link, text))
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'(?<![\w*])\*([^*\s][^*]*)\*(?![\w*])', r'<em>\1</em>', text)
    while '\0' in text: text = re.sub('\0(\\d+)\0', lambda m: keep[int(m[1])], text)
    return text

# ---------- lists filled in from data/ ----------
def table(head, rows, cls=''):
    h = ''.join(f'<th scope="col">{c}</th>' for c in head)
    return f'<div class="table"><table class="{cls}"><thead><tr>{h}</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in rows) + '</tbody></table></div>'
tier = lambda t: f'<span class="tier {slug(t)}">{esc(t)}</span>'
def fill(name):
    kind, _, arg = name.partition(':')
    if kind in ('fishing-tiers', 'mining-tiers'):
        return table(['Tier', 'Chance'], [[tier(t['tier']), f'{t["chance"]:g}%'] for t in DATA[kind]])
    if kind == 'badges':
        return table(['Skill', 'Copper', 'Iron', 'Gold', 'Diamond', 'Netherite', 'Weekly bonus'],
                     [[f'<strong>{esc(s["skill"])}</strong><br><small>{esc(s["unit"])}</small>'] + [f'{a:,}' for a in s['amounts']] + [f'First {s["weekly"]:,}'] for s in DATA[kind]])
    if kind == 'gear':
        return table(['Item', 'Rarity', 'Bonuses'], [[f'<strong>{esc(g["name"])}</strong>', tier(g['rarity']), '<br>'.join(map(esc, g['stats']))] for g in DATA[kind][arg]])
    if kind == 'cosmetics':
        def dot(c):
            if arg == 'particle': return ''
            cs = c['colors']
            if not cs: return ''
            return f'<span class="dot" style="background:{cs[0] if len(cs) == 1 else "linear-gradient(90deg," + ",".join(cs) + ")"}"></span>'
        return table(['Name', 'From', 'Released'], [[dot(c) + esc(c['name']), esc(c['from']), esc(c['released'])] for c in DATA[kind] if c['kind'] == arg], 'cosmetics')
    raise KeyError(name)

# ---------- players: {{player:Name}} at the top of docs/player-<name>.md, {{players}} for the list. Numbers and skins come from players.py ----------
PLAYERS = DATA.get('players', {})
num = lambda n: f'{n or 0:,.0f}'
def player_rows(p):
    a, m = p['api'], p['more']; t, d, f, b, s = (a.get(k) or {} for k in ('playtime', 'diamonds', 'fishing', 'mining', 'stats'))
    return [('id', 'Player ID', f'#{p["id"]}'), ('joined', 'Joined', p['joined']),
            ('hours', 'Hours played', num(t.get('total_minutes', 0) // 60)), ('active', 'Hours active', num(t.get('active_minutes', 0) // 60)),
            ('diamonds', 'Diamonds', num(d.get('total'))), ('deaths', 'Deaths', num(s.get('deaths'))),
            ('fishing', 'Fishing finds', num(f.get('total'))), ('fishing-legendary', 'Legendary fish finds', num(f.get('legendary'))),
            ('mining', 'Mining boxes', num(b.get('total'))), ('mining-legendary', 'Legendary boxes', num(b.get('legendary'))),
            ('blocks', 'Blocks mined', num(s.get('blocks_mined'))), ('mobs', 'Mobs defeated', num(s.get('mob_kills'))),
            ('walked', 'Walked', num(s.get('walked_km')) + ' km'), ('flown', 'Flown', num(m['flown'] / 100000) + ' km')] \
         + [(k, label, f'{esc(m[k][0])} <small>({num(m[k][1])})</small>') for k, label in (('block', 'Most mined block'), ('mob', 'Most defeated mob')) if m.get(k)]
def player_box(name):
    p = PLAYERS.get(name)
    if not p:
        print(f'note: no numbers for {name} yet, run players.py'); return ''
    rows = ''.join(f'<div><dt>{l}</dt><dd data-stat="{k}">{v}</dd></div>' for k, l, v in player_rows(p))
    box = f'<div class="player" data-player="{esc(name)}"><img src="skins/{slug(name)}.png" alt="{esc(name)}\'s Minecraft skin" width="170"><dl>{rows}</dl></div>'
    return box
def player_end(name):
    p, box = PLAYERS.get(name) or {}, ''
    medal = {1: '1st', 2: '2nd', 3: '3rd'}
    if p.get('records'):
        box += '<h2 id="server-records">Server records</h2><ul class="records">' + ''.join(f'<li><span class="place p{n}">{medal[n]}</span><span>{esc(l)}</span><strong>{esc(v)}</strong></li>' for n, l, v in p['records']) + '</ul>'
    if p.get('colors') or p.get('particles'):
        dot = lambda cs: f'<span class="dot" style="background:{cs[0] if len(cs) == 1 else "linear-gradient(90deg," + ",".join(cs) + ")"}"></span>' if cs else ''
        box += '<h2 id="cosmetics">Cosmetics</h2><ul class="chips">' + ''.join(f'<li>{dot(c)}{esc(n)}</li>' for n, c in p.get('colors', [])) + ''.join(f'<li>{esc(n)} particle</li>' for n in p.get('particles', [])) + f'</ul><p><small>Records and cosmetics were last checked {p["checked"]}.</small></p>'
    return box
def player_list():
    hours = lambda p: (p['api'].get('playtime') or {}).get('total_minutes', 0) // 60
    return '<ul class="players">' + ''.join(f'<li><a href="player-{slug(n)}.html"><img src="skins/{slug(n)}-head.png" alt="" width="48" height="48"><span><strong>{esc(n)}</strong><small>#{p["id"]} · {num(hours(p))} hours</small></span></a></li>'
        for n, p in sorted(PLAYERS.items(), key=lambda x: -hours(x[1])) if (ROOT / f'docs/player-{slug(n)}.md').exists()) + '</ul>'
def link_players(page, body):
    """Turns player names on other pages into links to their page."""
    names = {n: f'player-{slug(n)}' for n in PLAYERS if (ROOT / f'docs/player-{slug(n)}.md').exists() and f'player-{slug(n)}' != page}
    if not names or page == 'players': return body
    find = re.compile(r'(?<![\w@/.-])(' + '|'.join(map(re.escape, sorted(names, key=len, reverse=True))) + r')(?![\w-]|\.\w)')
    out, skip = [], 0
    for part in re.split(r'(<[^>]+>)', body):
        if re.match(r'<(a|code|pre|h1|h2|h3)\b', part): skip += 1
        elif re.match(r'</(a|code|pre|h1|h2|h3)>', part): skip -= 1
        elif not part.startswith('<') and not skip: part = find.sub(lambda m: f'<a href="{names[m[1]]}.html">{m[1]}</a>', part)
        out.append(part)
    return ''.join(out)

# ---------- events: {{event:first day:last day}} or {{event:first day:last day:text to show instead}} under a ### heading ----------
def days(a, b):
    f = lambda d, y=True: f'{d:%b} {d.day}' + (f', {d.year}' if y else '')
    if a == b: return f(a)
    if a.year != b.year: return f'{f(a)} \u2013 {f(b)}'
    return f'{f(a, False)}\u2013{b.day}, {b.year}' if a.month == b.month else f'{f(a, False)} \u2013 {f(b)}'
def event_attrs(e): return f'data-from="{e["from"]}" data-until="{e["until"]}"'
def event_list(events):
    return '<ol class="events">' + ''.join(f'<li {event_attrs(e)}><span class="when">{esc(e["when"])}</span><a href="#{e["id"]}">{esc(e["name"])}</a></li>' for e in events) + '</ol>'

# ---------- a whole page ----------
def render(md):
    events, who = [], None
    out, heads, lines, i = [], [], md.replace('\r', '').split('\n'), 0
    special = re.compile(r'(#{1,3} |[-*] |\d+\. |\||```|> |\{\{)')
    while i < len(lines):
        l = lines[i]
        if not l.strip(): i += 1
        elif l.startswith('```'):
            j = i + 1
            while j < len(lines) and not lines[j].startswith('```'): j += 1
            out.append('<pre><code>' + esc('\n'.join(lines[i + 1:j])) + '</code></pre>'); i = j + 1
        elif m := re.match(r'(#{1,3}) (.+)', l):
            n, s = len(m[1]), slug(m[2])
            if n > 1: heads.append((n, s, m[2]))
            out.append(f'<h{n} id="{s}">{inline(m[2])}</h{n}>'); i += 1
        elif m := re.fullmatch(r'\{\{event:([\d-]+):([\d-]+)(?::([^}]+))?\}\}\s*', l):
            i += 1
            try: a, b = date.fromisoformat(m[1]), date.fromisoformat(m[2])
            except ValueError: problems.append(f'odd event date: {l}'); continue
            if a > b or not heads or heads[-1][0] != 3: problems.append(f'event ends before it starts, or has no ### heading: {l}'); continue
            events.append({'from': a, 'until': b, 'when': m[3] or days(a, b), 'name': heads[-1][2], 'id': heads[-1][1]})
            out.append(f'<p class="event" {event_attrs(events[-1])}><span class="when">{esc(events[-1]["when"])}</span></p>')
        elif l.strip() in ('{{events-now}}', '{{events-list}}'): out.append('\0' + l.strip()); i += 1
        elif m := re.fullmatch(r'\{\{player:(\w+)\}\}\s*', l): out.append(player_box(m[1])); who = m[1]; i += 1
        elif l.strip() == '{{players}}': out.append(player_list()); i += 1
        elif m := re.fullmatch(r'\{\{([a-z:-]+)\}\}\s*', l): out.append(fill(m[1])); i += 1
        elif l.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                rows.append([inline(c.strip()) for c in lines[i].strip().strip('|').split('|')]); i += 1
            if any(len(r) != len(rows[0]) for r in rows): problems.append(f'uneven table: {rows[0]}')
            out.append(table(rows[0], rows[2:]))
        elif m := re.match(r'([-*]|\d+\.) ', l):
            tag, pat = ('ul', r'[-*] ') if m[1] in '-*' else ('ol', r'\d+\. '); li = []
            while i < len(lines) and re.match(pat, lines[i]): li.append(f'<li>{inline(re.sub("^" + pat, "", lines[i]))}</li>'); i += 1
            out.append(f'<{tag}>{"".join(li)}</{tag}>')
        elif l.startswith('> '):
            q = []
            while i < len(lines) and lines[i].startswith('> '): q.append(lines[i][2:]); i += 1
            out.append(f'<blockquote><p>{inline(" ".join(q))}</p></blockquote>')
        else:
            p = [l]; i += 1
            while i < len(lines) and lines[i].strip() and not special.match(lines[i]): p.append(lines[i]); i += 1
            out.append(f'<p>{inline(" ".join(p))}</p>')
    if who: out.append(player_end(who)); heads += [(2, a, b) for a, b in re.findall(r'<h2 id="([^"]+)">([^<]+)</h2>', out[-1])]
    # wiki.js fills this in from the dates, so it's right on the day someone reads it
    now = '<div id="events-now"><p>See the dates in the timeline below.</p></div>'
    out = [now if o == '\0{{events-now}}' else event_list(events) if o == '\0{{events-list}}' else o for o in out]
    return '\n'.join(out), heads

# ---------- addresses: fishing.html is at /fishing, player-eli69.html at /player/eli69 ----------
def address(page): return '/' if page == 'index' else '/' + re.sub(r'^player-', 'player/', page)
def clean_links(h):
    h = re.sub(r'href="([a-z0-9-]+)\.html(#[^"]*)?"', lambda m: f'href="{address(m[1])}{m[2] or ""}"', h)
    return re.sub(r'(href|src)="((?:skins/|style\.css|wiki\.js|search-index\.js)[^"]*)"', r'\1="/\2"', h)

def main():
    order = [p for _, ps in CONF['nav'] for p in ps]
    files = {p.stem: p.read_text(encoding='utf8') for p in (ROOT / 'docs').glob('*.md')}
    for p in set(order) ^ {f for f in files if not f.startswith('player-')}: problems.append(f'{p}: in only one of nav and docs/')
    title = {k: re.search(r'^# (.+)', v, re.M)[1] for k, v in files.items()}
    label = lambda p: 'Home' if p == 'index' else title[p]
    pages = {k: render(v) for k, v in files.items()}
    pages = {k: (('<p class="crumb"><a href="players.html">All players</a></p>' if k.startswith('player-') else '') + link_players(k, b), h) for k, (b, h) in pages.items()}
    for k, (body, _) in pages.items():
        for page, anchor in re.findall(r'href="([a-z0-9-]+)\.html(?:#([^"]+))?"', body):
            if page not in pages: problems.append(f'{k}: no page {page}')
            elif anchor and f'id="{anchor}"' not in pages[page][0]: problems.append(f'{k}: no heading {page}#{anchor}')
    if problems: sys.exit('Fix these first:\n- ' + '\n- '.join(problems))
    if OUT.exists(): shutil.rmtree(OUT)
    shutil.copytree(ROOT / 'theme', OUT, ignore=shutil.ignore_patterns('page.html'))
    shell = (ROOT / 'theme/page.html').read_text(encoding='utf8')
    text = lambda h: html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h))).strip()
    index = []
    for k, (body, heads) in pages.items():
        nav = ''.join(f'<h2>{esc(g)}</h2><ul>' + ''.join(f'<li><a href="{p}.html"{" aria-current=page" if p == k or p == "players" and k.startswith("player-") else ""}>{esc(label(p))}</a></li>' for p in ps) + '</ul>' for g, ps in CONF['nav'])
        toc = [h for h in heads if h[0] == 2]
        toc = '<nav class="toc" aria-label="On this page"><h2>On this page</h2><ul>' + ''.join(f'<li><a href="#{s}">{esc(t)}</a></li>' for _, s, t in toc) + '</ul></nav>' if len(toc) > 2 else ''
        edit = f'<a href="https://github.com/{CONF["repo"]}/edit/{CONF["branch"]}/docs/{k}.md">Edit this page</a>' if CONF['repo'] else ''
        page = shell
        for a, b in {'TITLE': esc(CONF['name'] if k == 'index' else f'{title[k]} - {CONF["name"]}'), 'NAME': esc(CONF['name']), 'NAV': nav, 'TOC': toc,
                     'EDIT': edit, 'SUGGEST': esc(CONF['suggest']), 'BODY': body}.items(): page = page.replace(f'%{a}%', b)
        (OUT / f'{k}.html').write_text(page, encoding='utf8', newline='\n')
        for n, part in enumerate(re.split(r'(?=<h2 id=)', body)):
            m = re.match(r'<h2 id="([^"]+)">(.*?)</h2>', part)
            index.append({'u': address(k) + (f'#{m[1]}' if m else ''), 'p': label(k), 'h': text(m[2]) if m else '', 't': text(part[m.end():] if m else re.sub(r'<h1.*?</h1>', '', part))})
    (OUT / 'search-index.js').write_text('window.SEARCH=' + json.dumps(index, ensure_ascii=False).replace('</', '<\\/'), encoding='utf8')
    (OUT / '.nojekyll').write_text('')
    # a new ?v= whenever one of these changes, so nobody's browser mixes an old one with a new page
    missing = shell
    for a, b in {'TITLE': f'Page not found - {esc(CONF["name"])}', 'NAME': esc(CONF['name']), 'NAV': nav.replace(' aria-current=page', ''), 'TOC': '', 'EDIT': '', 'SUGGEST': esc(CONF['suggest']),
                 'BODY': '<h1 id="missing">Page not found</h1><p>There is no page here. Try the search, or go to the <a href="index.html">home page</a>.</p>'}.items(): missing = missing.replace(f'%{a}%', b)
    (OUT / '404.html').write_text(missing, encoding='utf8', newline='\n')
    for f in OUT.glob('*.html'):
        page = clean_links(f.read_text(encoding='utf8'))
        for a in ('style.css', 'wiki.js', 'search-index.js'): page = page.replace(f'"/{a}"', f'"/{a}?v={hashlib.md5((OUT / a).read_bytes()).hexdigest()[:8]}"')
        to = OUT / (address(f.stem)[1:] + '.html') if f.stem.startswith('player-') else f
        to.parent.mkdir(exist_ok=True); to.write_text(page, encoding='utf8', newline='\n')
        if to != f: f.unlink()
    print(f'Built {len(pages)} pages into {OUT}')
main()
if 'look' in sys.argv:
    import http.server, webbrowser
    class Look(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a): super().__init__(*a, directory=str(OUT))
        def translate_path(self, path):
            p = super().translate_path(path)
            return p if Path(p).is_file() or self.path.split('?')[0] == '/' or not Path(p + '.html').is_file() else p + '.html'
        def send_error(self, code, *a):
            if code != 404: return super().send_error(code, *a)
            self.send_response(404); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.end_headers(); self.wfile.write((OUT / '404.html').read_bytes())
    print('http://127.0.0.1:8380   (Ctrl+C to stop)')
    if 'quiet' not in sys.argv: webbrowser.open('http://127.0.0.1:8380')
    http.server.ThreadingHTTPServer(('127.0.0.1', 8380), Look).serve_forever()
