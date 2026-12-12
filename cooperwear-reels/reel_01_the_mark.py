"""Reel 01 - THE MARK. The CW monogram embroidered on black fleece, revealed by a beam of window light.
8 s. Usage: python3 reel_01_the_mark.py [preview]"""
import sys, numpy as np, cv2
from engine import *

DUR = 8.0
rng = np.random.default_rng(7)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

def noise(scale, seed):
    r = np.random.default_rng(seed).random((H // scale + 3, W // scale + 3)).astype(np.float32)
    return cv2.resize(r, (W + 3 * scale, H + 3 * scale), interpolation=cv2.INTER_CUBIC)[:H, :W]

# --- fabric height field: soft folds + brushed fleece fibres + fine grain
folds = 0.6 * noise(420, 1) + 0.4 * noise(180, 2)
fib = rng.normal(0, 1, (H, W)).astype(np.float32)
k = np.zeros((15, 15), np.float32); cv2.line(k, (0, 11), (14, 3), 1.0); k /= k.sum()  # brushed direction
fib = cv2.filter2D(fib, -1, k)
fine = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 0.7)
Hf = 26 * folds + 0.55 * fib + 0.25 * fine

# --- embroidered monogram: raised, with diagonal satin stitches
LW = 560; m = logo_mask(LW); lh, lw = m.shape
LX, LY = (W - lw) // 2, 860 - lh // 2
M = np.zeros((H, W), np.float32); M[LY:LY + lh, LX:LX + lw] = m
raised = cv2.GaussianBlur(M, (0, 0), 2.2)
stitch = 0.5 + 0.5 * np.sin((xx * 0.8 - yy * 0.6) * 2 * np.pi / 7.0)
Hl = 7.0 * raised + 0.9 * stitch * M
Ht = Hf + Hl

gx = cv2.Sobel(Ht, cv2.CV_32F, 1, 0, ksize=3) / 8; gy = cv2.Sobel(Ht, cv2.CV_32F, 0, 1, ksize=3) / 8
n = np.dstack([-gx, -gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
L = np.array([-0.62, -0.55, 0.56], np.float32); L /= np.linalg.norm(L)
Hh = L + np.array([0, 0, 1], np.float32); Hh /= np.linalg.norm(Hh)
diff = np.clip(n @ L, 0, 1)
spec = np.clip(n @ Hh, 0, 1) ** 28
albedo = (0.030 + 0.010 * folds)[..., None] * np.array([1.0, 0.98, 0.95], np.float32)
alb_thread = 0.036
albedo = albedo * (1 - M[..., None]) + alb_thread * M[..., None]
spec_k = (0.05 + 0.55 * M)[..., None]
WARM = np.array([1.0, 0.92, 0.80], np.float32)

# beam geometry: bands run from lower-left to upper-right, sweep toward lower-right
d = np.array([0.70, 0.71], np.float32); d /= np.linalg.norm(d)
proj = xx * d[0] + yy * d[1]

# dust motes
N = 220
P = np.c_[rng.uniform(0, W, N), rng.uniform(0, H, N)].astype(np.float32)
V = np.c_[rng.uniform(4, 14, N), rng.uniform(-18, -6, N)].astype(np.float32)
S = rng.uniform(0.6, 2.2, N)

title = text_layer([('COOPER WEAR', 'BodoniModa.ttf', 50, 500, 28, 0.42, IVORY, 1300, 255)])
sub = text_layer([('BUILT HEAVY  ·  WORN DAILY', 'Jost.ttf', 19, 420, None, 0.42, TRAV, 1362, 255)])
rules = rule_layer(1356, 252, 48)

def light(t):
    # three blind slits sweeping across, then a soft settle-glow on the mark
    pos = 520 + (2500 - 520) * ease(t / 4.8)
    I = np.zeros((H, W), np.float32)
    for off, a, wdt in ((0, 1.0, 95), (-260, 0.55, 70), (-470, 0.30, 55)):
        I += a * np.exp(-((proj - pos - off) / wdt) ** 2)
    g = ramp(t, 4.0, 6.0)
    r2 = ((xx - W / 2) / 430) ** 2 + ((yy - 900) / 560) ** 2
    I += g * 0.6 * np.exp(-r2)
    return I, pos

def frame(t):
    I, pos = light(t)
    amb = 0.010
    lin = albedo * (amb + 9.0 * I[..., None] * diff[..., None]) * WARM + spec_k * 2.4 * I[..., None] * spec[..., None] * WARM
    lin = vignette(lin, 0.45)
    # dust, only visible inside the light
    dl = np.zeros((H, W), np.float32)
    p = P + V * t
    p[:, 0] %= W; p[:, 1] %= H
    for (x, y), s in zip(p, S):
        cv2.circle(dl, (int(x), int(y)), int(max(1, s)), float(0.6 * s), -1, lineType=cv2.LINE_AA)
    dl = cv2.GaussianBlur(dl, (0, 0), 1.2) * I
    lin = lin + 0.05 * dl[..., None] * WARM
    u8 = to_u8(lin)
    u8 = grain(u8, rng, 2.6)
    a = ramp(t, 5.0, 6.4); b = ramp(t, 5.7, 7.0)
    u8 = over(u8, title, a, dy=(1 - a) * 14, blur=(1 - a) * 4)
    u8 = over(u8, rules, b)
    u8 = over(u8, sub, b, dy=(1 - b) * 10)
    fade_out = 1 - ramp(t, DUR - 0.35, DUR)
    return (u8 * fade_out).astype(np.uint8) if fade_out < 1 else u8

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'preview':
        from PIL import Image
        for t in (0.0, 1.5, 3.0, 7.2):
            Image.fromarray(frame(t)).save(f'out/preview_01_{t:.1f}.jpg', quality=90)
    else:
        e = Encoder('final/reel_01_the_mark.mp4')
        for i in range(int(DUR * FPS)): e.write(frame(i / FPS))
        e.close(); print('done')
