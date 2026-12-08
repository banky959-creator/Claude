# [SHORT] Reel: "لسه بتعيد كلام النهارده في دماغك؟" (setting: Nile bridge at night, feluccas below) — 1080x1920, 30fps, 9s, constant motion + music
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 9.0
N = int(DUR * FPS)
WHITE, YELLOW, MUTED, RED = (240, 240, 245), (245, 185, 66), (150, 160, 190), (235, 70, 70)
BG1, BG2 = (9, 13, 32), (24, 32, 66)

def font(size, w=b"Bold"):
    f = ImageFont.truetype(FONT, size); f.set_variation_by_name(w); return f
F_CAP = font(96, b"Black"); F_CHAT = font(56, b"SemiBold"); F_SMALL = font(38, b"Regular")
F_NAME = font(46, b"Bold"); F_HANDLE = font(42, b"SemiBold")
F_CLOCK = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 46)

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x):  # overshoot pop
    x = clamp(x); c = 1.9; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def lerp(a, b, k): return a + (b - a) * k

def T(d, xy, s, f, fill, anchor="ma"):
    d.text(xy, s, font=f, fill=fill, direction="rtl", language="ar", anchor=anchor)

# ---------- static assets ----------
g = np.zeros((H, W, 3), np.uint8); tt_ = np.linspace(0, 1, H)[:, None]
for c in range(3): g[:, :, c] = (BG1[c] * (1 - tt_) + BG2[c] * tt_).astype(np.uint8)
BASE = Image.fromarray(g).convert("RGBA")
rng = np.random.default_rng(7)
STARS = [(rng.uniform(0, W), rng.uniform(0, H * .6), rng.uniform(1, 3.2), rng.uniform(0, 6.3), rng.uniform(.5, 2)) for _ in range(90)]

def glow_img(w, h, color, blur):
    im = Image.new("RGBA", (w + 4 * blur, h + 4 * blur), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([2 * blur, 2 * blur, 2 * blur + w, 2 * blur + h], fill=color)
    return im.filter(ImageFilter.GaussianBlur(blur))
PHONE_GLOW = glow_img(420, 420, (150, 190, 255, 110), 50)
MOON_GLOW = glow_img(260, 260, (235, 232, 200, 70), 40)
YEL_GLOW = glow_img(700, 700, (245, 185, 66, 90), 80)

def text_layer(s, f, fill, shadow=True):
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    bb = d0.textbbox((0, 0), s, font=f, direction="rtl", language="ar")
    w, h = bb[2] - bb[0] + 40, bb[3] - bb[1] + 50
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if shadow: d.text((20 - bb[0] + 4, 20 - bb[1] + 5), s, font=f, fill=(0, 0, 0, 150), direction="rtl", language="ar")
    d.text((20 - bb[0], 20 - bb[1]), s, font=f, fill=fill, direction="rtl", language="ar")
    return im

def paste_scaled(img, layer, cx, cy, s=1.0, alpha=1.0, rot=0.0):
    if s <= 0.01 or alpha <= 0: return
    L = layer
    if abs(s - 1) > 1e-3: L = L.resize((max(1, int(L.width * s)), max(1, int(L.height * s))), Image.BILINEAR)
    if rot: L = L.rotate(rot, Image.BILINEAR, expand=True)
    if alpha < 1:
        a = L.getchannel("A").point(lambda v: int(v * alpha)); L = L.copy(); L.putalpha(a)
    img.alpha_composite(L, (int(cx - L.width / 2), int(cy - L.height / 2)))

CAP_CACHE = {}
def cap(s, color):
    k = (s, color)
    if k not in CAP_CACHE:
        L = text_layer(s, F_CAP, color)
        if L.width > 900: L = L.resize((900, int(L.height * 900 / L.width)), Image.LANCZOS)
        CAP_CACHE[k] = L
    return CAP_CACHE[k]

def caption(img, tt, t0, l1, l2, y=300, t_out=None, t2=None):
    """pop-in captions; l1 at t0, l2 at t2 (default t0+0.25)."""
    if tt < t0: return
    t2 = t0 + 0.25 if t2 is None else t2
    fade = 1.0 if t_out is None else 1 - ease((tt - t_out) / 0.25)
    if l1:
        k = (tt - t0) / 0.35
        paste_scaled(img, cap(l1, WHITE + (255,)), W / 2, y, back(k) if k < 1 else 1, clamp(k * 3) * fade)
    if l2 and tt >= t2:
        k = (tt - t2) / 0.35
        yy = y + (130 if l1 else 0)
        wob = 1 + 0.025 * math.sin((tt - t2) * 5)
        paste_scaled(img, cap(l2, YELLOW + (255,)), W / 2, yy, (back(k) if k < 1 else 1) * wob, clamp(k * 3) * fade)

# chat bubbles (ghost messages)
def bubble_img(s, mine=True, ghost=False):
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    bb = d0.textbbox((0, 0), s, font=F_CHAT, direction="rtl", language="ar")
    w, h = bb[2] - bb[0] + 70, 104
    im = Image.new("RGBA", (w + 20, h + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    col = (48, 70, 150, 255) if mine else (38, 46, 78, 255)
    if ghost: col = (60, 80, 160, 200)
    d.rounded_rectangle([10, 10, 10 + w, 10 + h], 38, fill=col, outline=(150, 170, 255, 200) if ghost else None, width=3)
    d.text((10 + w - 35, 10 + h // 2), s, font=F_CHAT, fill=WHITE, direction="rtl", language="ar", anchor="rm")
    return im
def tint_yellow(im):
    px = np.array(im); mask = px[:, :, 3] > 0
    px[mask, 0:3] = (np.array([245, 185, 66]) * 0.6 + px[mask, 0:3] * 0.4).astype(np.uint8)
    return Image.fromarray(px)



# ---------- world: Qasr El Nil-style bridge at night, the river below ----------
def stick(d, x, y, col, look_down=0.0, r=66):
    d.ellipse([x - r, y - r, x + r, y + r], fill=(18, 22, 44), outline=col, width=9)
    ey = 14 * look_down
    for ox in (-22, 22):
        d.ellipse([x + ox - 8, y - 8 + ey - 9, x + ox + 8, y - 8 + ey + 9], fill=col)
    neck = y + r
    d.line([x, neck, x, neck + 250], fill=col, width=10)
    for s in (-1, 1):   # hands resting on the rail
        d.line([x, neck + 60, x + s * 80, neck + 200], fill=col, width=10); d.line([x + s * 80, neck + 200, x + s * 95, RAIL], fill=col, width=10)
    for s in (-1, 1):
        d.line([x, neck + 250, x + s * 40, DECK], fill=col, width=10)

def walker(d, x, ground, tt, col=WHITE, r=58, sp=1.14):
    ph = tt * 2 * math.pi * sp
    TH, SH, TORSO = 135, 135, 250
    legs = []
    for s in (1, -1):
        spn = math.sin(ph + (0 if s > 0 else math.pi)); cp = math.cos(ph + (0 if s > 0 else math.pi))
        a = .38 * spn; bend = .9 * max(0, cp) * (1 - abs(spn) * .4)
        knee = (TH * math.sin(a), TH * math.cos(a)); b2 = a - bend
        legs.append((knee, (knee[0] + SH * math.sin(b2), knee[1] + SH * math.cos(b2)), cp))
    low = max(f[1] for _, f, _ in legs); hip = (x - 10, ground - low); hy = hip[1]
    neck = (x - 2, hy - TORSO); head = (x + 6, neck[1] - r)
    d.ellipse([head[0] - r, head[1] - r, head[0] + r, head[1] + r], fill=(14, 18, 38), outline=col, width=8)
    d.ellipse([head[0] + 24 - 7, head[1] - 4 - 8, head[0] + 24 + 7, head[1] - 4 + 8], fill=col)
    d.line([neck, hip], fill=col, width=9)
    sh = (neck[0] - 2, neck[1] + 50)
    d.line([sh, (sh[0] + 22, sh[1] + 105), (hip[0] + 14, hy - 30)], fill=col, width=9, joint="curve")
    for knee, foot, cp in sorted(legs, key=lambda L: L[2]):
        K = (hip[0] + knee[0], hy + knee[1]); F = (hip[0] + foot[0], hy + foot[1])
        d.line([hip, K, F], fill=col, width=9, joint="curve"); d.line([F, (F[0] + 24, F[1])], fill=col, width=9)

END_T = 7.4
RAIL, DECK, WATER = 1170, 1330, 1400
LAMP_GLOW = glow_img(160, 160, (255, 210, 130, 140), 40)
SKY2 = np.random.default_rng(21); BANK = []
x = -40
while x < W + 40:
    bw = SKY2.uniform(70, 150); bh = SKY2.uniform(80, 300)
    BANK.append((x, bw, bh, [(SKY2.uniform(.15, .85), SKY2.uniform(.1, .9), SKY2.random() < .5) for _ in range(int(bw * bh / 5000))]))
    x += bw + SKY2.uniform(0, 20)
THOUGHTS = [("ليه قلت كده؟", .7, 120), ("أكيد خدوا بالهم", 1.6, -150), ("كان المفروض أسكت", 2.5, 40)]
TH_IMG = [tint_yellow(bubble_img(s, ghost=True)) for s, _, _ in THOUGHTS]

def felucca(d, x, y, tt, k):
    d.polygon([(x - 90, y), (x + 90, y), (x + 65, y + 30), (x - 65, y + 30)], fill=(30, 34, 58))
    d.line([x, y, x, y - 170], fill=(60, 64, 96), width=5)
    for j in range(9):   # string of coloured bulbs from the mast to the bow and stern
        for end in (-1, 1):
            u = j / 8; bx = lerp(x, x + end * 90, u); by = lerp(y - 170, y, u)
            on = math.sin(tt * 4 + j + k + end) > -.5
            col = [(255, 90, 90), (90, 200, 255), (255, 210, 90), (140, 255, 150)][(j + k) % 4]
            if on: d.ellipse([bx - 5, by - 5, bx + 5, by + 5], fill=col)

def bridge(tt, bubbles=True):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, .8)
    # far bank: skyline + Cairo Tower silhouette
    tx = 830
    d.polygon([(tx - 28, 1150), (tx + 28, 1150), (tx + 16, 700), (tx - 16, 700)], fill=(26, 32, 62))
    d.ellipse([tx - 46, 660, tx + 46, 720], fill=(30, 38, 70)); d.rectangle([tx - 4, 600, tx + 4, 665], fill=(30, 38, 70))
    if (tt * 1.3) % 1 < .5: d.ellipse([tx - 6, 592, tx + 6, 604], fill=(235, 80, 80))
    for (bx, bw, bh, wins) in BANK:
        top = 1170 - bh; d.rectangle([bx, top, bx + bw, 1200], fill=(18, 23, 48))
        for (u, v, warm) in wins: d.rectangle([bx + u * bw - 5, top + v * bh - 7, bx + u * bw + 5, top + v * bh + 7], fill=(130, 105, 55) if warm else (55, 70, 112))
    # river
    d.rectangle([0, WATER, W, H], fill=(10, 14, 34))
    for j in range(46):   # shimmering reflection dashes under the lamps / tower
        rx = [110, 970, 830, 540][j % 4]; ry = WATER + 30 + (j * 37) % (H - WATER - 40)
        wv = 30 + 26 * math.sin(tt * 3 + j * 1.7)
        col = (130, 100, 50) if rx != 830 else (80, 90, 140)
        if rx == 540: col = (60, 70, 120)
        d.line([rx - wv + 12 * math.sin(tt * 2 + j), ry, rx + wv + 12 * math.sin(tt * 2 + j), ry], fill=col, width=5)
    for k, (x0, y0, v) in enumerate(((1250, 1640, 55), (300, 1800, 38))):
        fx = (x0 - tt * v) % (W + 400) - 200; felucca(d, fx, y0 + 6 * math.sin(tt * 1.7 + k), tt, k)
    # bridge deck + lamps
    for lx in (110, 970):
        d.line([lx, DECK, lx, 860], fill=(64, 70, 104), width=10); d.line([lx, 870, lx + (40 if lx < 500 else -40), 860], fill=(64, 70, 104), width=8)
        img.alpha_composite(LAMP_GLOW, (int(lx + (40 if lx < 500 else -40) - LAMP_GLOW.width / 2), int(875 - LAMP_GLOW.height / 2)))
        d = ImageDraw.Draw(img); d.ellipse([lx + (40 if lx < 500 else -40) - 14, 862, lx + (40 if lx < 500 else -40) + 14, 890], fill=(255, 226, 160))
    # passers-by behind him, not noticing
    for (x0, v, col) in ((-200, 150, (105, 112, 145)), (700, 110, (90, 96, 128))):
        walker(d, (x0 + tt * v) % (W + 400) - 200, DECK, tt + x0, col, sp=1.2)
    stick(d, 540, 712 + 3 * math.sin(tt * 1.4), WHITE, look_down=1.0)
    d.rectangle([0, RAIL - 12, W, RAIL + 6], fill=(78, 86, 122))
    for bx in range(10, W, 56): d.rectangle([bx, RAIL + 6, bx + 16, DECK], fill=(52, 58, 90))
    d.rectangle([0, DECK, W, WATER], fill=(32, 37, 66)); d.line([0, DECK, W, DECK], fill=(70, 78, 112), width=4)
    # the day's sentences fall from his head into the river and drift away
    if bubbles:
        for k2, (s, t0, ex) in enumerate(THOUGHTS):
            u = tt - t0
            if u < 0: continue
            if u < .9:
                p = ease_out(u / .9) if u > .25 else 0
                bx = 540 + ex * p; by = lerp(560, 1500 + 80 * k2, ease(u / .9))
                sc = back(u / .25) * .75 if u < .25 else .75
                paste_scaled(img, TH_IMG[k2], bx, by - (0 if u > .25 else 40), sc, clamp(u * 5))
            else:
                drift = (u - .9) * 55; fade = 1 - ease((tt - 5.3 - .3 * k2) / .8)
                bx = 540 + ex - drift; by = 1500 + 80 * k2 + 10 * math.sin(tt * 2 + k2)
                if fade > 0: paste_scaled(img, TH_IMG[k2], bx, by, .75 * (1 - .15 * (1 - fade)), fade * .95, rot=3 * math.sin(tt * 1.5 + k2))
                if 0 < 1 - fade < 1:   # ripple as it sinks
                    rr = 40 + 160 * (1 - fade); d = ImageDraw.Draw(img)
                    d.ellipse([bx - rr, by + 30 - rr * .25, bx + rr, by + 30 + rr * .25], outline=(150, 160, 200, int(200 * fade)), width=3)
    return img

def frame(i):
    tt = i / FPS
    if tt < END_T:
        img = bridge(tt)
        zk = ease((tt - 2.8) / 1.3)
        img = cam(img, 1.0 + .04 * ease(tt / 3.3) + .8 * zk, W / 2, H / 2 + 600 * zk).convert("RGBA")
        img.alpha_composite(SCRIM)
        caption(img, tt, -1, "لسه بتعيد كلام النهارده", "في دماغك؟", y=270, t2=-1, t_out=2.75)
        caption(img, tt, 2.85, "الكلام ده كله…", "محدش فاكره غيرك.", y=270, t2=4.3, t_out=7.15)
    else:
        k = ease((tt - END_T) / .35)
        img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt)
        yl = YEL_GLOW.copy(); yl.putalpha(yl.getchannel("A").point(lambda v: int(v * (.6 + .3 * math.sin(tt * 3)))))
        img.alpha_composite(yl, (W // 2 - yl.width // 2, 1150 - yl.height // 2))
        paste_scaled(img, MOON, W / 2, 1150 + 12 * math.sin(tt * 3), back((tt - END_T) / .4) * 1.3, k)
        caption(img, tt, END_T, "إنت كمان بتعيدها كل ليلة؟", "اكتب «أنا» في الكومنتات.", y=700, t2=END_T + .2)
        paste_scaled(img, text_layer("the.unsaid.eg@", F_HANDLE, MUTED + (255,), False), W / 2, 1420, 1, ease((tt - END_T - .4) / .3))
    return img.convert("RGB")

def moon_icon(size=120):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, size, size], fill=YELLOW + (255,))
    d.ellipse([size * .32, -size * .08, size * 1.1, size * .8], fill=(0, 0, 0, 0))
    return im
MOON = moon_icon()
_sc = np.zeros((560, W, 4), np.uint8); _sc[:, :, :3] = (8, 10, 22)
_sc[:, :, 3] = (235 * np.clip(1.15 - np.linspace(0, 1, 560), 0, 1) ** 1.4).astype(np.uint8)[:, None]
SCRIM = Image.fromarray(_sc, "RGBA")

def stars(d, tt, a=1.0):
    for (x, y, r, ph, sp) in STARS:
        tw = .5 + .5 * math.sin(tt * 2.2 * sp + ph); v = int((90 + 150 * tw) * a)
        x2 = (x - tt * 6 * sp) % W
        d.ellipse([x2 - r, y - r, x2 + r, y + r], fill=(v, v, min(255, v + 25)))

# ---------- camera ----------
def cam(img, z, cx, cy, blur=0):
    z = max(1.0, z); cw, ch = W / z, H / z
    x0 = clamp(cx - cw / 2, 0, W - cw); y0 = clamp(cy - ch / 2, 0, H - ch)
    out = img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR)
    if blur > 0.5: out = out.filter(ImageFilter.BoxBlur(blur))
    return out




# ---------- audio ----------
SR = 44100
n = int(DUR * SR); ta = np.arange(n) / SR
mix = np.zeros(n)
def add(sig, t0, gain=1.0):
    i0 = int(t0 * SR); L = min(len(sig), n - i0)
    if L > 0: mix[i0:i0 + L] += gain * sig[:L]
def note_freq(m): return 440 * 2 ** ((m - 69) / 12)
def piano(m, dur=2.5, vel=1.0):
    t = np.arange(int(dur * SR)) / SR; f = note_freq(m)
    s = sum((1 / h ** 1.6) * np.sin(2 * np.pi * f * h * t * (1 + .0004 * h)) * np.exp(-t * (1.2 + .9 * h)) for h in range(1, 7))
    s *= np.minimum(1, t / .006)
    return vel * s
BPM = 76; beat = 60 / BPM; bar = 4 * beat
chords = [[57, 60, 64, 67], [53, 57, 60, 64], [48, 55, 60, 64], [55, 59, 62, 67]]  # Am7 Fmaj7 C G
mel = [76, 74, 72, 71, 72, 69, 67, 69]
t0 = 0.0; bi = 0
while t0 < DUR:
    ch = chords[bi % 4]
    for j, m in enumerate(ch): add(piano(m, 3.2, .22), t0 + j * .025)
    add(piano(ch[0] - 12, 3.2, .35), t0)
    if bi >= 1:
        for k in range(2): add(piano(mel[(2 * bi + k) % 8], 1.6, .16), t0 + (k * 2 + 1) * beat)
    t0 += bar; bi += 1
# drums from 3.0s (phone appears)
def kick():
    t = np.arange(int(.35 * SR)) / SR; f = 50 + 90 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)
def noise(dur, decay, hp=True):
    s = np.random.default_rng(1).standard_normal(int(dur * SR)) * np.exp(-np.arange(int(dur * SR)) / SR * decay)
    if hp: s = np.diff(s, prepend=0)
    return s
KICK, SNARE, HAT = kick(), noise(.25, 18) * .5, noise(.05, 90) * .25
# vinyl crackle
cr = np.zeros(n); idx = np.random.default_rng(5).integers(0, n, 1400); cr[idx] = np.random.default_rng(6).uniform(-.3, .3, 1400)
mix += cr * .25
# reverb (simple convolution)
irl = int(1.6 * SR); ir = np.random.default_rng(9).standard_normal(irl) * np.exp(-np.arange(irl) / SR * 3.5); ir[0] = 1
M = 1 << int(np.ceil(np.log2(n + irl)))
wet = np.fft.irfft(np.fft.rfft(mix, M) * np.fft.rfft(ir * .06, M), M)[:n]
mix = mix * .8 + wet * .5
# sfx (dry)
def whoosh(dur=.6):
    s = np.random.default_rng(2).standard_normal(int(dur * SR)); tt2 = np.arange(len(s)) / SR
    a = np.zeros_like(s); y = 0.0; env = np.sin(np.pi * tt2 / dur) ** 2
    cut = .02 + .25 * env
    for j in range(len(s)): y += cut[j] * (s[j] - y); a[j] = y
    return a * env * 2.2
WH = whoosh()


# bridge: river/traffic bed, soft plops as each sentence hits the water, pops on captions
bed = np.convolve(np.random.default_rng(41).standard_normal(n), np.ones(220) / 220, mode="same")
mix += bed * 3.0 * (.8 + .2 * np.sin(ta * .9))
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
def plop(tp, g=.3):
    tq = np.arange(int(.3 * SR)) / SR; add(np.sin(2 * np.pi * (380 - 260 * tq / .3) * tq) * np.exp(-tq * 14), tp, g)
for s, t0, ex in THOUGHTS: pop(t0, .14); plop(t0 + .85, .3)
for k in range(3): plop(5.3 + .3 * k + .5, .18)
for tp in (2.85, 4.3): pop(tp, .16)
for tp in (END_T, END_T + .2): pop(tp, .25)
add(WH, END_T - .15, .8)
for j, m in enumerate([84, 88, 91, 96]): add(piano(m, 1.6, .12), END_T + j * .07)
mix *= np.minimum(1, (DUR - ta) / 1.2)
mix /= np.max(np.abs(mix)) + 1e-9
with wave.open(OUT + ".wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * .9 * 32767).astype(np.int16).tobytes())

p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-i", OUT + ".wav",
                      "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "19",
                      "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
for i in range(N): p.stdin.write(frame(i).tobytes())
p.stdin.close(); p.wait(); print("done", OUT)
