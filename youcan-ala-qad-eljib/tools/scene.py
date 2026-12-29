"""Turns the three seller photos into the layers used by the storefront.
The desk and studio photos already hold the lamp in the same pixels; the bedroom
photo is only scaled and moved (never stretched) so its lamp lands on the same spot.
usage: scene.py <dir with 2_2x.png 3_2x.png 4_2x.png a2.png a3.png a4.png> <out dir>"""
import sys, cv2, numpy as np
from PIL import Image
src, out = sys.argv[1].rstrip('/') + '/', sys.argv[2].rstrip('/') + '/'
N = 2048
S, TX, TY = 1.1575, -73, -90                      # bedroom -> common frame, in 1024px units
rd = lambda n: cv2.imread(src + n, cv2.IMREAD_UNCHANGED)
desk, bed0, studio = (rd(f'{i}_2x.png')[:, :, :3] for i in (2, 3, 4))
M = np.float32([[S, 0, TX * 2], [0, S, TY * 2]])
bed = cv2.warpAffine(bed0, M, (N, N), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
up = lambda a: cv2.GaussianBlur(cv2.resize(a, (N, N), interpolation=cv2.INTER_CUBIC), (0, 0), 1.2)
lamp = np.maximum(up(rd('a2.png')), up(rd('a4.png')))
b = up(rd('a3.png'))
# the segmenter dropped the shaded facet under the arc tip in the bedroom photo: put it back
tip = np.zeros((N, N), np.uint8)
cv2.fillPoly(tip, [np.int32([[1452, 606], [1471, 787], [1478, 787], [1684, 683], [1691, 674], [1660, 640], [1560, 590], [1480, 570]])], 255)
b = np.maximum(b, cv2.GaussianBlur(tip, (0, 0), 1.2))
curve = lambda a: np.clip((a.astype(np.float32) - 40) / 175, 0, 1)
lampA, bedA = curve(lamp), curve(cv2.warpAffine(b, M, (N, N), flags=cv2.INTER_CUBIC))

def save(im, name, size, q, alpha=None, aq=80):
    im = cv2.resize(im, (size, size), interpolation=cv2.INTER_AREA)
    rgb = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
    if alpha is not None:
        a = cv2.resize(alpha.astype(np.float32), (size, size), interpolation=cv2.INTER_AREA)
        rgb.putalpha(Image.fromarray((np.clip(a, 0, 1) * 255).round().astype(np.uint8)))
    rgb.save(out + name, quality=q, method=6, alpha_quality=aq)

# soft frame: the sharp photo melts into its own blurred continuation
g = (np.arange(N) + .5) / N
ss = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
fx = ss(g / .11) * ss((1 - g) / .11); fy = ss(g / .13) * ss((1 - g) / .11)
feather = (fy[:, None] * fx[None, :]).astype(np.float32)

def cut(im, a):
    """lamp only, colours pulled in from inside the edge so no dark fringe shows"""
    inner = cv2.erode((a > .98).astype(np.uint8), np.ones((5, 5))).astype(np.float32)
    k = cv2.GaussianBlur(inner, (0, 0), 7)[..., None]
    fill = cv2.GaussianBlur(im.astype(np.float32) * inner[..., None], (0, 0), 7) / np.maximum(k, 1e-3)
    w = cv2.GaussianBlur(inner, (0, 0), 1.2)[..., None]
    return np.clip(np.where(k > 1e-3, im * w + fill * (1 - w), im), 0, 255).astype(np.uint8)

def around(im, a, name):
    """3x3 mirrored continuation of the room, lamp removed, blur growing with distance"""
    n = 256; f = cv2.resize(im, (n, n), interpolation=cv2.INTER_AREA).astype(np.float32)
    m = (cv2.resize(cv2.dilate(a, np.ones((41, 41))), (n, n), interpolation=cv2.INTER_AREA) < .1).astype(np.float32)
    acc = f * m[..., None]; have = m.copy()
    for s in (3, 6, 12, 24, 48):                  # fill the lamp hole from its surroundings
        k = cv2.GaussianBlur(m, (0, 0), s)[..., None]
        est = cv2.GaussianBlur(f * m[..., None], (0, 0), s) / np.maximum(k, 1e-5)
        t = ((k[..., 0] > .02) & (have < .5)); acc[t] = est[t]; have[t] = 1
    big = cv2.copyMakeBorder(acc, n, n, n, n, cv2.BORDER_REFLECT)
    s1, s2, s3 = (cv2.GaussianBlur(big, (0, 0), s) for s in (5, 14, 34))
    yy, xx = np.mgrid[0:3 * n, 0:3 * n].astype(np.float32) / n - 1.5
    d = np.maximum(np.maximum(np.abs(xx), np.abs(yy)) - .42, 0)[..., None]
    w1, w2 = np.clip(1 - d / .18, 0, 1), np.clip(1 - np.abs(d - .22) / .3, 0, 1); w3 = np.clip((d - .1) / .45, 0, 1)
    r = (s1 * w1 + s2 * w2 + s3 * w3) / (w1 + w2 + w3)
    r = np.clip(r + np.random.default_rng(1).normal(0, .8, r.shape), 0, 255).astype(np.uint8)
    Image.fromarray(cv2.cvtColor(r, cv2.COLOR_BGR2RGB)).resize((480, 480), Image.LANCZOS).save(out + name, quality=70, method=6)

for im, a, n in ((desk, lampA, 'desk'), (bed, bedA, 'bed'), (studio, lampA, 'studio')):
    save(im, f'room-{n}.webp', 1600, 80, feather, 60)
    save(cut(im, a), f'cut-{n}.webp', 1300, 82, a, 85)
    around(im, a, f'far-{n}.webp')

# same desk with the lamp switched off
f = desk.astype(np.float32) / 255
hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
lum, sat = (cv2.GaussianBlur(hsv[..., i], (0, 0), 3) for i in (2, 1))
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
hot = np.clip((lum - .62) / .16, 0, 1) * np.clip((sat - .24) / .08, 0, 1) * (lampA > .5)
shelf = (yy > 820) & (yy < 1085) & (xx > 500) & (xx < 1720)
hot[shelf] = 0
ell = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
core = cv2.morphologyEx((hot > .35).astype(np.uint8), cv2.MORPH_OPEN, ell(9))
# the ring is one closed band: bridge the pale spots between two colours, then drop specks on the shell
ring = cv2.morphologyEx(core, cv2.MORPH_CLOSE, ell(131)) * (lum > .66) * (lampA > .5)
near = cv2.dilate(core, ell(75)); ring = (ring * near).astype(np.uint8)
num, lab, st, _ = cv2.connectedComponentsWithStats(ring)
ring = np.isin(lab, [i for i in range(1, num) if st[i, 4] > 9000])
pale = ((lum > .9) & (yy > 1100) & (lampA > .5)).astype(np.uint8)          # near-white joints of the band
num, lab, st, _ = cv2.connectedComponentsWithStats(pale)
touch = np.unique(lab[ring & (pale > 0)]); ring = (ring | np.isin(lab, touch[touch > 0])).astype(np.float32)
ring[shelf] = 0
ring = cv2.GaussianBlur(cv2.dilate(ring, ell(9)), (0, 0), 5)[..., None]
grey = f.mean(2, keepdims=True)
dark = (grey * .72 + f * .28) * np.float32([1.12, .98, .9]) * .30 * (1 - .35 * (1 - lampA[..., None])) + .012
plastic = (.17 + .10 * yy / N)[..., None] * np.float32([1.05, .98, .94]) * .72
off = dark * (1 - ring) + plastic * ring
save(np.clip(off * 255, 0, 255).astype(np.uint8), 'room-off.webp', 1200, 72, feather, 60)
# full photo for the detail viewer
save(studio, 'look.webp', 2048, 80)
# wide rooms for the drag-to-change slider: same lamp, same pixels, blurred sides
def wide(im, a, name, w=2400, h=1350):
    far = cv2.imdecode(np.fromfile(out + 'far-' + name + '.webp', np.uint8), cv2.IMREAD_COLOR)
    p = int(h * 1.04); far = cv2.GaussianBlur(cv2.resize(far, (3 * p, 3 * p), interpolation=cv2.INTER_CUBIC), (0, 0), 9).astype(np.float32)
    keep = np.maximum(feather, a)[..., None]
    box = lambda m: cv2.resize(m, (p, p), interpolation=cv2.INTER_AREA)
    k = box(keep)[..., None]; mid = far[p:2 * p, p:2 * p] * (1 - k) + box(im.astype(np.float32)) * k
    far[p:2 * p, p:2 * p] = mid
    x, y = (3 * p - w) // 2, p + int(.012 * p); r = far[y:y + h, x:x + w]
    r = np.clip(r + np.random.default_rng(2).normal(0, .7, r.shape), 0, 255).astype(np.uint8)
    Image.fromarray(cv2.cvtColor(r, cv2.COLOR_BGR2RGB)).save(out + f'wide-{name}.webp', quality=78, method=6)
wide(desk, lampA, 'desk'); wide(bed, bedA, 'bed')
