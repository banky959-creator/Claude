# [SHORT] Reel: "بتفتح الشات… وتلاقيه «متصل الآن»؟" (setting: balcony at night, apartment block across) — 1080x1920, 30fps, 9s, constant motion + music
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



# ---------- world: balcony at night, apartment block across ----------
GREEN = (70, 200, 110)
END_T = 7.4
rngw = np.random.default_rng(5)
COLS = list(range(120, 1000, 110)); ROWS = list(range(470, 1060, 115))
WIN = {(c, r): (rngw.random() < .4, rngw.uniform(0, 6.3)) for c in range(len(COLS)) for r in range(len(ROWS))}
def stick(d, x, y, col, look_down=0.0, r=66):
    d.ellipse([x - r, y - r, x + r, y + r], fill=(18, 22, 44), outline=col, width=9)
    ey = 14 * look_down
    for ox in (-22, 22): d.ellipse([x + ox - 8, y - 8 + ey - 9, x + ox + 8, y - 8 + ey + 9], fill=col)
    neck = y + r
    d.line([x, neck, x, neck + 250], fill=col, width=10)
    d.line([x, neck + 60, x - 70, neck + 190], fill=col, width=10); d.line([x - 70, neck + 190, x - 10, neck + 215], fill=col, width=10)
    d.line([x, neck + 60, x + 70, neck + 190], fill=col, width=10); d.line([x + 70, neck + 190, x + 10, neck + 215], fill=col, width=10)
    d.line([x, neck + 250, x - 60, neck + 300], fill=col, width=10); d.line([x - 60, neck + 300, x - 70, neck + 470], fill=col, width=10)
    d.line([x, neck + 250, x + 60, neck + 300], fill=col, width=10); d.line([x + 60, neck + 300, x + 70, neck + 470], fill=col, width=10)
    return (x, neck + 205)

def balcony(tt):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, .8)
    # apartment block across the street, windows switching on/off
    d.rectangle([60, 420, 1020, 1200], fill=(22, 27, 52))
    for (c, r), (lit, ph) in WIN.items():
        x, y = COLS[c], ROWS[r]
        on = lit and math.sin(tt * .8 + ph * 2) > -.4
        d.rectangle([x, y, x + 60, y + 72], fill=(150, 118, 60) if on else (36, 42, 72))
        d.rectangle([x - 6, y + 72, x + 66, y + 80], fill=(30, 36, 64))
    # our balcony: floor, plant, chair, the figure with the phone, tea on the ledge
    d.rectangle([0, 1200, W, H], fill=(14, 17, 34))
    d.rectangle([0, 1180, W, 1210], fill=(44, 50, 84))
    fx, fy = 470, 1040 + 3 * math.sin(tt * 1.4)
    d.rectangle([fx - 120, 1330, fx + 120, 1350], fill=(70, 60, 54)); d.line([fx - 100, 1350, fx - 100, 1560], fill=(70, 60, 54), width=10)
    d.line([fx + 100, 1350, fx + 100, 1560], fill=(70, 60, 54), width=10); d.rectangle([fx - 120, 1150, fx + 120, 1170], fill=(70, 60, 54))
    gl = PHONE_GLOW.copy(); img.alpha_composite(gl, (int(fx - gl.width / 2), int(fy + 271 - gl.height / 2))); d = ImageDraw.Draw(img)
    hx, hy = stick(d, fx, fy - 60, WHITE, look_down=1.0)
    d.rounded_rectangle([hx - 22, hy - 30, hx + 22, hy + 30], 8, fill=(215, 232, 255), outline=WHITE, width=3)
    # railing in front
    d.rectangle([0, 1440, W, 1462], fill=(80, 88, 124))
    for bx in range(20, W, 70): d.rectangle([bx, 1462, bx + 14, 1760], fill=(58, 64, 98))
    d.rectangle([0, 1760, W, 1790], fill=(80, 88, 124))
    # tea glass on the ledge, steaming
    tx = 860
    d.polygon([(tx - 30, 1370), (tx + 30, 1370), (tx + 24, 1440), (tx - 24, 1440)], fill=(200, 140, 90, 255)); d.rectangle([tx - 30, 1366, tx + 30, 1376], fill=(230, 230, 235))
    for k in range(3):
        sx = tx - 12 + 12 * k + 8 * math.sin(tt * 2 + k); sy = 1350 - ((tt * 40 + k * 30) % 90)
        d.ellipse([sx - 6, sy - 6, sx + 6, sy + 6], fill=(220, 220, 230, 90))
    # plant pot
    d.polygon([(150, 1370), (230, 1370), (215, 1440), (165, 1440)], fill=(120, 72, 50))
    for k in range(5):
        a = -1.2 + k * .6 + .08 * math.sin(tt * 1.5 + k)
        d.line([190, 1372, 190 + 90 * math.sin(a), 1372 - 90 * math.cos(a)], fill=(80, 140, 90), width=8)
    return img

# ---------- phone: his chat, he's online ----------
OFFLINE_T = 5.55
TYPE = ("إزيك", 3.55, 3.85, 4.05, 4.4)    # types a word, then deletes it
def typed_at(tt):
    s, a, b, c, e = TYPE
    if a <= tt < e:
        n = len(s)
        if tt < b: return s[:int(n * (tt - a) / (b - a)) + 1], False
        if tt < c: return s, False
        return s[:max(0, n - int(n * (tt - c) / (e - c)))], True
    return "", False
PX, PY, PW, PH = 150, 560, 780, 1200
def phone_screen(tt):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, .5)
    s, deleting = typed_at(tt)
    ox = PX
    d.rounded_rectangle([ox - 8, PY - 8, ox + PW + 8, PY + PH + 8], 92, fill=(60, 80, 160, 90))
    d.rounded_rectangle([ox, PY, ox + PW, PY + PH], 84, fill=(10, 12, 22), outline=(90, 100, 150), width=6)
    sx, sy, sw, sh = ox + 22, PY + 22, PW - 44, PH - 44
    d.rounded_rectangle([sx, sy, sx + sw, sy + sh], 64, fill=(16, 22, 40))
    d.rounded_rectangle([sx + sw // 2 - 70, sy + 18, sx + sw // 2 + 70, sy + 50], 16, fill=(0, 0, 0))
    d.rectangle([sx, sy + 70, sx + sw, sy + 200], fill=(24, 32, 58))
    ax, ay = sx + sw - 90, sy + 135
    d.ellipse([ax - 45, ay - 45, ax + 45, ay + 45], fill=(70, 86, 160))
    d.ellipse([ax - 16, ay - 30, ax + 16, ay + 2], fill=(160, 175, 220)); d.pieslice([ax - 34, ay + 2, ax + 34, ay + 60], 180, 360, fill=(160, 175, 220))
    T(d, (ax - 70, ay - 42), "يوسف", F_NAME, WHITE, anchor="ra")
    online = tt < OFFLINE_T
    if online:
        pr = 9 + 3 * math.sin(tt * 6)
        d.ellipse([ax + 22 - pr, ay + 28 - pr, ax + 22 + pr, ay + 28 + pr], fill=GREEN, outline=(24, 32, 58), width=3)
        T(d, (ax - 70, ay + 10), "متصل الآن", F_SMALL, GREEN, anchor="ra")
    else:
        T(d, (ax - 70, ay + 10), "آخر ظهور: الآن", F_SMALL, MUTED, anchor="ra")
    def bub(y, txt, mine):
        bb = d.textbbox((0, 0), txt, font=F_CHAT, direction="rtl", language="ar"); bw = bb[2] - bb[0] + 60
        x1, x0, col = (sx + sw - 40, sx + sw - 40 - bw, (48, 70, 150)) if mine else (sx + 40 + bw, sx + 40, (38, 46, 78))
        d.rounded_rectangle([x0, y, x1, y + 96], 34, fill=col); T(d, (x1 - 30, y + 46), txt, F_CHAT, WHITE, anchor="rm")
    bub(sy + 280, "هنتكلم بعدين", True); bub(sy + 400, "أكيد", False)
    T(d, (sx + sw // 2, sy + 540), "من ٣ أسابيع", F_SMALL, MUTED, anchor="mm")
    iy = sy + sh - 160
    d.rounded_rectangle([sx + 30, iy, sx + sw - 140, iy + 110], 55, fill=(30, 38, 66),
                        outline=RED if deleting else ((110, 140, 255) if s else (60, 72, 120)), width=5)
    bx, by = sx + sw - 70, iy + 55
    d.ellipse([bx - 50, by - 50, bx + 50, by + 50], fill=(70, 100, 220) if s else (40, 50, 90))
    d.polygon([(bx - 22, by), (bx + 18, by - 25), (bx + 18, by + 25)], fill=WHITE)
    right = sx + sw - 180
    if s:
        T(d, (right, iy + 55), s, F_CHAT, WHITE, anchor="rm")
        bb = d.textbbox((right, iy + 55), s, font=F_CHAT, direction="rtl", language="ar", anchor="rm"); cx = bb[0] - 8
    else:
        T(d, (right, iy + 55), "اكتب رسالة", F_CHAT, (90, 100, 140), anchor="rm"); cx = right + 8
    if (tt * 2.5) % 1 < .6: d.rectangle([cx - 3, iy + 25, cx + 2, iy + 85], fill=YELLOW)
    return img

PHONE_SPOT = (470, 1040 - 60 + 66 + 205)
def frame(i):
    tt = i / FPS
    if tt < 2.3:
        img = cam(balcony(tt), 1.0 + .05 * tt, W / 2, H / 2 + 60).convert("RGBA"); img.alpha_composite(SCRIM)
        caption(img, tt, -1, "بتفتح الشات…", "وتلاقيه «متصل الآن»؟", y=270, t2=-1)
    elif tt < 2.8:
        k = ease((tt - 2.3) / .5)
        a = cam(balcony(tt), lerp(1.115, 3.4, k), lerp(W / 2, PHONE_SPOT[0], k), lerp(H / 2 + 60, PHONE_SPOT[1], k), blur=8 * k)
        b = cam(phone_screen(tt), lerp(1.8, 1.0, k), W / 2, H / 2 + 100, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA"); img.alpha_composite(SCRIM)
        caption(img, tt, -1, "بتفتح الشات…", "وتلاقيه «متصل الآن»؟", y=270, t2=-1, t_out=2.35)
    elif tt < END_T:
        img = cam(phone_screen(tt), 1.0 + .015 * (tt - 2.8), W / 2, H / 2 + 100).convert("RGBA")
        caption(img, tt, 2.9, "ومستني هو اللي يبدأ…", "وهو كمان مستنيك.", y=260, t2=4.8, t_out=7.15)
    else:
        k = ease((tt - END_T) / .35)
        img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt)
        yl = YEL_GLOW.copy(); yl.putalpha(yl.getchannel("A").point(lambda v: int(v * (.6 + .3 * math.sin(tt * 3)))))
        img.alpha_composite(yl, (W // 2 - yl.width // 2, 1150 - yl.height // 2))
        paste_scaled(img, MOON, W / 2, 1150 + 12 * math.sin(tt * 3), back((tt - END_T) / .4) * 1.3, k)
        caption(img, tt, END_T, "مستني حد يبدأ؟", "اكتب «أنا» في الكومنتات.", y=700, t2=END_T + .2)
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


# balcony: distant street bed, a car horn far away, typing clicks, delete buzz, the "offline" blip, pops
bed = np.convolve(np.random.default_rng(41).standard_normal(n), np.ones(200) / 200, mode="same")
mix += bed * 2.6
def tone(f, dur, g):
    tq = np.arange(int(dur * SR)) / SR; return g * np.sin(2 * np.pi * f * tq) * np.minimum(1, tq / .01) * np.minimum(1, (dur - tq) / .05)
add(tone(420, .35, .03), 1.1); add(tone(420, .2, .03), 1.55)
CLICK = noise(.03, 160) * .5
s_, a_, b_, c_, e_ = TYPE
for j in range(len(s_)): add(CLICK, a_ + (b_ - a_) * j / len(s_), .5); add(CLICK, c_ + (e_ - c_) * j / len(s_), .35)
tq = np.arange(int(.3 * SR)) / SR; add(np.sign(np.sin(2 * np.pi * 90 * tq)) * np.exp(-tq * 8) * .2, c_)
add(tone(660, .12, .08), OFFLINE_T); add(tone(440, .18, .08), OFFLINE_T + .13)
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
for tp in (2.9, 4.8): pop(tp, .16)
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
