"""Fetches the numbers, skins and records for the player pages.   pip install pillow && python players.py
A page gets them when docs/player-<name>.md has a line {{player:Name}}. Anything that can't be fetched keeps its last copy."""
import base64, io, json, math, re, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw
ROOT = Path(__file__).parent
FILE, PICS = ROOT / 'data/players.json', ROOT / 'theme/skins'
API = 'https://api.xinabox.net'
slug = lambda s: re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')
# what it says on the page, where the list is, and how to show the number
RECORDS = [
    ('Most diamonds', '/dia', 'total', '{:,.0f}'),
    ('Most fishing finds', '/fishing?tier=total', None, '{:,.0f}'),
    ('Most legendary fishing finds', '/fishing?tier=legendary', None, '{:,.0f}'),
    ('Most mining boxes', '/mining?tier=total', None, '{:,.0f}'),
    ('Most legendary mining boxes', '/mining?tier=legendary', None, '{:,.0f}'),
] + [(label, '/stats/top/' + path, None, show) for label, path, show in [
    ('Most hours played', 'custom/play_time', 'hours'), ('Most mobs defeated', 'custom/mob_kills', '{:,.0f}'),
    ('Farthest walked without sprinting', 'custom/walk_one_cm', 'km'), ('Farthest flown with an elytra', 'custom/aviate_one_cm', 'km'),
    ('Farthest ridden on a horse', 'custom/horse_one_cm', 'km'), ('Farthest by boat', 'custom/boat_one_cm', 'km'),
    ('Farthest on a happy ghast', 'custom/happy_ghast_one_cm', 'km'), ('Most villager trades', 'custom/traded_with_villager', '{:,.0f}'),
    ('Most animals bred', 'custom/animals_bred', '{:,.0f}'), ('Most jumps', 'custom/jump', '{:,.0f}'),
    ('Most bells rung', 'custom/bell_ring', '{:,.0f}'), ('Most nights slept', 'custom/sleep_in_bed', '{:,.0f}'),
    ('Most raids won', 'custom/raid_win', '{:,.0f}'), ('Most items enchanted', 'custom/enchant_item', '{:,.0f}'),
    ('Most shulker boxes opened', 'custom/open_shulker_box', '{:,.0f}'), ('Most cake eaten', 'custom/eat_cake_slice', '{:,.0f} slices'),
    ('Most stone mined', 'mined/stone', '{:,.0f}'), ('Most netherrack mined', 'mined/netherrack', '{:,.0f}'),
    ('Most ancient debris mined', 'mined/ancient_debris', '{:,.0f}'), ('Most deepslate diamond ore mined', 'mined/deepslate_diamond_ore', '{:,.0f}'),
    ('Most oak logs chopped', 'mined/oak_log', '{:,.0f}'), ('Most spruce logs chopped', 'mined/spruce_log', '{:,.0f}'),
    ('Most creepers defeated', 'killed/creeper', '{:,.0f}'), ('Most endermen defeated', 'killed/enderman', '{:,.0f}'),
    ('Most withers defeated', 'killed/wither', '{:,.0f}')]]

def get(url, raw=False):
    for n in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'generic-client/1.0'}), timeout=20) as r:
                return r.read() if raw else json.load(r)
        except Exception as e:
            if n == 2: raise
            time.sleep(25 if getattr(e, 'code', 0) == 429 else 3)  # 429: the server takes 120 requests a minute

# ---------- the skin, drawn standing and turned a little ----------
def draw_skin(data, slim):
    skin = Image.open(io.BytesIO(data)).convert('RGBA')
    old, big = skin.height == 32, skin.width // 64
    if big > 1: skin = skin.resize((64, skin.height // big), Image.NEAREST)
    px, S, arm = skin.load(), 24, 3 if slim else 4
    yaw, pitch = math.radians(-28), math.radians(12)
    quads = []
    def box(u, v, w, h, d, cx, top, grow=0, swing=0, mirror=False):
        sx, sy, sz, a = (w + grow) / w, (h + grow) / h, (d + grow) / d, math.radians(swing)
        def at(x, y, z):                       # x right, y up, z to the viewer, from the middle of the box
            x, y, z = x * sx, y * sy - h / 2, z * sz
            y, z = y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)
            x, y = x + cx, y + top - 16
            x, z = x * math.cos(yaw) + z * math.sin(yaw), -x * math.sin(yaw) + z * math.cos(yaw)
            return x, y * math.cos(pitch) - z * math.sin(pitch), y * math.sin(pitch) + z * math.cos(pitch)
        W, H, D = w / 2, h / 2, d / 2
        faces = [(u, v + d, d, h, .72, lambda i, j: (-W, H - j, -D + i)), (u + d, v + d, w, h, 1, lambda i, j: (-W + i, H - j, D)),
                 (u + d + w, v + d, d, h, .8, lambda i, j: (W, H - j, D - i)), (u + 2 * d + w, v + d, w, h, .6, lambda i, j: (W - i, H - j, -D)),
                 (u + d, v, w, d, 1, lambda i, j: (-W + i, H, -D + j)), (u + d + w, v, w, d, .55, lambda i, j: (-W + i, -H, -D + j))]
        for fu, fv, fw, fh, light, f in faces:
            for i in range(fw):
                for j in range(fh):
                    r, g, b, o = px[fu + i, fv + j]
                    if grow and o < 20: continue
                    c = [at(*((-1 if mirror else 1) * p if n == 0 else p for n, p in enumerate(f(i + a_, j + b_)))) for a_, b_ in ((0, 0), (1, 0), (1, 1), (0, 1))]
                    quads.append((sum(p[2] for p in c), [(p[0], p[1]) for p in c], (int(r * light), int(g * light), int(b * light), o if grow else 255)))
    side = 4 + arm / 2
    box(0, 16, 4, 12, 4, -2, 12, swing=14)
    box(0 if old else 16, 16 if old else 48, 4, 12, 4, 2, 12, swing=-14, mirror=old)
    box(16, 16, 8, 12, 4, 0, 24)
    box(40, 16, arm, 12, 4, -side, 24, swing=-14)
    box(40 if old else 32, 16 if old else 48, arm, 12, 4, side, 24, swing=14, mirror=old)
    box(0, 0, 8, 8, 8, 0, 32)
    # very old skins fill the unused hat area with one solid color: that's not a hat
    hat = [px[x, y][3] for x in range(32, 64) for y in range(8, 16)]
    if min(hat) < 20: box(32, 0, 8, 8, 8, 0, 32, 1)
    if not old:
        box(0, 32, 4, 12, 4, -2, 12, .5, 14); box(0, 48, 4, 12, 4, 2, 12, .5, -14); box(16, 32, 8, 12, 4, 0, 24, .5)
        box(40, 32, arm, 12, 4, -side, 24, .5, -14); box(48, 48, arm, 12, 4, side, 24, .5, 14)
    img = Image.new('RGBA', (22 * S, 38 * S)); 
    for _, pts, color in sorted(quads, key=lambda q: q[0]):
        pts = [(11 * S + x * S, 19 * S - y * S) for x, y in pts]
        if color[3] == 255: ImageDraw.Draw(img).polygon(pts, fill=color, outline=color)
        else:
            layer = Image.new('RGBA', img.size); ImageDraw.Draw(layer).polygon(pts, fill=color); img.alpha_composite(layer)
    img = img.crop(img.getbbox())
    face = skin.crop((8, 8, 16, 16)); face.putalpha(255)
    if min(hat) < 20: face.alpha_composite(skin.crop((40, 8, 48, 16)))
    return img.resize((img.width * 480 // img.height, 480), Image.LANCZOS), face.resize((64, 64), Image.NEAREST)

def texture(uuid):
    props = get(f'https://sessionserver.mojang.com/session/minecraft/profile/{uuid.replace("-", "")}')['properties']
    t = json.loads(base64.b64decode(next(p['value'] for p in props if p['name'] == 'textures')))['textures']['SKIN']
    return t['url'].replace('http://', 'https://'), t.get('metadata', {}).get('model') == 'slim'

def main():
    want = sorted({m for p in (ROOT / 'docs').glob('player-*.md') for m in re.findall(r'^\{\{player:(\w+)\}\}', p.read_text(encoding='utf8'), re.M)}, key=str.lower)
    have = json.loads(FILE.read_text(encoding='utf8')) if FILE.exists() else {}
    PICS.mkdir(exist_ok=True)
    east = ZoneInfo('America/New_York')
    colors = {c['name']: c['colors'] for c in json.loads((ROOT / 'data/cosmetics.json').read_text(encoding='utf8'))}
    ids, banned = {}, set()
    try:
        names = {c['id']: c['name'] for c in (lambda a: a if isinstance(a, list) else a['entries'])(get(API + '/cosmetics?from=1&to=500'))}
        for start in range(1, 5001, 500):
            page = get(f'{API}/ids?from={start}&to={start + 499}')
            ids.update({e['name']: e for e in page['entries']})
            if page['to'] >= page['total']: break
        banned = {n for n, e in ids.items() if e.get('status') in ('banned', 'temp-banned')}
    except Exception as e: return print('The server did not answer, so the last numbers stay:', e)
    def record(r):
        label, path, key, show = r
        try: rows = get(f'{API}{path}{"&" if "?" in path else "?"}from=1&to=20')['entries']
        except Exception as e: print('no list', path, e); return None
        rows = [x for x in rows if x['name'] not in banned][:3]
        out = []
        for n, x in enumerate(rows):
            v = x[key] if key else next(v for k, v in x.items() if k not in ('rank', 'name', 'uuid', 'id'))
            out.append((x['name'], n + 1, label, f'{v // 72000:,.0f} hours' if show == 'hours' else f'{v / 100000:,.0f} km' if show == 'km' else show.format(v)))
        return out
    with ThreadPoolExecutor(3) as pool: records = list(pool.map(record, RECORDS))
    def player(name):
        old = have.get(name, {})
        try:
            p, e = get(f'{API}/players/{name}'), ids[name]
            s = get(f'{API}/stats/{name}')['stats']
            own = get(f'{API}/players/{name}/cosmetics').get('owned', {})
            new = {'uuid': p['uuid'], 'id': p['id'], 'joined': f'{datetime.fromtimestamp(e["first_joined"] / 1000, east):%b %d, %Y}'.replace(' 0', ' '),
                   'checked': f'{datetime.now(east):%B %d, %Y}'.replace(' 0', ' '),
                   'api': {k: p.get(k) for k in ('playtime', 'diamonds', 'fishing', 'mining', 'stats')},
                   'more': {'flown': s.get('minecraft:custom', {}).get('minecraft:aviate_one_cm', 0), 'block': top(s, 'mined'), 'mob': top(s, 'killed')},
                   'colors': [[n, colors.get(n, [])] for n in (re.sub(r'(?i)\s+name colou?r$', '', re.sub(r'<[^>]*>', '', names[c])).strip() for c in own.get('name-color', []) if c in names)],
                   'particles': [re.sub(r'\s+Particle( Effect)?$', '', re.sub(r'<[^>]*>', '', names[c])).strip() for c in own.get('particle', []) if c in names],
                   'records': sorted(([n, l, v] for r in records if r for who, n, l, v in r if who == name), key=lambda r: r[0]) if all(records) else old.get('records', [])}
        except Exception as x: print(f'{name}: numbers stay as they were ({x})'); new = dict(old)
        try:
            if 'uuid' in new:
                url, slim = texture(new['uuid'])
                if url != old.get('skin') or not (PICS / f'{slug(name)}.png').exists():
                    body, face = draw_skin(get(url, True), slim)
                    body.save(PICS / f'{slug(name)}.png', optimize=True); face.save(PICS / f'{slug(name)}-head.png', optimize=True)
                new['skin'] = url
        except Exception as x: print(f'{name}: skin stays as it was ({x})'); new['skin'] = old.get('skin')
        return name, new
    with ThreadPoolExecutor(3) as pool: done = dict(pool.map(player, want))
    FILE.write_text(json.dumps({k: v for k, v in done.items() if v}, indent=1, ensure_ascii=False), encoding='utf8', newline='\n')
    print(f'{len(done)} players')

def top(stats, kind):
    s = stats.get(f'minecraft:{kind}', {})
    if not s: return None
    k = max(s, key=s.get)
    return [k.split(':')[1].replace('_', ' ').capitalize(), s[k]]
if __name__ == '__main__': main()
