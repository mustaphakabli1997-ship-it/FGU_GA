"""Builds every SIRIN’S HEAVEN logo as SVG (text converted to outlines). Usage: python3 logo.py <fontsource dir> <out dir>"""
import sys, math, io
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
FD, OUT = sys.argv[1], sys.argv[2]
ROSE, BLUSH, SAGE, PLUM, GOLD, WHITE = '#D982A8', '#F6E5EC', '#A8B99A', '#542B45', '#D8C2A6', '#FFFFFF'
NAME, TAG = 'SIRIN\u2019S HEAVEN', 'hand made'

class Font:
    def __init__(s, w, st='normal'):
        t = TTFont(f'{FD}/cormorant-garamond/files/cormorant-garamond-latin-{w}-{st}.woff2'); t.flavor = None
        b = io.BytesIO(); t.save(b); s.t = TTFont(io.BytesIO(b.getvalue())); s.gs = s.t.getGlyphSet()
        s.f = hb.Font(hb.Face(b.getvalue())); s.u = s.t['head'].unitsPerEm
    def glyphs(s, text, size, track):
        b = hb.Buffer(); b.add_str(text); b.guess_segment_properties(); hb.shape(s.f, b, {'kern': True, 'liga': False})
        k = size / s.u; x = 0; out = []
        for i, p in zip(b.glyph_infos, b.glyph_positions):
            out.append((s.t.getGlyphName(i.codepoint), x, p.x_advance * k)); x += p.x_advance * k + track * size
        return out, x - track * size
    def draw(s, name, m):
        p = SVGPathPen(s.gs, lambda v: f'{v:.2f}'.rstrip('0').rstrip('.')); s.gs[name].draw(TransformPen(p, m)); return p.getCommands()
    def line(s, text, size, track, cx, y, anchor='m'):
        g, w = s.glyphs(text, size, track); k = size / s.u; x0 = cx - w / 2 if anchor == 'm' else cx
        return ''.join(s.draw(n, (k, 0, 0, -k, x0 + x, y)) for n, x, _ in g), w
    def arc(s, text, size, track, cx, cy, r, bottom=False):
        g, w = s.glyphs(text, size, track); k = size / s.u; d = ''
        for n, x, a in g:
            t = (x + a / 2 - w / 2) / r
            if bottom: t = -t
            px, py = (cx + r * math.sin(t), cy - r * math.cos(t)) if not bottom else (cx - r * math.sin(t), cy + r * math.cos(t))
            if bottom: c, q = math.cos(t), math.sin(t)
            else: c, q = math.cos(t), math.sin(t)
            d += s.draw(n, (k * c, k * q, k * q, -k * c, px - a / 2 * c, py - a / 2 * q))
        return d
SB, IT = Font(600), Font(500, 'italic')

class Art:
    """shapes in paint order: (path, transform, fill, kind)"""
    def __init__(s): s.a = []
    def add(s, d, tr, fill, kind='shape'): s.a.append((d, tr, fill, kind))
    def petal(s, ang, L, W, fill, x=0, y=0, veins=True):
        d = f'M0 0C{-W*.5} {-L*.18} {-W*.78} {-L*.82} {-W*.3} {-L*.97}C{-W*.12} {-L*1.03} {-W*.06} {-L*.94} 0 {-L*.93}C{W*.06} {-L*.94} {W*.12} {-L*1.03} {W*.3} {-L*.97}C{W*.78} {-L*.82} {W*.5} {-L*.18} 0 0Z'
        t = f'translate({x} {y}) rotate({ang})'; s.add(d, t, fill)
        if veins: s.add(f'M{-W*.2} {-L*.86}Q{-W*.22} {-L*.72} {-W*.16} {-L*.6}M{W*.05} {-L*.84}Q{W*.06} {-L*.72} {W*.03} {-L*.62}M{W*.27} {-L*.86}Q{W*.27} {-L*.76} {W*.2} {-L*.66}', t, None, 'line')
    def leaf(s, ang, L, W, fill, x=0, y=0):
        t = f'translate({x} {y}) rotate({ang})'
        s.add(f'M0 0C{-W*.7} {-L*.3} {-W*.55} {-L*.72} 0 {-L}C{W*.55} {-L*.72} {W*.7} {-L*.3} 0 0Z', t, fill)
        s.add(f'M0 0V{-L*.86}' + ''.join(f'M0 {-L*q}L{-W*.26} {-L*(q+.12)}M0 {-L*q}L{W*.26} {-L*(q+.12)}' for q in (.3, .45, .6)), t, None, 'line')
    def aloe(s, side, x, y, dx, dy, w):
        """long tapering toothed leaf sweeping sideways"""
        P = [(0, 0), (dx*.4, dy*.1-14), (dx*.75, dy*.75-10), (dx, dy)]
        def B(t): return [sum(c*p[i] for c, p in zip(((1-t)**3, 3*t*(1-t)**2, 3*t*t*(1-t), t**3), P)) for i in (0, 1)]
        up, lo = [], []
        for i in range(0, 25):
            t = i/24; (a, b), (c, d) = B(t), B(min(1, t+.01)) if t < 1 else B(1); 
            if t == 1: a, b = B(.99)
            n = math.hypot(c-a, d-b) or 1; nx, ny = (d-b)/n, -(c-a)/n; h = w/2*(1-t)**.75 + .1
            tooth = 2.2*(1-t) if i % 3 == 1 else 0; X, Y = B(t)
            up.append((X+nx*(h+tooth), Y+ny*(h+tooth))); lo.append((X-nx*(h+tooth), Y-ny*(h+tooth)))
        pts = up + lo[::-1]
        t = f'translate({x} {y}) scale({side} 1)'
        s.add('M' + 'L'.join(f'{a:.2f} {b:.2f}' for a, b in pts) + 'Z', t, SAGE)
        s.add('M' + 'L'.join('%.2f %.2f' % tuple(B(i/12)) for i in range(1, 11)), t, None, 'line')
    def sprig(s, ang, L, x=0, y=0, bud=ROSE):
        t = f'translate({x} {y}) rotate({ang})'; s.add(f'M0 0Q{L*.08} {-L*.5} 0 {-L}', t, None, 'stem')
        for i, q in enumerate((.5, .62, .74, .86)):
            for m in (-1, 1):
                x1, y1 = m*L*.13*(1.25-q)*1.6, -L*(q+.09); bx = L*.08*2*q*(1-q)
                s.add(f'M{bx} {-L*q}L{x1+bx} {y1}', t, None, 'stem')
                s.add(f'M{x1+bx-2.3} {y1}a2.3 2.9 0 1 0 4.6 0a2.3 2.9 0 1 0 -4.6 0Z', t, bud if (i+(m > 0)) % 2 else GOLD)
        s.add(f'M-2.3 {-L}a2.3 2.9 0 1 0 4.6 0a2.3 2.9 0 1 0 -4.6 0Z', t, bud)
    def peony(s, x=0, y=0, simple=False):
        v = not simple
        for a in (-73, 73, -50, 50, -25, 25, 0): s.petal(a, 60, 46, ROSE, x, y, v)
        if v:
            for a in (-44, 44, -15, 15): s.petal(a, 50, 38, BLUSH, x, y)
        for a in (-24, 24, 0): s.petal(a, 41, 33, ROSE, x, y, v)
        for a in (-56, 56): s.petal(a, 42, 44, BLUSH, x, y+2, v)
        for a in (-30, 30): s.petal(a, 32, 38, BLUSH if simple else ROSE, x, y+4, v)
        s.petal(0, 25, 34, ROSE if simple else BLUSH, x, y+5, v)
    def svg(s, line=PLUM, sw=.9):
        o = ''
        for d, t, f, k in s.a:
            if k == 'shape': o += f'<path d="{d}" transform="{t}" fill="{f}" stroke="{line}" stroke-width="{sw}" stroke-linejoin="round"/>'
            else: o += f'<path d="{d}" transform="{t}" fill="none" stroke="{line if k == "line" else SAGE}" stroke-width="{sw*.75 if k == "line" else sw*1.2}" stroke-linecap="round"/>'
        return o
    def mono(s, color, mid, box, sw=1.3):
        o = ''
        for d, t, f, k in s.a:
            if k == 'shape': o += f'<path d="{d}" transform="{t}" fill="#fff" stroke="#000" stroke-width="{sw}"/>'
            else: o += f'<path d="{d}" transform="{t}" fill="none" stroke="{"#000" if k == "line" else "#fff"}" stroke-width="{sw*.8}"/>'
        x, y, w, h = box
        return f'<mask id="{mid}" maskUnits="userSpaceOnUse" x="{x}" y="{y}" width="{w}" height="{h}">{o}</mask><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}" mask="url(#{mid})"/>'

def bouquet():
    a = Art()
    for m in (-1, 1):
        a.sprig(m*50, 104, m*8, -6); a.sprig(m*68, 112, m*8, -4, GOLD)
        a.leaf(m*36, 88, 30, SAGE); a.leaf(m*60, 92, 30, SAGE)
        a.aloe(m, m*18, -8, 128, -26, 15); a.aloe(m, m*18, -2, 104, 2, 13)
    a.peony(); return a
def small():
    a = Art()
    for m in (-1, 1): a.leaf(m*66, 84, 30, SAGE); a.leaf(m*98, 74, 26, SAGE)
    a.peony(); return a
def icon():
    a = Art()
    for m in (-1, 1): a.leaf(m*100, 72, 30, SAGE)
    a.a = [q for q in a.a if q[3] == 'shape']; a.peony(simple=True); return a

n = [0]
def art(a, mode, box):
    if mode in ('color', 'dark'): return a.svg()
    n[0] += 1; return a.mono({'plum': PLUM, 'white': WHITE}[mode], f'm{n[0]}', box)
INK = dict(color=PLUM, dark=WHITE, plum=PLUM, white=WHITE)
LINE = dict(color=GOLD, dark=GOLD, plum=PLUM, white=WHITE)
def save(name, vb, body):
    x, y, w, h = vb
    open(f'{OUT}/{name}.svg', 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {w} {h}" width="{w*2}" height="{h*2}" role="img" aria-label="SIRIN’S HEAVEN hand made">{body}</svg>')

for mode in ('color', 'dark', 'plum', 'white'):
    d, w = SB.line(NAME, 50, .09, 0, 58); t, tw = IT.line(TAG, 24, .06, 0, 90)
    g = f'<path d="M{-w/2+8} 83H{-tw/2-14}M{tw/2+14} 83H{w/2-8}" stroke="{LINE[mode]}" stroke-width="1.1"/>'
    save(f'primary-{mode}', (-w/2-14, -122, w+28, 230), f'<g transform="translate(0 -5)">{art(bouquet(), mode, (-170, -130, 340, 150))}</g>' + f'<path d="{d}{t}" fill="{INK[mode]}"/>' + g)
    # horizontal
    d, w = SB.line(NAME, 44, .08, 100, 0, 'l'); t, tw = IT.line(TAG, 21, .06, 101, 27, 'l')
    save(f'horizontal-{mode}', (-90, -62, w+200, 104), f'<g transform="translate(0 22)">{art(small(), mode, (-100, -80, 200, 110))}</g>' +
         f'<path d="{d}{t}" fill="{INK[mode]}"/><path d="M{101+tw+12} 21H{100+w}" stroke="{LINE[mode]}" stroke-width="1.1"/>')
    # circular
    c = SB.arc(NAME, 29, .13, 0, 0, 101) + IT.arc(TAG, 23, .08, 0, 0, 116, True)
    bg = {'color': f'<circle r="138" fill="{BLUSH}"/>', 'dark': f'<circle r="138" fill="{PLUM}"/>'}.get(mode, '')
    dots = ''.join(f'<circle cx="{sx*109*math.cos(math.radians(24))}" cy="{109*math.sin(math.radians(24))}" r="2.6" fill="{LINE[mode]}"/>' for sx in (-1, 1))
    save(f'circular-{mode}', (-140, -140, 280, 280), bg + f'<circle r="132" fill="none" stroke="{LINE[mode]}" stroke-width="1.6"/><circle r="88" fill="none" stroke="{LINE[mode]}" stroke-width="1"/><g transform="translate(0 25) scale(.9)">{art(small(), mode, (-100, -80, 200, 110))}</g><path d="{c}" fill="{INK[mode]}"/>{dots}')
    # icon (transparent)
    a = icon(); body = a.svg(sw=2) if mode in ('color', 'dark') else art(a, mode, (-90, -80, 180, 110))
    save(f'icon-{mode}', (-80, -98, 160, 160), f'<g transform="translate(0 6)">{body}</g>')
save('favicon', (-80, -80, 160, 160), f'<circle r="80" fill="{PLUM}"/><g transform="translate(0 28) scale(.88)">{icon().svg(sw=2.4)}</g>')
for nm, a in (('flower', small()), ('bouquet', bouquet())): save(nm, (-150, -122, 300, 150), a.svg())
b = Art(); b.aloe(1, 0, 0, 128, -26, 15); b.leaf(20, 70, 26, SAGE); b.sprig(-10, 90); save('sprig', (-40, -110, 180, 130), b.svg())
