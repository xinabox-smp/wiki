"""Builds the wiki into site/. Needs only Python, nothing to install.   python build.py"""
import html, json, re, shutil, sys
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
    events = []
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
    # wiki.js fills this in from the dates, so it's right on the day someone reads it
    now = '<div id="events-now"><p>See the dates in the timeline below.</p></div>'
    out = [now if o == '\0{{events-now}}' else event_list(events) if o == '\0{{events-list}}' else o for o in out]
    return '\n'.join(out), heads

def main():
    order = [p for _, ps in CONF['nav'] for p in ps]
    files = {p.stem: p.read_text(encoding='utf8') for p in (ROOT / 'docs').glob('*.md')}
    for p in set(order) ^ set(files): problems.append(f'{p}: in only one of nav and docs/')
    title = {k: re.search(r'^# (.+)', v, re.M)[1] for k, v in files.items()}
    label = lambda p: 'Home' if p == 'index' else title[p]
    pages = {k: render(v) for k, v in files.items()}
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
        nav = ''.join(f'<h2>{esc(g)}</h2><ul>' + ''.join(f'<li><a href="{p}.html"{" aria-current=page" if p == k else ""}>{esc(label(p))}</a></li>' for p in ps) + '</ul>' for g, ps in CONF['nav'])
        toc = [h for h in heads if h[0] == 2]
        toc = '<nav class="toc" aria-label="On this page"><h2>On this page</h2><ul>' + ''.join(f'<li><a href="#{s}">{esc(t)}</a></li>' for _, s, t in toc) + '</ul></nav>' if len(toc) > 2 else ''
        edit = f'<a href="https://github.com/{CONF["repo"]}/edit/{CONF["branch"]}/docs/{k}.md">Edit this page</a>' if CONF['repo'] else ''
        page = shell
        for a, b in {'TITLE': esc(CONF['name'] if k == 'index' else f'{title[k]} - {CONF["name"]}'), 'NAME': esc(CONF['name']), 'NAV': nav, 'TOC': toc,
                     'EDIT': edit, 'SUGGEST': esc(CONF['suggest']), 'BODY': body}.items(): page = page.replace(f'%{a}%', b)
        (OUT / f'{k}.html').write_text(page, encoding='utf8', newline='\n')
        for n, part in enumerate(re.split(r'(?=<h2 id=)', body)):
            m = re.match(r'<h2 id="([^"]+)">(.*?)</h2>', part)
            index.append({'u': f'{k}.html' + (f'#{m[1]}' if m else ''), 'p': label(k), 'h': text(m[2]) if m else '', 't': text(part[m.end():] if m else re.sub(r'<h1.*?</h1>', '', part))})
    (OUT / 'search-index.js').write_text('window.SEARCH=' + json.dumps(index, ensure_ascii=False).replace('</', '<\\/'), encoding='utf8')
    (OUT / '.nojekyll').write_text('')
    print(f'Built {len(pages)} pages into {OUT}')
main()
