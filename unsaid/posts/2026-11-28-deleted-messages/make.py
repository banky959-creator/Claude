# Reel v2: "كام مرة كتبت رسالة ومسحتها؟" — 1080x1920, 30fps, 20s, constant motion + music
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 23.0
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
        if L.width > 1000: L = L.resize((1000, int(L.height * 1000 / L.width)), Image.LANCZOS)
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
MSGS = ["وحشتني", "إنت زعلان مني؟", "ممكن نتكلم؟"]
GHOSTS = [bubble_img(m, ghost=True) for m in MSGS]
GHOSTS_Y = []
for m in MSGS:
    im = bubble_img(m, ghost=True); px = np.array(im)
    mask = px[:, :, 3] > 0
    px[mask, 0:3] = (np.array([245, 185, 66]) * 0.55 + px[mask, 0:3] * 0.45).astype(np.uint8)
    GHOSTS_Y.append(Image.fromarray(px))

# ---------- world: bedroom ----------
def stars(d, tt, a=1.0):
    for (x, y, r, ph, sp) in STARS:
        tw = .5 + .5 * math.sin(tt * 2.2 * sp + ph); v = int((90 + 150 * tw) * a)
        x2 = (x - tt * 6 * sp) % W
        d.ellipse([x2 - r, y - r, x2 + r, y + r], fill=(v, v, min(255, v + 25)))

PHONE_POS = (430, 1010)
def room(tt, clock, dim=0.0, phone_on=True, look_up=0.0, glow_flick=1.0):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, 1 - dim * .5)
    wx, wy, ww, wh = 140, 640, 360, 380
    img.alpha_composite(MOON_GLOW, (wx + 255 - MOON_GLOW.width // 2, wy + 95 - MOON_GLOW.height // 2))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([wx, wy, wx + ww, wy + wh], 14, fill=(28, 40, 82, 230), outline=(70, 90, 150), width=8)
    mx, my = wx + 255, wy + 95
    for r, c in ((52, (90, 100, 140)), (40, (235, 232, 210))): d.ellipse([mx - r, my - r, mx + r, my + r], fill=c)
    # moving cloud
    cx = wx - 120 + (tt * 25) % (ww + 240)
    for ox, oy, rr in ((0, 0, 34), (40, -14, 40), (85, 0, 32)):
        if not (wx + 10 < cx + ox - rr and cx + ox + rr < wx + ww - 10): continue
        d.ellipse([cx + ox - rr, my + 20 + oy - rr, cx + ox + rr, my + 20 + oy + rr], fill=(55, 66, 110))
    d.rounded_rectangle([wx, wy, wx + ww, wy + wh], 14, outline=(70, 90, 150), width=8)
    d.line([wx + ww // 2, wy, wx + ww // 2, wy + wh], fill=(70, 90, 150), width=8)
    d.line([wx, wy + wh // 2, wx + ww, wy + wh // 2], fill=(70, 90, 150), width=8)
    for i in range(14):
        x = wx + 25 + (i * 53) % (ww - 50); y = wy + wh // 2 + 40 + (i * 37) % (wh // 2 - 70)
        on = math.sin(tt * 1.3 + i * 2.1) > -0.6
        d.rectangle([x, y, x + 7, y + 9], fill=(240, 200, 110) if on else (60, 60, 80))
    nx, ny = 800, 1180
    d.rounded_rectangle([nx, ny, nx + 210, ny + 220], 10, fill=(32, 40, 78))
    d.rounded_rectangle([nx + 25, ny - 75, nx + 185, ny], 10, fill=(18, 12, 20))
    colon = ":" if (tt % 1) < .6 else " "
    d.text((nx + 105, ny - 38), clock.replace(":", colon), font=F_CLOCK, fill=RED, anchor="mm")
    br = 6 * math.sin(tt * 2.4)  # breathing
    d.rounded_rectangle([60, 1240, 860, 1420], 30, fill=(40, 52, 120))
    d.rounded_rectangle([60, 1400, 860, 1450], 10, fill=(26, 32, 70))
    d.rectangle([90, 1450, 120, 1520], fill=(26, 32, 70)); d.rectangle([800, 1450, 830, 1520], fill=(26, 32, 70))
    d.rounded_rectangle([90, 1190, 330, 1270], 40, fill=(70, 86, 160))
    d.rounded_rectangle([300, 1200 - br, 860, 1330], 60, fill=(66, 90, 190))
    hx, hy = 250, 1175 - br * .4 + 3 * math.sin(tt * 1.1)
    d.ellipse([hx - 70, hy - 70, hx + 70, hy + 70], fill=(18, 22, 44), outline=WHITE, width=9)
    blink = ((tt + 1.5) % 2.9) < .12
    ey = hy - 8 - 18 * look_up
    for ex in (hx - 8 + 10 * look_up, hx + 30 + 4 * look_up):
        if blink: d.line([ex - 8, ey, ex + 8, ey], fill=WHITE, width=5)
        else: d.ellipse([ex - 7, ey - 8, ex + 7, ey + 8], fill=WHITE)
    if phone_on:
        ang = 4 * math.sin(tt * 3.1)
        px, py = PHONE_POS
        ax, ay = 330, 1250
        tipx, tipy = px - 30 + ang, py + 50
        d.line([ax, ay - br, tipx, tipy], fill=WHITE, width=10)
        gl = PHONE_GLOW.copy()
        if glow_flick != 1: gl.putalpha(gl.getchannel("A").point(lambda v: int(v * glow_flick)))
        img.alpha_composite(gl, (px - gl.width // 2, py - gl.height // 2))
        ph = Image.new("RGBA", (70, 160), (0, 0, 0, 0))
        ImageDraw.Draw(ph).rounded_rectangle([0, 0, 69, 159], 12, fill=(215, 232, 255), outline=WHITE, width=3)
        ph = ph.rotate(-22 + ang, Image.BILINEAR, expand=True)
        img.alpha_composite(ph, (px - ph.width // 2, py - ph.height // 2))
    if dim > 0: img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(190 * dim))))
    return img

# ---------- world: phone screen ----------
PHASES = [  # text, start, typed, hold_end, deleted
    ("وحشتني", 3.35, 4.25, 4.5, 5.1),
    ("إنت زعلان مني؟", 5.55, 6.4, 6.9, 7.5),
    ("ممكن نتكلم؟", 7.95, 8.8, 9.25, 10.2),
]
def typed_at(tt):
    for s, a, b, c, e in PHASES:
        if a <= tt < e:
            n = len(s)
            if tt < b: return s[:int(n * (tt - a) / (b - a)) + 1], False, s
            if tt < c: return s, False, s
            return s[:max(0, n - int(n * (tt - c) / (e - c)))], True, s
    return "", False, None

PX, PY, PW, PH = 150, 560, 780, 1200
def phone_screen(tt, locked=0.0):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, .5)
    s, deleting, full = typed_at(tt)
    shake = 0
    if deleting: shake = 7 * math.sin(tt * 70)
    ox = PX + shake
    d.rounded_rectangle([ox - 8, PY - 8, ox + PW + 8, PY + PH + 8], 92, fill=(60, 80, 160, 90))
    d.rounded_rectangle([ox, PY, ox + PW, PY + PH], 84, fill=(10, 12, 22), outline=(90, 100, 150), width=6)
    sx, sy, sw, sh = ox + 22, PY + 22, PW - 44, PH - 44
    d.rounded_rectangle([sx, sy, sx + sw, sy + sh], 64, fill=(16, 22, 40))
    d.rounded_rectangle([sx + sw // 2 - 70, sy + 18, sx + sw // 2 + 70, sy + 50], 16, fill=(0, 0, 0))
    d.rectangle([sx, sy + 70, sx + sw, sy + 200], fill=(24, 32, 58))
    ax, ay = sx + sw - 90, sy + 135
    d.ellipse([ax - 45, ay - 45, ax + 45, ay + 45], fill=(70, 86, 160))
    d.ellipse([ax - 16, ay - 30, ax + 16, ay + 2], fill=(160, 175, 220))
    d.pieslice([ax - 34, ay + 2, ax + 34, ay + 60], 180, 360, fill=(160, 175, 220))
    T(d, (ax - 70, ay - 42), "…", F_NAME, WHITE, anchor="ra")
    T(d, (ax - 70, ay + 10), "آخر ظهور: من ساعتين", F_SMALL, MUTED, anchor="ra")
    def bub(y, txt, mine):
        bb = d.textbbox((0, 0), txt, font=F_CHAT, direction="rtl", language="ar"); bw = bb[2] - bb[0] + 60
        x1, x0, col = (sx + sw - 40, sx + sw - 40 - bw, (48, 70, 150)) if mine else (sx + 40 + bw, sx + 40, (38, 46, 78))
        d.rounded_rectangle([x0, y, x1, y + 96], 34, fill=col); T(d, (x1 - 30, y + 46), txt, F_CHAT, WHITE, anchor="rm")
    bub(sy + 280, "هنتكلم بعدين", True); bub(sy + 400, "تمام", False)
    T(d, (sx + sw // 2, sy + 540), "من ٣ أسابيع", F_SMALL, MUTED, anchor="mm")
    iy = sy + sh - 160
    d.rounded_rectangle([sx + 30, iy, sx + sw - 140, iy + 110], 55, fill=(30, 38, 66),
                        outline=RED if deleting else ((110, 140, 255) if s else (60, 72, 120)), width=5)
    pulse = 1 + (0.08 * math.sin(tt * 12) if s and not deleting else 0)
    r = 50 * pulse; bx, by = sx + sw - 70, iy + 55
    d.ellipse([bx - r, by - r, bx + r, by + r], fill=(70, 100, 220) if s else (40, 50, 90))
    d.polygon([(bx - 22, by), (bx + 18, by - 25), (bx + 18, by + 25)], fill=WHITE)
    right = sx + sw - 180
    if s:
        T(d, (right, iy + 55), s, F_CHAT, WHITE, anchor="rm")
        bb = d.textbbox((right, iy + 55), s, font=F_CHAT, direction="rtl", language="ar", anchor="rm"); cx = bb[0] - 8
    else:
        T(d, (right, iy + 55), "اكتب رسالة", F_CHAT, (90, 100, 140), anchor="rm"); cx = right + 8
    if (tt * 2.5) % 1 < .6: d.rectangle([cx - 3, iy + 25, cx + 2, iy + 85], fill=YELLOW)
    # keyboard
    ky = iy - 10
    # ghost bubbles flying up after each delete
    for gi, (m, a, b, c, e) in enumerate(PHASES):
        if tt >= e:
            k = (tt - e) / 1.4
            if k < 1:
                gx = sx + sw / 2 + 60 * math.sin(k * 3 + gi)
                gy = iy - 40 - ease_out(k) * 900
                paste_scaled(img, GHOSTS[gi], gx, gy, 1 - .3 * k, (1 - k) * .9, rot=8 * math.sin(k * 4 + gi))
    if locked > 0:
        a = int(255 * clamp(locked))
        d2 = ImageDraw.Draw(img); d2.rounded_rectangle([sx, sy, sx + sw, sy + sh], 64, fill=(0, 0, 0, a))
    return img

# ---------- camera ----------
def cam(img, z, cx, cy, blur=0):
    z = max(1.0, z); cw, ch = W / z, H / z
    x0 = clamp(cx - cw / 2, 0, W - cw); y0 = clamp(cy - ch / 2, 0, H - ch)
    out = img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR)
    if blur > 0.5: out = out.filter(ImageFilter.BoxBlur(blur))
    return out

def frame(i):
    tt = i / FPS
    if tt < 2.9:
        z = 1.0 + 0.05 * tt
        img = cam(room(tt, "01:47", glow_flick=.8 + .2 * math.sin(tt * 9)), z, W / 2, H / 2 + 60)
        caption(img, tt, -1, "كام مرة كتبت رسالة", "ومسحتها؟", y=300, t2=-1)
    elif tt < 3.4:
        k = ease((tt - 2.9) / .5)
        a = cam(room(tt, "01:47"), lerp(1.145, 3.2, k), lerp(W / 2, PHONE_POS[0], k), lerp(H / 2 + 60, PHONE_POS[1], k), blur=8 * k)
        b = cam(phone_screen(tt), lerp(1.8, 1.0, k), W / 2, H / 2 + 100, blur=8 * (1 - k))
        img = Image.blend(a, b, k)
        caption(img, tt, -1, "كام مرة كتبت رسالة", "ومسحتها؟", y=300, t2=-1, t_out=2.95)
    elif tt < 10.6:
        z = 1.0 + 0.012 * (tt - 3.4)
        img = cam(phone_screen(tt), z, W / 2, H / 2 + 100)
        caption(img, tt, 3.4, "كتبتها…", "ومسحتها.", y=260, t2=4.55)
    elif tt < 11.4:
        k = ease((tt - 10.6) / .8)
        a = cam(phone_screen(tt, locked=clamp((tt - 10.6) / .15)), 1.0, W / 2, H / 2 + 100)
        b = cam(room(tt, "01:52", dim=.45, phone_on=False), lerp(2.6, 1.1, k), lerp(PHONE_POS[0], W / 2, k), lerp(PHONE_POS[1], H / 2, k), blur=6 * (1 - k))
        img = Image.blend(a, b, ease((tt - 10.75) / .5))
        caption(img, tt, 3.4, "كتبتها…", "ومسحتها.", y=260, t2=4.55, t_out=10.6)
    elif tt < 20.0:
        look = ease((tt - 14.3) / .8)
        z = 1.1 - 0.01 * (tt - 11.4)
        img = room(tt, "01:52" if tt < 16 else "01:53", dim=.45, phone_on=False, look_up=look)
        gold = ease((tt - 17.0) / 1.0)
        if gold > 0:
            yl = YEL_GLOW.copy(); yl.putalpha(yl.getchannel("A").point(lambda v: int(v * gold)))
            img.alpha_composite(yl, (480 - yl.width // 2, 880 - yl.height // 2))
        for gi in range(3):
            k = ease_out((tt - 14.2 - gi * .35) / 1.2)
            if k <= 0: continue
            ang = tt * .6 + gi * 2.1
            gx = 500 + 190 * math.cos(ang) * (1 - .5 * gold)
            gy = 860 + 110 * math.sin(ang) - 40 * gi * (1 - gold)
            gy = lerp(1150, gy, k)
            src = GHOSTS_Y[gi] if gold > .5 else GHOSTS[gi]
            paste_scaled(img, src, gx, gy, .75 + .1 * math.sin(tt * 2 + gi), .9 * k, rot=5 * math.sin(tt * 1.5 + gi))
        img = cam(img, z, W / 2, H / 2 - 60)
        caption(img, tt, 10.9, "وقفلت الشاشة…", "كأنك مكتبتش حاجة.", y=300, t2=12.55, t_out=14.05)
        caption(img, tt, 14.3, "مش كل رسالة اتمسحت", "كانت مش مهمة.", y=300, t2=15.6, t_out=16.75)
        caption(img, tt, 16.95, "ساعات كانت", "أهم حاجة عندك.", y=300, t2=18.1, t_out=19.8)
    else:
        k = ease((tt - 20.0) / .5)
        img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt)
        yl = YEL_GLOW.copy(); yl.putalpha(yl.getchannel("A").point(lambda v: int(v * (.6 + .3 * math.sin(tt * 3)))))
        img.alpha_composite(yl, (W // 2 - yl.width // 2, 1180 - yl.height // 2))
        paste_scaled(img, GHOSTS_Y[0], W / 2, 1180 + 15 * math.sin(tt * 2.5), back((tt - 20.1) / .5) * 1.1, k)
        caption(img, tt, 20.05, "ابعتها للي", "كتبتله ومسحت.", y=720, t2=20.35)
        paste_scaled(img, text_layer("the.unsaid.eg@", F_HANDLE, MUTED + (255,), False), W / 2, 1420, 1, ease((tt - 20.8) / .4))
    return img.convert("RGB")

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
t = 3.4
while t < 20.0:
    k = int(round((t - 3.4) / beat)) % 4
    if k in (0, 2): add(KICK, t, .55)
    if k in (1, 3): add(SNARE, t, .28)
    add(HAT, t, .2); add(HAT, t + beat / 2, .12)
    t += beat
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
for tw in (2.85, 10.6, 19.9): add(WH, tw, .9)
clickrng = np.random.default_rng(3)
for s, a, b, c, e in PHASES:
    L = len(s)
    for k in range(L):
        for tk in (a + (b - a) * k / L, c + (e - c) * k / L):
            cl = clickrng.standard_normal(int(.035 * SR)) * np.exp(-np.arange(int(.035 * SR)) / (.004 * SR))
            add(cl, tk, .35)
add(noise(.08, 60, False), 10.6, .9)  # lock click
for tp in (20.05, 20.35):  # pops
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, .25)
# shimmer when bubbles turn gold
for j, m in enumerate([84, 88, 91, 96]): add(piano(m, 2.0, .12), 17.0 + j * .09)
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
