# [SHORT] Reel: "بتضحك معاهم… وإنت مش هنا خالص؟" (setting: café table at the end of the night) — 1080x1920, 30fps, 8s, constant motion + music
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 8.0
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



# ---------- world: café table, end of the night ----------
def stick(d, x, y, col, arms="phone", look_down=0.0, r=66):
    d.ellipse([x - r, y - r, x + r, y + r], fill=(18, 22, 44), outline=col, width=9)
    ey = 14 * look_down
    for ox in (-22, 22):
        d.ellipse([x + ox - 8, y - 8 + ey - 9, x + ox + 8, y - 8 + ey + 9], fill=col)
    neck = y + r
    d.line([x, neck, x, neck + 250], fill=col, width=10)
    if arms == "phone":   # both hands meeting at the phone in front of the chest
        d.line([x, neck + 60, x - 70, neck + 190], fill=col, width=10); d.line([x - 70, neck + 190, x - 10, neck + 215], fill=col, width=10)
        d.line([x, neck + 60, x + 70, neck + 190], fill=col, width=10); d.line([x + 70, neck + 190, x + 10, neck + 215], fill=col, width=10)
    # seated legs: thighs forward (toward viewer) then down
    d.line([x, neck + 250, x - 60, neck + 300], fill=col, width=10); d.line([x - 60, neck + 300, x - 70, neck + 470], fill=col, width=10)
    d.line([x, neck + 250, x + 60, neck + 300], fill=col, width=10); d.line([x + 60, neck + 300, x + 70, neck + 470], fill=col, width=10)

END_T = 6.4
FLOOR = 1600
TABLE_Y = 1290
BULB_GLOW = glow_img(90, 90, (255, 210, 130, 150), 30)
CUP_GLOW = glow_img(500, 300, (255, 214, 140, 70), 60)

def friend(d, x, y, tt, face, col, laugh_t):
    """seated friend in profile, facing `face` (+1 right / -1 left); rocks back when laughing."""
    lk = max(0.0, math.sin(clamp((tt - laugh_t) / .9) * math.pi)) if laugh_t is not None else 0
    lean = -face * 14 * lk + 3 * math.sin(tt * 1.7 + x)
    r = 58
    hx, hy = x + lean, y - 8 * lk
    d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=(18, 22, 44), outline=col, width=8)
    d.ellipse([hx + face * 24 - 7, hy - 10 - 8, hx + face * 24 + 7, hy - 10 + 8], fill=col)
    if lk > .1:   # open laughing mouth
        d.chord([hx + face * 10 - 16, hy + 8, hx + face * 10 + 22, hy + 34], 0, 180, fill=col)
    else:
        d.line([hx + face * 8, hy + 22, hx + face * 32, hy + 22], fill=col, width=5)
    neck = (hx, hy + r); hip = (x, TABLE_Y + 40)
    d.line([neck, hip], fill=col, width=9)
    d.line([(hx, hy + r + 60), (x + face * 110, TABLE_Y - 10)], fill=col, width=9)            # arm on the table
    d.line([hip, (x + face * 110, hip[1] + 10), (x + face * 120, FLOOR)], fill=col, width=9, joint="curve")

def cafe(tt):
    img = BASE.copy(); d = ImageDraw.Draw(img)
    # night sky + string lights across the top
    stars(d, tt, .6)
    for row, (y0, sag) in enumerate(((520, 70), (640, 50))):
        pts = [(x, y0 + sag * math.sin(math.pi * x / W)) for x in range(-20, W + 40, 20)]
        d.line(pts, fill=(60, 64, 90), width=3)
        for k, x in enumerate(range(30, W, 90)):
            y = y0 + sag * math.sin(math.pi * x / W) + 14
            fl = .75 + .25 * math.sin(tt * 3 + k * 1.7 + row)
            g = BULB_GLOW.copy(); g.putalpha(g.getchannel("A").point(lambda v: int(v * fl)))
            img.alpha_composite(g, (int(x - g.width / 2), int(y - g.height / 2)))
            d = ImageDraw.Draw(img); d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(255, 226, 160))
    # café front: shutter half down, staff stacking chairs in silhouette
    d.rectangle([0, 760, W, FLOOR], fill=(16, 20, 40))
    # warm café window behind, chairs stacked on tables inside, a staff member wiping
    d.rectangle([560, 800, 1060, 1200], fill=(84, 62, 40)); d.rectangle([560, 800, 1060, 816], fill=(40, 44, 70))
    d.line([810, 800, 810, 1200], fill=(40, 44, 70), width=10)
    for tx in (620, 870):
        d.rectangle([tx, 1110, tx + 140, 1122], fill=(46, 34, 26))
        for k in range(2):
            cy = 1110 - 12 - k * 46
            d.line([(tx + 20, cy), (tx + 120, cy)], fill=(46, 34, 26), width=8)
            d.line([(tx + 30, cy), (tx + 30, cy - 40)], fill=(46, 34, 26), width=6); d.line([(tx + 110, cy), (tx + 110, cy - 40)], fill=(46, 34, 26), width=6)
    sx = 990 - 30 * math.sin(tt * 1.3)
    d.ellipse([sx - 26, 930, sx + 26, 982], outline=(46, 34, 26), width=7); d.line([sx, 982, sx, 1100], fill=(46, 34, 26), width=7)
    d.line([sx, 1010, sx - 60 + 20 * math.sin(tt * 4), 1080], fill=(46, 34, 26), width=7)
    d.rectangle([0, FLOOR, W, H], fill=(10, 11, 22))
    img.alpha_composite(CUP_GLOW, (W // 2 - CUP_GLOW.width // 2, TABLE_Y - 120 - CUP_GLOW.height // 2))
    d = ImageDraw.Draw(img)
    # friends at the sides, laughing
    friend(d, 200, 1030, tt, +1, (150, 158, 185), .3)
    friend(d, 880, 1040, tt, -1, (150, 158, 185), 1.3)
    # our figure in the middle, front view, still, looking at the tea
    stick(d, 540, 1010 + 3 * math.sin(tt * 1.4), WHITE, look_down=1.0)
    # table + cups
    d.rectangle([90, TABLE_Y, 990, TABLE_Y + 26], fill=(70, 58, 52))
    d.rectangle([520, TABLE_Y + 26, 560, FLOOR], fill=(50, 42, 40))
    for cx, full in ((300, False), (540, True), (780, False)):
        d.polygon([(cx - 34, TABLE_Y - 70), (cx + 34, TABLE_Y - 70), (cx + 26, TABLE_Y), (cx - 26, TABLE_Y)], fill=(220, 214, 200))
        if full:
            d.rectangle([cx - 30, TABLE_Y - 66, cx + 30, TABLE_Y - 54], fill=(150, 80, 40))
            for k in range(3):   # steam
                sx = cx - 14 + 14 * k + 9 * math.sin(tt * 2 + k); sy = TABLE_Y - 90 - ((tt * 40 + k * 30) % 90)
                d.ellipse([sx - 6, sy - 6, sx + 6, sy + 6], fill=(220, 220, 230, 90))
    # laugh bubbles from the friends
    for (bx, by, t0, txt) in ((260, 860, .3, "هههههه"), (820, 870, 1.3, "هههه"), (240, 860, 2.4, "😂")):
        if t0 < tt < t0 + 1.0 and txt != "😂":
            k = back((tt - t0) / .3); fa = 1 - ease((tt - t0 - .75) / .25)
            paste_scaled(img, bubble_img(txt, mine=False), bx, by - 30 * (tt - t0), k * .8, fa)
    return img

def scribble(tt, k):
    """the overthinking knot: a tangled line drawing itself inside a thought cloud."""
    im = Image.new("RGBA", (700, 520), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for (cx, cy, r) in ((350, 250, 190), (200, 280, 120), (500, 280, 120), (270, 160, 110), (440, 160, 110)):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(26, 32, 62, 240))
    rng = np.random.default_rng(5); pts = []
    x, y = 350.0, 250.0
    for j in range(140):
        ang = j * .55 + rng.uniform(-.8, .8); rad = 40 + 110 * abs(math.sin(j * .13))
        pts.append((350 + rad * math.cos(ang) * 1.2, 245 + rad * math.sin(ang) * .8))
    n = max(2, int(len(pts) * k))
    d.line(pts[:n], fill=YELLOW + (255,), width=6, joint="curve")
    return im

def frame(i):
    tt = i / FPS
    if tt < END_T:
        img = cafe(tt)
        zk = ease((tt - 3.35) / 1.2)
        z = 1.0 + .04 * ease(tt / 3.6) + .30 * zk
        img = cam(img, z, W / 2, H / 2 - 40 + 60 * zk)
        if zk > 0:   # the world dims as the thoughts take over
            dim = Image.new("RGBA", (W, H), (6, 8, 18, int(120 * zk))); img = img.convert("RGBA"); img.alpha_composite(dim)
        img = img.convert("RGBA"); img.alpha_composite(SCRIM)
        if tt > 3.6:
            k = (tt - 3.6) / .35
            paste_scaled(img, scribble(tt, ease((tt - 3.6) / 2.2)), W / 2, 760, (back(k) if k < 1 else 1) * (1 + .015 * math.sin(tt * 5)), clamp(k * 3) * (1 - ease((tt - 6.15) / .25)))
        caption(img, tt, -1, "بتضحك معاهم…", "وإنت مش هنا خالص؟", y=270, t2=-1, t_out=3.3)
        caption(img, tt, 3.48, "جسمك معاهم", "ودماغك في حتة تانية.", y=270, t2=4.78, t_out=6.2)
    else:
        k = ease((tt - END_T) / .35)
        img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt)
        yl = YEL_GLOW.copy(); yl.putalpha(yl.getchannel("A").point(lambda v: int(v * (.6 + .3 * math.sin(tt * 3)))))
        img.alpha_composite(yl, (W // 2 - yl.width // 2, 1150 - yl.height // 2))
        paste_scaled(img, MOON, W / 2, 1150 + 12 * math.sin(tt * 3), back((tt - END_T) / .4) * 1.3, k)
        caption(img, tt, END_T, "حصلك قبل كده؟", "اكتب «حصل» في الكومنتات.", y=700, t2=END_T + .2)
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


# café: murmur bed, cup clinks, muffled laughs (filtered noise bursts) that fade as the thoughts take over
mur = np.convolve(np.random.default_rng(41).standard_normal(n), np.ones(90) / 90, mode="same")
mix += mur * 2.2 * np.clip(1 - (ta - 3.6) / 1.5, .25, 1)
for tl in (.5, 1.4, 2.5):
    lb = noise(.35, 9, False); lb = np.convolve(lb, np.ones(30) / 30, mode="same") * np.abs(np.sin(np.arange(len(lb)) / SR * 2 * np.pi * 7))
    add(lb, tl, 1.2)
for tc in (.9, 2.1):
    tq = np.arange(int(.25 * SR)) / SR; add(np.sin(2 * np.pi * 2400 * tq) * np.exp(-tq * 25), tc, .08)
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
pop(3.55, .18)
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
