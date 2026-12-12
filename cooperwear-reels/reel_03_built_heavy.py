"""Reel 03 - BUILT HEAVY. The black crewneck on concrete: push-in, a cut to the embroidered mark, back out.
8 s. Usage: python3 reel_03_built_heavy.py [preview]"""
import sys, numpy as np, cv2
from PIL import Image
from engine import *

DUR = 8.0
rng = np.random.default_rng(5)
img = Image.open(f'{ASSETS}/crewneck_black.jpg').convert('RGB')
sc = H / img.height
big = to_lin(np.array(img.resize((int(img.width * sc), H), Image.LANCZOS)))
X0 = (big.shape[1] - W) // 2
base = big[:, X0:X0 + W]
LOGO = (776 * sc - X0, 779 * sc)          # embroidered mark in frame coords
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
d = np.array([0.75, 0.66], np.float32); d /= np.linalg.norm(d)
proj = xx * d[0] + yy * d[1]

l1 = text_layer([('BUILT HEAVY.', 'BodoniModa.ttf', 66, 500, 28, 0.16, IVORY, 330, 255)])
l2 = text_layer([('WORN DAILY.', 'BodoniModa.ttf', 66, 500, 28, 0.16, IVORY, 420, 255)])
l3 = text_layer([('COOPER WEAR  ·  BLACK  ·  750 EGP', 'Jost.ttf', 18, 420, None, 0.42, TRAV, 492, 255)])

def zoom(src, s, cx, cy, ox=0.0, oy=0.0):
    M = np.float32([[s, 0, cx * (1 - s) + ox], [0, s, cy * (1 - s) + oy]])
    return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)

def frame(t):
    if 3.4 <= t < 5.6:                       # macro on the mark
        u = (t - 3.4) / 2.2
        im = zoom(base, 1.55 + 0.08 * u, *LOGO, ox=-(LOGO[0] - W / 2) * 0.9, oy=-(LOGO[1] - H / 2) * 0.9 - 40 * u)
        shadow_shift = 220 * u
    else:
        u = t / DUR
        im = zoom(base, 1.0 + 0.10 * ease(u), *LOGO)
        shadow_shift = 160 * t
    # slow window-shadow drifting across: extra depth without hiding the product
    band = 0.5 + 0.5 * np.cos(2 * np.pi * (proj - shadow_shift) / 900.0)
    lit = 0.80 + 0.32 * band
    lin = vignette(im * lit[..., None], 0.30)
    u8 = grain(to_u8(lin), rng, 2.4)
    if not (3.4 <= t < 5.6):
        a = ramp(t, 0.15, 0.9); b = ramp(t, 1.1, 1.9)
        if t >= 5.6: a = b = 1.0
        c = ramp(t, 6.0, 7.0)
        u8 = over(u8, l1, a, dy=(1 - a) * 18, blur=(1 - a) * 5)
        u8 = over(u8, l2, b, dy=(1 - b) * 18, blur=(1 - b) * 5)
        u8 = over(u8, l3, c)
    fo = 1 - ramp(t, DUR - 0.35, DUR)
    return (u8 * fo).astype(np.uint8) if fo < 1 else u8

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'preview':
        for t in (0.5, 2.5, 4.4, 7.2):
            Image.fromarray(frame(t)).save(f'out/preview_03_{t:.1f}.jpg', quality=90)
    else:
        e = Encoder('final/reel_03_built_heavy.mp4')
        for i in range(int(DUR * FPS)): e.write(frame(i / FPS))
        e.close(); print('done')
