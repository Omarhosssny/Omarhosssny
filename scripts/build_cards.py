#!/usr/bin/env python3
"""Generate animated SVG cards for Omar's GitHub profile README.

Every number and repo name comes from live GitHub API data captured in
repos.json / user.json / contrib.json. Nothing is invented.
"""
import json, datetime, math, os, html

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE) if os.path.basename(HERE) == 'scripts' else HERE
OUT = os.path.join(BASE, 'assets')
CACHE = os.path.join(BASE, '.cache')
os.makedirs(OUT, exist_ok=True)
os.makedirs(CACHE, exist_ok=True)

LOGIN = 'Omarhosssny'

def fetch(url, path, binary=False):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return path
    import urllib.request
    req = urllib.request.Request(url, headers={'User-Agent': 'profile-cards'})
    data = urllib.request.urlopen(req, timeout=30).read()
    if binary:
        with open(path, 'wb') as f:
            f.write(data)
    else:
        with open(path, 'w', encoding='utf-8') as f:
            f.write(data.decode('utf-8'))
    return path

fetch('https://api.github.com/users/%s' % LOGIN, os.path.join(CACHE, 'user.json'))
fetch('https://api.github.com/users/%s/repos?per_page=100&sort=updated' % LOGIN,
      os.path.join(CACHE, 'repos.json'))
user = json.load(open(os.path.join(CACHE, 'user.json')))
repos = json.load(open(os.path.join(CACHE, 'repos.json')))


def read_contributions(login):
    """Scrape GitHub's own contribution graph: authoritative, no third party."""
    import re
    path = os.path.join(CACHE, 'contributions.html')
    fetch('https://github.com/users/%s/contributions' % login, path)
    h = open(path, encoding='utf-8', errors='ignore').read()
    m = re.search(r'id="js-contribution-activity-description"[^>]*>\s*([\d,]+)\s*contributions', h, re.S)
    total = int(m.group(1).replace(',', '')) if m else 0
    dates = re.findall(r'<td[^>]*data-date="(\d{4}-\d{2}-\d{2})"', h)
    tips = re.findall(r'<tool-tip[^>]*>\s*([^<]*?)\s*</tool-tip>', h)
    counts = []
    for t in tips:
        if t.lower().startswith('no contribution'):
            counts.append(0)
        else:
            mm = re.match(r'([\d,]+)', t)
            counts.append(int(mm.group(1).replace(',', '')) if mm else 0)
    if len(dates) != len(counts):
        raise SystemExit('contribution graph parse mismatch: %d dates / %d counts' % (len(dates), len(counts)))
    return total, list(zip(dates, counts))


TOTAL_YEAR, contrib = read_contributions(LOGIN)

# ---------------------------------------------------------------- real facts
PUBLIC_REPOS = user['public_repos']
AVATAR_ID = user['id']
PORTFOLIO = 'omarhosny-sable.vercel.app'

byd = dict(contrib)
today = datetime.date(2026, 12, 16)
LAST90 = sum(v for k, v in byd.items() if k >= (today - datetime.timedelta(days=89)).isoformat())
ACTIVE_DAYS = sum(1 for d, n in contrib if n > 0)
BEST_DAY = max(n for d, n in contrib)

weeks = []
end = today + datetime.timedelta(days=(6 - today.weekday()))
for i in range(12, -1, -1):
    s = end - datetime.timedelta(days=7 * i + 6)
    e = end - datetime.timedelta(days=7 * i)
    weeks.append(sum(v for k, v in byd.items() if s.isoformat() <= k <= e.isoformat()))

# ---------------------------------------------------------------- styling
MONO = "'JetBrains Mono','SFMono-Regular',ui-monospace,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
BG, CARD, STROKE = '#06070a', '#0b0d11', '#1b1f26'
RED, TXT, MUTED, DIM = '#ff2e2e', '#e9eaec', '#8a8f98', '#4a4f58'
LOOP = 10

def esc(s):
    return html.escape(str(s), quote=True)

def wrap(text, max_chars, max_lines=2):
    words, lines, cur = text.split(), [], ''
    for w in words:
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= max_chars:
            cur += ' ' + w
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1][:max_chars - 1].rstrip() + '…'
    return lines

# ---------------------------------------------------------------- pixel font
FONT5 = {
 'O': ["01110","10001","10001","10001","10001","10001","01110"],
 'M': ["10001","11011","10101","10001","10001","10001","10001"],
 'A': ["01110","10001","10001","11111","10001","10001","10001"],
 'R': ["11110","10001","10001","11110","10100","10010","10001"],
 'H': ["10001","10001","10001","11111","10001","10001","10001"],
 'S': ["01111","10000","10000","01110","00001","00001","11110"],
 'N': ["10001","11001","10101","10011","10001","10001","10001"],
 'Y': ["10001","10001","01010","00100","00100","00100","00100"],
}

def word_cells(word, cell, x0, y0):
    cells = []
    for li, ch in enumerate(word):
        for r, row in enumerate(FONT5[ch]):
            for c, bit in enumerate(row):
                if bit == '1':
                    cells.append((x0 + li * cell * 6 + c * cell + cell / 2,
                                  y0 + r * cell + cell / 2,
                                  li * 5 + c))
    return cells

def word_width(word, cell):
    return len(word) * cell * 6 - cell

# ---------------------------------------------------------------- avatar pixels
from PIL import Image
fetch(user['avatar_url'], os.path.join(CACHE, 'avatar.png'), binary=True)
av = Image.open(os.path.join(CACHE, 'avatar.png')).convert('RGB')
w, h = av.size
s0 = min(w, h)
av = av.crop(((w - s0) // 2, (h - s0) // 2, (w - s0) // 2 + s0, (h - s0) // 2 + s0))
# portrait crop: head, the hand and the phone read best at low resolution
av = av.crop((80, 0, 390, 310))
GRID = 44
small = av.resize((GRID, GRID), Image.LANCZOS)
pix = small.load()
bg_ref = pix[1, 1]

def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def clamp01(v):
    return max(0.0, min(1.0, v))

def ramp3(t, A=(15, 13, 16), B=(168, 44, 34), C=(255, 206, 188)):
    return lerp(A, B, t * 2) if t < 0.5 else lerp(B, C, (t - 0.5) * 2)

# pass 1: split studio background from the figure, collect figure tones
grid_raw = []
figure_lums = []
for r in range(GRID):
    for c in range(GRID):
        rgb = pix[c, r]
        dist = sum((rgb[i] - bg_ref[i]) ** 2 for i in range(3)) ** 0.5
        lum = (0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]) / 255.0
        grid_raw.append((c, r, dist, lum))
        if dist >= 62:
            figure_lums.append(lum)

fs = sorted(figure_lums)
lo, hi = fs[int(len(fs) * 0.05)], fs[int(len(fs) * 0.95)]

def pixel_color(dist, lum):
    if dist < 62:                       # flat studio backdrop: dim, keeps the silhouette dark
        return lerp((30, 12, 14), (58, 21, 23), clamp01((lum - 0.18) / 0.18))
    t = clamp01((lum - lo) / max(0.001, hi - lo))
    t = clamp01(0.5 + (t - 0.5) * 1.10) ** 0.90
    return ramp3(t)

PIXELS = [(c, r, '#%02x%02x%02x' % pixel_color(dist, lum)) for (c, r, dist, lum) in grid_raw]

# ---------------------------------------------------------------- keyframes
def kf_pop(p, idx, start, dur=3.0, scale=1.0):
    b, c = start + dur * 0.35, start + dur
    return (f"@keyframes {p}k{idx}{{0%{{opacity:0;transform:scale(0)}}"
            f"{start:.2f}%{{opacity:0;transform:scale(0)}}"
            f"{b:.2f}%{{opacity:1;transform:scale({1+0.18*scale:.2f})}}"
            f"{c:.2f}%{{opacity:1;transform:scale(1)}}100%{{opacity:1;transform:scale(1)}}}}")

def kf_rise(p, idx, start, dur=3.0, dy=14):
    c = start + dur
    return (f"@keyframes {p}k{idx}{{0%{{opacity:0;transform:translateY({dy}px)}}"
            f"{start:.2f}%{{opacity:0;transform:translateY({dy}px)}}"
            f"{c:.2f}%{{opacity:1;transform:translateY(0px)}}"
            f"100%{{opacity:1;transform:translateY(0px)}}}}")

def kf_draw(p, idx, start, dur=6.0, length=1000):
    c = start + dur
    return (f"@keyframes {p}k{idx}{{0%{{stroke-dashoffset:{length}}}"
            f"{start:.2f}%{{stroke-dashoffset:{length}}}"
            f"{c:.2f}%{{stroke-dashoffset:0}}100%{{stroke-dashoffset:0}}}}")

def kf_bars(p, idx, start, dur=4.0, h_to=10):
    c = start + dur
    return (f"@keyframes {p}k{idx}{{0%{{height:0px}}"
            f"{start:.2f}%{{height:0px}}{c:.2f}%{{height:{h_to}px}}"
            f"100%{{height:{h_to}px}}}}")

def kf_roll(p, idx, start, dur=5.0, dist=0):
    c = start + dur
    return (f"@keyframes {p}k{idx}{{0%{{transform:translateY(0px)}}"
            f"{start:.2f}%{{transform:translateY(0px)}}"
            f"{c:.2f}%{{transform:translateY(-{dist}px)}}"
            f"100%{{transform:translateY(-{dist}px)}}}}")

def kf_scan(p, idx, start, dur=6.0, x0=0, x1=600):
    a, c = start, start + dur
    return (f"@keyframes {p}k{idx}{{0%{{opacity:0;transform:translateX({x0}px)}}"
            f"{a:.2f}%{{opacity:0;transform:translateX({x0}px)}}"
            f"{a+1:.2f}%{{opacity:.85}}"
            f"{c:.2f}%{{opacity:.85;transform:translateX({x1}px)}}"
            f"{c+1.6:.2f}%{{opacity:0;transform:translateX({x1}px)}}"
            f"100%{{opacity:0;transform:translateX({x1}px)}}}}")

FADE = "@keyframes {p}fade{{0%{{opacity:1}}96%{{opacity:1}}100%{{opacity:0}}"

def svg_open(w, h, p, extra_css=''):
    style = ('text{font-kerning:normal}'
             '.' + p + 'cell{transform-box:fill-box;transform-origin:center;animation-duration:'
             + str(LOOP) + 's;animation-iteration-count:infinite;'
             'animation-timing-function:cubic-bezier(.2,.8,.2,1)}'
             '.' + p + 'fade{animation:' + p + 'fade ' + str(LOOP) + 's linear infinite}'
             + extra_css)
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="' + str(w) + '" height="' + str(h) +
            '" viewBox="0 0 ' + str(w) + ' ' + str(h) + '" role="img"><style>' + style + '</style>')

def bg_defs(p, w, h):
    return (f'<defs>'
            f'<pattern id="{p}dots" width="22" height="22" patternUnits="userSpaceOnUse">'
            f'<circle cx="1.4" cy="1.4" r="1.1" fill="#ffffff" opacity="0.05"/></pattern>'
            f'<radialGradient id="{p}vig" cx="42%" cy="38%" r="78%">'
            f'<stop offset="0%" stop-color="#141821" stop-opacity="0.9"/>'
            f'<stop offset="100%" stop-color="#06070a" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="{p}redline" x1="0" y1="0" x2="1" y2="0">'
            f'<stop offset="0%" stop-color="{RED}" stop-opacity="0"/>'
            f'<stop offset="50%" stop-color="{RED}" stop-opacity="1"/>'
            f'<stop offset="100%" stop-color="{RED}" stop-opacity="0"/></linearGradient>'
            f'<linearGradient id="{p}bar" x1="0" y1="1" x2="0" y2="0">'
            f'<stop offset="0%" stop-color="#7e1518"/><stop offset="100%" stop-color="{RED}"/></linearGradient>'
            f'</defs>'
            f'<rect width="{w}" height="{h}" rx="18" fill="{BG}"/>'
            f'<rect width="{w}" height="{h}" rx="18" fill="url(#{p}dots)"/>'
            f'<rect width="{w}" height="{h}" rx="18" fill="url(#{p}vig)"/>')

def brackets(x, y, w, h, size=16, color=RED, sw=2, opacity=0.9):
    o = []
    for (bx, by, dx, dy) in [(x, y, 1, 1), (x + w, y, -1, 1), (x, y + h, 1, -1), (x + w, y + h, -1, -1)]:
        o.append(f'<path d="M{bx + dx*size} {by} L{bx} {by} L{bx} {by + dy*size}" '
                 f'fill="none" stroke="{color}" stroke-width="{sw}" opacity="{opacity}"/>')
    return ''.join(o)

def card_frame(p, W, H, per, idx=1):
    return (f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="16" fill="{CARD}" '
            f'stroke="{STROKE}" stroke-width="2" stroke-dasharray="{per:.0f}" '
            f'style="animation:{p}k{idx} {LOOP}s linear infinite"/>')

def header(p, W, num, title, right, idx=3):
    return (f'<g style="animation:{p}k{idx} {LOOP}s ease-out infinite">'
            f'<text x="48" y="44" fill="{RED}" font-family="{MONO}" font-size="13" letter-spacing="3.2">{num} / {title}</text>'
            f'<text x="{W-48}" y="44" text-anchor="end" fill="{DIM}" font-family="{MONO}" font-size="12" '
            f'letter-spacing="2.4">{right}</text></g>')

# ================================================================ HERO
def build_hero():
    p = 'hero_'
    W, H = 1200, 560
    css = [FADE.format(p=p) + '}']
    body = []
    CELL = 20
    x0, y0 = 66, 128
    y_line2 = y0 + CELL * 7 + 28
    for word, color in (('OMAR', '#f4f2ef'), ('HOSNY', RED)):
        cells = word_cells(word, CELL, x0, y0 if word == 'OMAR' else y_line2)
        cols = {}
        for (cx, cy, col) in cells:
            cols.setdefault(col, []).append((cx, cy))
        for col, items in cols.items():
            css.append(kf_pop(p, col, 1.0 + col * 0.10, dur=2.2, scale=0.6))
            css.append(f'.{p}n{col}{{animation-name:{p}k{col}}}')
            for (cx, cy) in items:
                body.append(f'<rect class="{p}cell {p}n{col}" x="{cx-CELL/2+0.5:.1f}" y="{cy-CELL/2+0.5:.1f}" '
                            f'width="{CELL-1.5:.1f}" height="{CELL-1.5:.1f}" rx="1.5" fill="{color}"/>')
    css.append(kf_scan(p, 900, 12, 9.0, x0 - 30, x0 + word_width('HOSNY', CELL) + 30))
    body.append(f'<rect x="0" y="{y0-24}" width="3" height="{y_line2+CELL*7-y0+48}" fill="url(#{p}redline)" '
                f'opacity="0" style="animation:{p}k900 {LOOP}s linear infinite"/>')
    css.append(kf_rise(p, 901, 0.4, 2.0, 10))
    body.append(f'<text x="{x0}" y="88" fill="{RED}" font-family="{MONO}" font-size="13" letter-spacing="3.4" '
                f'style="animation:{p}k901 {LOOP}s ease-out infinite">// PROFILE.BUILD</text>')
    # subtitle row
    css.append(kf_rise(p, 902, 40, 3.0, 12))
    body.append(f'<g style="animation:{p}k902 {LOOP}s ease-out infinite">'
                f'<rect x="{x0}" y="470" width="4" height="34" fill="{RED}"/>'
                f'<text x="{x0+18}" y="484" fill="{TXT}" font-family="{MONO}" font-size="14" letter-spacing="2.4">'
                f'CYBER SECURITY STUDENT</text>'
                f'<text x="{x0+18}" y="504" fill="{MUTED}" font-family="{MONO}" font-size="14" letter-spacing="2.4">'
                f'FULL-STACK DEVELOPER</text></g>')
    css.append(kf_rise(p, 903, 44, 3.0, 12))
    body.append(f'<g style="animation:{p}k903 {LOOP}s ease-out infinite">'
                f'<text x="{x0+372}" y="484" fill="{DIM}" font-family="{MONO}" font-size="12.5" letter-spacing="2.2">'
                f'SPHINX UNIVERSITY</text>'
                f'<text x="{x0+372}" y="504" fill="{DIM}" font-family="{MONO}" font-size="12.5" letter-spacing="2.2">'
                f'FACULTY OF COMPUTERS &amp; AI</text></g>')
    # avatar
    ax, ay, cell = 740, 68, 9.0
    size = GRID * cell
    css.append(kf_draw(p, 910, 0.8, 7.0, length=4 * size + 40))
    body.append(f'<rect x="{ax-9}" y="{ay-9}" width="{size+18}" height="{size+18}" fill="none" '
                f'stroke="{STROKE}" stroke-width="1.4" stroke-dasharray="{4*size+40}" '
                f'style="animation:{p}k910 {LOOP}s linear infinite"/>')
    buckets = {}
    for (c, r, color) in PIXELS:
        buckets.setdefault((c * 7 + r * 11) % 26, []).append((c, r, color))
    for bidx, items in buckets.items():
        css.append(kf_pop(p, 1000 + bidx, 2.2 + bidx * 0.32, dur=1.6, scale=0.4))
        css.append(f'.{p}a{bidx}{{animation-name:{p}k{1000+bidx}}}')
        for (c, r, color) in items:
            body.append(f'<rect class="{p}cell {p}a{bidx}" x="{ax + c*cell:.1f}" y="{ay + r*cell:.1f}" '
                        f'width="{cell-0.7:.1f}" height="{cell-0.7:.1f}" fill="{color}"/>')
    body.append(brackets(ax - 17, ay - 17, size + 34, size + 34, size=18, color=RED, sw=2, opacity=0.85))
    css.append(kf_rise(p, 911, 42, 3.0, 8))
    body.append(f'<text x="{ax}" y="{ay+size+34}" fill="{DIM}" font-family="{MONO}" font-size="11.5" '
                f'letter-spacing="2" style="animation:{p}k911 {LOOP}s ease-out infinite">IDENT // {AVATAR_ID}</text>')
    # footer
    body.append(f'<rect x="66" y="{H-44}" width="1068" height="1" fill="{STROKE}"/>')
    css.append(kf_rise(p, 912, 46, 3.0, 8))
    body.append(f'<text x="66" y="{H-20}" fill="{DIM}" font-family="{MONO}" font-size="11.5" letter-spacing="2.4" '
                f'style="animation:{p}k912 {LOOP}s ease-out infinite">github.com/{LOGIN}</text>')
    body.append(f'<circle cx="1052" cy="{H-24}" r="3" fill="{RED}"/>')
    body.append(f'<text x="1040" y="{H-20}" text-anchor="end" fill="{DIM}" font-family="{MONO}" font-size="11.5" '
                f'letter-spacing="2.4" style="animation:{p}k912 {LOOP}s ease-out infinite">DATA FROM GITHUB API</text>')
    return (svg_open(W, H, p, ''.join(css)) + bg_defs(p, W, H) +
            f'<g class="{p}fade">' + ''.join(body) + '</g></svg>')

# ================================================================ ABOUT
def build_about():
    p = 'about_'
    W, H = 1200, 286
    css = [FADE.format(p=p) + '}']
    body = []
    per = 2 * (W + H) - 8 * 16 + 2 * math.pi * 16
    css.append(kf_draw(p, 1, 0.5, 7.0, length=per))
    body.append(card_frame(p, W, H, per))
    css.append(kf_draw(p, 2, 2.0, 6.0, length=W - 140))
    body.append(f'<line x1="48" y1="64" x2="{W-48}" y2="64" stroke="{RED}" stroke-width="1.6" opacity="0.5" '
                f'stroke-dasharray="{W-140}" style="animation:{p}k2 {LOOP}s linear infinite"/>')
    css.append(kf_rise(p, 3, 1.5, 2.4, 8))
    body.append(header(p, W, '01', 'ABOUT', 'PROFILE.MD'))
    lines = [
        ('Cyber Security student', ' at the Faculty of Computers &amp; AI, Sphinx University.'),
        ('Full-stack developer', ' — client websites, POS systems, dashboards.'),
        ('Open to', ' remote roles and freelance work.'),
    ]
    y = 118
    for i, (a, b) in enumerate(lines):
        css.append(kf_rise(p, 10 + i, 8 + i * 5, 3.0, 16))
        body.append(f'<g style="animation:{p}k{10+i} {LOOP}s ease-out infinite">'
                    f'<rect x="48" y="{y-15}" width="3" height="19" fill="{RED}"/>'
                    f'<text x="66" y="{y}" font-family="{SANS}" font-size="19">'
                    f'<tspan fill="{TXT}" font-weight="700">{a}</tspan><tspan fill="{MUTED}">{b}</tspan></text></g>')
        y += 46
    css.append(kf_rise(p, 20, 20, 3.0, 12))
    body.append(f'<g style="animation:{p}k20 {LOOP}s ease-out infinite">'
                f'<rect x="836" y="96" width="316" height="168" rx="10" fill="#080a0d" stroke="{STROKE}"/>'
                f'<text x="860" y="128" fill="{DIM}" font-family="{MONO}" font-size="11" letter-spacing="2.2">PORTFOLIO</text>'
                f'<text x="860" y="152" fill="{TXT}" font-family="{MONO}" font-size="14">{PORTFOLIO}</text>'
                f'<text x="860" y="190" fill="{DIM}" font-family="{MONO}" font-size="11" letter-spacing="2.2">FOCUS</text>'
                f'<text x="860" y="214" fill="{MUTED}" font-family="{MONO}" font-size="13">web · security · ai video</text>'
                f'<circle cx="1128" cy="124" r="3.5" fill="{RED}"/></g>')
    return (svg_open(W, H, p, ''.join(css)) + bg_defs(p, W, H) +
            f'<g class="{p}fade">' + ''.join(body) + '</g></svg>')

# ================================================================ STACK
# only technologies with a real file behind them in the public repos (see PLAN.md)
_icons_path = os.path.join(HERE, 'icons.json')
if not os.path.exists(_icons_path):
    _icons_path = os.path.join(BASE, 'icons.json')
ICONS = json.load(open(_icons_path))
STACK = ['JavaScript', 'TypeScript', 'React', 'Node.js', 'Express',
         'MongoDB', 'PostgreSQL', 'Tailwind CSS', 'Python', 'PHP']

def build_stack():
    p = 'stack_'
    W, H = 1200, 288
    css = [FADE.format(p=p) + '}']
    body = []
    per = 2 * (W + H) - 8 * 16 + 2 * math.pi * 16
    css.append(kf_draw(p, 1, 0.5, 7.0, length=per))
    body.append(card_frame(p, W, H, per))
    css.append(kf_rise(p, 3, 1.5, 2.4, 8))
    body.append(header(p, W, '02', 'STACK', 'FROM THE REPOS, NOT A LIST'))
    box, slot, gap = 78.0, 200.0, 18.0
    x_start, y_start = 64, 70
    row_gap = 30
    target = 62.0
    for i, name in enumerate(STACK):
        row, col = divmod(i, 5)
        sx = x_start + col * (slot + gap) + (slot - box) / 2
        sy = y_start + row * (box + row_gap)
        icon = ICONS[name]
        bb = icon['bbox']
        # normalise on visual mass, then cap the tallest side so nothing towers
        s = target / math.sqrt(bb['w'] * bb['h'])
        s = min(s, 82.0 / max(bb['w'], bb['h']))
        tx = sx + box / 2 - (bb['x'] + bb['w'] / 2) * s
        ty = sy + box / 2 - (bb['y'] + bb['h'] / 2) * s
        a = 3.0 + i * 1.7
        css.append(
            f"@keyframes {p}k{100+i}{{0%{{opacity:0;transform:scale(.72);fill:{RED}}}"
            f"{a:.2f}%{{opacity:0;transform:scale(.72);fill:{RED}}}"
            f"{a+0.9:.2f}%{{opacity:1;transform:scale(1.07);fill:#ffffff}}"
            f"{a+2.4:.2f}%{{opacity:1;transform:scale(1);fill:{RED}}}"
            f"100%{{opacity:1;transform:scale(1);fill:{RED}}}}}")
        css.append(f'.{p}l{i}{{animation-name:{p}k{100+i}}}')
        body.append(f'<g transform="translate({tx:.2f} {ty:.2f}) scale({s:.4f})">'
                    f'<path class="{p}cell {p}l{i}" d="{icon["d"]}"/></g>')
    css.append(kf_draw(p, 20, 6.0, 8.0, length=W - 128))
    body.append(f'<line x1="64" y1="{H-26}" x2="{W-64}" y2="{H-26}" stroke="{RED}" stroke-width="1.4" '
                f'opacity="0.35" stroke-dasharray="{W-128}" style="animation:{p}k20 {LOOP}s linear infinite"/>')
    return (svg_open(W, H, p, ''.join(css)) + bg_defs(p, W, H) +
            f'<g class="{p}fade">' + ''.join(body) + '</g></svg>')

# ================================================================ ACTIVITY
def build_activity():
    p = 'act_'
    W, H = 1200, 348
    css = [FADE.format(p=p) + '}']
    body = []
    per = 2 * (W + H) - 8 * 16 + 2 * math.pi * 16
    css.append(kf_draw(p, 1, 0.5, 7.0, length=per))
    body.append(card_frame(p, W, H, per))
    css.append(kf_rise(p, 3, 1.5, 2.4, 8))
    body.append(header(p, W, '03', 'ACTIVITY', 'FROM GITHUB API'))
    # rolling big number
    digits = str(TOTAL_YEAR)
    lh, fs = 60, 56
    x = 48
    for i, ch in enumerate(digits):
        d = int(ch)
        seq = [(d + 1 + k) % 10 for k in range(10)]
        cid = f'{p}clip{i}'
        css.append(kf_roll(p, 200 + i, 3 + i * 1.2, 6.0, dist=9 * lh))
        body.append(f'<defs><clipPath id="{cid}"><rect x="{x-6}" y="86" width="46" height="{lh}"/></clipPath></defs>'
                    f'<g clip-path="url(#{cid})"><g style="animation:{p}k{200+i} {LOOP}s steps(9,end) infinite">')
        for k, dd in enumerate(seq):
            body.append(f'<text x="{x}" y="{86+42+k*lh}" fill="{TXT}" font-family="{MONO}" '
                        f'font-size="{fs}" font-weight="700">{dd}</text>')
        body.append('</g></g>')
        x += 42
    css.append(kf_rise(p, 210, 11, 3.0, 8))
    body.append(f'<text x="48" y="186" fill="{MUTED}" font-family="{MONO}" font-size="12.5" letter-spacing="2.2" '
                f'style="animation:{p}k210 {LOOP}s ease-out infinite">CONTRIBUTIONS · LAST 12 MONTHS</text>')
    stats = [(str(PUBLIC_REPOS), 'PUBLIC REPOS'), (str(LAST90), 'CONTRIB · 90D'),
             (str(ACTIVE_DAYS), 'ACTIVE DAYS'), (str(BEST_DAY), 'BEST DAY')]
    for i, (val, lab) in enumerate(stats):
        x = 48 + i * 118
        css.append(kf_rise(p, 220 + i, 15 + i * 2, 3.0, 12))
        body.append(f'<g style="animation:{p}k{220+i} {LOOP}s ease-out infinite">'
                    f'<text x="{x}" y="248" fill="{TXT}" font-family="{MONO}" font-size="22" font-weight="700">{val}</text>'
                    f'<text x="{x}" y="270" fill="{DIM}" font-family="{MONO}" font-size="10.5" '
                    f'letter-spacing="1.6">{lab}</text></g>')
    # weekly bars
    bx, by, bw, gap, maxh = 532, 300, 40, 9, 186
    mx = max(weeks) or 1
    body.append(f'<line x1="{bx-16}" y1="{by}" x2="{W-48}" y2="{by}" stroke="{STROKE}" stroke-width="1.4"/>')
    for i, v in enumerate(weeks):
        hgt = max(3, round(v / mx * maxh))
        fill = f'url(#{p}bar)' if v else '#241518'
        css.append(kf_bars(p, 300 + i, 8 + i * 2.4, 4.0, h_to=hgt))
        body.append(f'<rect x="{bx + i*(bw+gap)}" y="{by-hgt}" width="{bw}" height="{hgt}" rx="2" '
                    f'fill="{fill}" style="animation:{p}k{300+i} {LOOP}s cubic-bezier(.2,.9,.2,1) infinite"/>')
    css.append(kf_rise(p, 320, 34, 3.0, 8))
    body.append(f'<text x="{bx-16}" y="{by+26}" fill="{DIM}" font-family="{MONO}" font-size="11.5" '
                f'letter-spacing="2" style="animation:{p}k320 {LOOP}s ease-out infinite">13 WEEKS</text>')
    body.append(f'<text x="{W-48}" y="{by+26}" text-anchor="end" fill="{DIM}" font-family="{MONO}" '
                f'font-size="11.5" letter-spacing="2" style="animation:{p}k320 {LOOP}s ease-out infinite">'
                f'PEAK WEEK {mx}</text>')
    return (svg_open(W, H, p, ''.join(css)) + bg_defs(p, W, H) +
            f'<g class="{p}fade">' + ''.join(body) + '</g></svg>')

# ================================================================ PROJECTS
PROJECTS = [
    ('gardens-landscaping-site', 'TypeScript', 'Rawae Aljamal — landscaping website, Arabic, Madinah'),
    ('online-training-platform', 'JavaScript', 'Full-stack sports training platform — React + Express'),
    ('TrafficSmart', 'JavaScript', 'Smart traffic multi-agent simulation'),
    ('crm-web-app', 'TypeScript', 'CRM web app — React + Express + Drizzle'),
    ('myPro', 'HTML', 'Personal portfolio — live on Vercel'),
    ('phoenix-platform', 'JavaScript', 'Node.js backend with SQLite'),
]
LANG_COLOR = {'TypeScript': '#3178c6', 'JavaScript': '#f1e05a', 'HTML': '#e34c26',
              'Python': '#3572A5', 'CSS': '#563d7c', 'PHP': '#4F5D95'}

def build_projects():
    p = 'proj_'
    W, H = 1200, 452
    css = [FADE.format(p=p) + '}']
    body = []
    cw, ch, gx, gy = 368, 172, 24, 24
    x_start, y_start = 24, 78
    for i, (name, lang, desc) in enumerate(PROJECTS):
        row, col = divmod(i, 3)
        x = x_start + col * (cw + gx)
        y = y_start + row * (ch + gy)
        per = 2 * (cw + ch) - 8 * 10 + 2 * math.pi * 10
        css.append(kf_draw(p, i, 3 + i * 3.2, 5.0, length=per))
        body.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="10" fill="#0e1116" '
                    f'stroke="{STROKE}" stroke-width="1.6" stroke-dasharray="{per:.0f}" '
                    f'style="animation:{p}k{i} {LOOP}s linear infinite"/>')
        css.append(kf_rise(p, 100 + i, 5.5 + i * 3.2, 3.2, 10))
        ls = wrap(desc, 40, 2)
        desc_svg = ''.join(f'<text x="{x+22}" y="{y+112+k*19}" fill="{MUTED}" font-family="{SANS}" '
                           f'font-size="13.5">{esc(t)}</text>' for k, t in enumerate(ls))
        body.append(f'<g style="animation:{p}k{100+i} {LOOP}s ease-out infinite">'
                    f'<text x="{x+22}" y="{y+36}" fill="{DIM}" font-family="{MONO}" font-size="11" '
                    f'letter-spacing="2.4">{i+1:02d}</text>'
                    f'<circle cx="{x+cw-26}" cy="{y+32}" r="4" fill="{LANG_COLOR.get(lang, MUTED)}"/>'
                    f'<text x="{x+cw-38}" y="{y+36}" text-anchor="end" fill="{DIM}" font-family="{MONO}" '
                    f'font-size="11.5">{lang}</text>'
                    f'<text x="{x+22}" y="{y+68}" fill="{TXT}" font-family="{MONO}" font-size="16" '
                    f'font-weight="700">{esc(name)}</text>'
                    f'<rect x="{x+22}" y="{y+82}" width="{cw-44}" height="1" fill="{STROKE}"/>'
                    f'{desc_svg}'
                    f'<text x="{x+22}" y="{y+ch-16}" fill="{RED}" font-family="{MONO}" font-size="11" '
                    f'letter-spacing="2">VIEW REPO →</text></g>')
    css.append(kf_rise(p, 200, 1.5, 2.4, 8))
    body.append(f'<text x="24" y="44" fill="{RED}" font-family="{MONO}" font-size="13" letter-spacing="3.2" '
                f'style="animation:{p}k200 {LOOP}s ease-out infinite">04 / PROJECTS</text>')
    body.append(f'<text x="{W-24}" y="44" text-anchor="end" fill="{DIM}" font-family="{MONO}" '
                f'font-size="12" letter-spacing="2.4" style="animation:{p}k200 {LOOP}s ease-out infinite">'
                f'PUBLIC REPOSITORIES</text>')
    return (svg_open(W, H, p, ''.join(css)) + bg_defs(p, W, H) +
            f'<g class="{p}fade">' + ''.join(body) + '</g></svg>')

# ================================================================ write
files = {
    'hero.svg': build_hero(),
    'about.svg': build_about(),
    'stack.svg': build_stack(),
    'activity.svg': build_activity(),
    'projects.svg': build_projects(),
}
total = 0
for name, content in files.items():
    with open(os.path.join(OUT, name), 'w', encoding='utf-8') as f:
        f.write(content)
    total += len(content)
    print(f'{name:16} {len(content)/1024:6.1f} KB')
print(f'total {total/1024:.0f} KB')
print('facts:', TOTAL_YEAR, PUBLIC_REPOS, LAST90, ACTIVE_DAYS, BEST_DAY, 'weeks', weeks, 'peak', max(weeks))
