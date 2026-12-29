"""Turns the three seller photos into the layers used by the storefront.
The desk and studio photos already hold the lamp in the same pixels; the bedroom
photo is only scaled and moved (never stretched) so its lamp lands on the same spot.
usage: scene.py <dir with 2_2x.png 3_2x.png 4_2x.png a2.png a3.png a4.png> <out dir>"""
import sys, cv2, numpy as np
from PIL import Image
src, out = sys.argv[1].rstrip('/') + '/', sys.argv[2].rstrip('/') + '/'
N = 2048
S, TX, TY = 1.1575, -73, -90            # bedroom -> common frame, in 1024px units
rd = lambda n: cv2.imread(src + n, cv2.IMREAD_UNCHANGED)
desk, bed0, studio = (rd(f'{i}_2x.png')[:, :, :3] for i in (2, 3, 4))
M = np.float32([[S, 0, TX * 2], [0, S, TY * 2]])
warp = lambda im, m=M, n=N: cv2.warpAffine(im, m, (n, n), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
bed = warp(bed0)
up = lambda a: cv2.GaussianBlur(cv2.resize(a, (N, N), interpolation=cv2.INTER_CUBIC), (0, 0), 1.2)
lamp = np.maximum(up(rd('a2.png')), up(rd('a4.png')))
b = up(rd('a3.png'))
# the segmenter dropped the shaded facet under the arc tip in the bedroom photo: fill it back
hole = np.zeros((N, N), np.uint8)
cv2.fillPoly(hole, [np.int32([[1452, 640], [1470, 776], [1690, 690], [1690, 640], [1560, 600]])], 255)
b = np.maximum(b, cv2.GaussianBlur(hole, (0, 0), 1.6))
bmask = cv2.warpAffine(b, M, (N, N), flags=cv2.INTER_CUBIC)
curve = lambda a: np.clip((a.astype(np.float32) - 40) / 175, 0, 1)
lampA, bedA = curve(lamp), curve(bmask)

def save(im, name, size, q, alpha=None):
    im = cv2.resize(im, (size, size), interpolation=cv2.INTER_AREA)
    rgb = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
    if alpha is not None:
        a = cv2.resize(alpha, (size, size), interpolation=cv2.INTER_AREA)
        rgb.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
    rgb.save(out + name, quality=q, method=6, alpha_quality=88)

# rooms
for im, n in ((desk, 'desk'), (bed, 'bed'), (studio, 'studio')):
    save(im, f'room-{n}.webp', 1600, 80)
# alpha-only masks for the "text goes behind the lamp" layer
for a, n in ((lampA, 'lamp'), (bedA, 'bed')):
    save(np.zeros((N, N, 3), np.uint8), f'mask-{n}.webp', 900, 40, a)
# cutout of the studio lamp, colour pulled in from inside the edge so no dark fringe shows
inner = cv2.erode((lampA > .98).astype(np.uint8), np.ones((5, 5)))
k = cv2.GaussianBlur(inner.astype(np.float32), (0, 0), 7)[..., None]
fill = cv2.GaussianBlur(studio.astype(np.float32) * inner[..., None], (0, 0), 7) / np.maximum(k, 1e-3)
w = inner.astype(np.float32); w = cv2.GaussianBlur(w, (0, 0), 1.2)[..., None]
clean = np.where(k > 1e-3, studio * w + fill * (1 - w), studio)
save(np.clip(clean, 0, 255).astype(np.uint8), 'lamp-cut.webp', 1300, 84, lampA)
# room colours without the lamp, very soft: used to continue each room past the photo edge
def ambient(im, a, name):
    f = cv2.resize(im, (256, 256), interpolation=cv2.INTER_AREA).astype(np.float32)
    m = (cv2.resize(cv2.dilate(a, np.ones((61, 61))), (256, 256), interpolation=cv2.INTER_AREA) < .2).astype(np.float32)
    s = 26; k = cv2.GaussianBlur(m, (0, 0), s)
    g = cv2.GaussianBlur(f * m[..., None], (0, 0), s) / np.maximum(k, 1e-4)[..., None]
    g = cv2.GaussianBlur(g, (0, 0), 12)
    Image.fromarray(cv2.cvtColor(np.clip(g, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)).resize((96, 96), Image.BICUBIC).save(out + name, quality=88, method=6)
ambient(desk, lampA, 'amb-desk.webp'); ambient(bed, bedA, 'amb-bed.webp'); ambient(studio, lampA, 'amb-studio.webp')
# same desk with the lamp switched off
f = desk.astype(np.float32) / 255
hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
lum = cv2.GaussianBlur(hsv[..., 2], (0, 0), 3); sat = cv2.GaussianBlur(hsv[..., 1], (0, 0), 3)
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
r = np.hypot((xx - 1000) / 1.0, (yy - 1010) / 1.0)
ring = np.clip((lum - .62) / .18, 0, 1) * np.clip((sat - .13) / .12, 0, 1) * lampA
ring[(yy > 830) & (yy < 1080) & (xx > 610) & (xx < 1700)] *= .15   # keep the phone and its top shelf
ring = cv2.GaussianBlur(cv2.dilate(ring, np.ones((9, 9))), (0, 0), 5)[..., None]
g = f.mean(2, keepdims=True)
dark = (g * .72 + f * .28) * np.float32([1.12, .98, .9])
off = dark * .30 * (1 - .35 * (1 - lampA[..., None])) + .012
plastic = (.17 + .10 * np.clip((yy / N), 0, 1))[..., None] * np.float32([1.05, .98, .94]) * .72
off = off * (1 - ring) + plastic * ring
save(np.clip(off * 255, 0, 255).astype(np.uint8), 'room-off.webp', 1100, 72)
# gallery photos: the seller's framing, higher resolution
save(bed0, 'lamp-bedroom-hd.webp', 1600, 82)
