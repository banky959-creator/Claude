# [STORY] Reel: "بتعرف تخلّي صوتك عادي… وإنت مش عادي خالص؟" (setting: car parked in the rain, mum calling) — 1080x1920, 30fps, 14s, constant motion + music
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 14.0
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



# ---------- world: car parked on a rainy street, mum calling ----------
CYAN = (90, 210, 230); GREEN = (70, 200, 110)
rngr = np.random.default_rng(11)
DROPS = [(rngr.uniform(90, 990), rngr.uniform(520, 1130), rngr.uniform(5, 13), rngr.uniform(0, 17)) for _ in range(170)]
STREAKS = [(rngr.uniform(100, 980), rngr.uniform(0, 1), rngr.uniform(60, 160), rngr.uniform(.4, 1)) for _ in range(40)]
BOKEH = [(rngr.uniform(0, W), rngr.uniform(700, 1100), rngr.uniform(18, 46), rngr.uniform(10, 60) * rngr.choice([-1, 1]),
          [(255, 190, 110), (255, 80, 70), (120, 160, 255), (240, 230, 200)][int(rngr.integers(0, 4))]) for _ in range(26)]
def windshield_mask():
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon([(70, 1150), (1010, 1150), (930, 520), (150, 520)], fill=255)
    return m
WS_MASK = windshield_mask()
WIPE_PERIOD = 1.5
CALL_IN, ANSWER, HANG, END_T = 0.8, 4.7, 8.55, 12.0
F_BN = font(40, b"Bold"); F_BT = font(42, b"Regular"); F_BIG = font(84, b"Bold")
F_TIMER = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 54)

def banner_img():
    im = Image.new("RGBA", (860, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 859, 149], 40, fill=(30, 36, 60, 240), outline=(80, 95, 150, 255), width=2)
    d.ellipse([755, 35, 835, 115], fill=(200, 120, 140, 255))
    d.text((735, 48), "ماما", font=F_BN, fill=WHITE, direction="rtl", language="ar", anchor="rm")
    d.text((735, 104), "مكالمة واردة…", font=F_BT, fill=(200, 205, 225), direction="rtl", language="ar", anchor="rm")
    for k, c in enumerate(((235, 70, 70), GREEN)):
        d.ellipse([40 + k * 100, 40, 110 + k * 100, 110], fill=c + (255,))
    return im
BANNER = banner_img()

def outside(tt):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, .5)
    d.rectangle([0, 980, W, 1150], fill=(16, 18, 34))           # wet road
    for (x, y, r, v, col) in BOKEH:                                # blurred city lights drifting by
        xx = (x + tt * v) % (W + 200) - 100
        g = glow_img(int(r * 2), int(r * 2), col + (110,), int(r * .6))
        img.alpha_composite(g, (int(xx - g.width / 2), int(y - g.height / 2)))
        if y > 960: img.alpha_composite(g.resize((g.width, g.height // 3)), (int(xx - g.width / 2), int(2 * 1000 - y)))
    d = ImageDraw.Draw(img)
    # traffic light on the corner
    d.line([880, 1150, 880, 640], fill=(50, 56, 86), width=12); d.rounded_rectangle([850, 560, 910, 720], 14, fill=(26, 30, 50))
    ph = (tt / 4) % 1; lit = 0 if ph < .45 else (1 if ph < .55 else 2)
    for k, c in enumerate(((235, 70, 70), (245, 185, 66), GREEN)):
        d.ellipse([862, 572 + k * 48, 898, 608 + k * 48], fill=c if k == lit else tuple(v // 5 for v in c))
    for k in range(80):
        x = (k * 97 + tt * 40) % W; y = (k * 211 + tt * 900) % 700 + 480
        d.line([x, y, x - 6, y + 28], fill=(110, 130, 170), width=2)
    return img

def car(tt):
    wipers = tt < HANG + .4
    view = outside(tt)
    glass = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(glass)
    since_off = max(0.0, tt - HANG - .4)
    for (x, y, r, t0) in DROPS:
        if wipers and t0 > 2.0: continue
        if not wipers and t0 > 2.0 + since_off * 3: continue
        g.ellipse([x - r, y - r * 1.2, x + r, y + r * 1.2], fill=(170, 190, 230, 70), outline=(210, 225, 255, 110))
    if not wipers:
        for (x, ph, ln, sp) in STREAKS:
            y = 520 + ((ph + since_off * sp * .25) % 1) * 640
            g.line([x, y, x + 2, y + ln * min(1, since_off / 2)], fill=(190, 210, 245, 90), width=3)
    view.alpha_composite(glass)
    if wipers:
        ang = math.sin(math.pi * (tt % WIPE_PERIOD) / WIPE_PERIOD) * 95; d = ImageDraw.Draw(view)
        for px in (300, 640):
            a = math.radians(180 - ang); d.line([px, 1150, px + 420 * math.cos(a), 1150 - 420 * math.sin(a)], fill=(95, 100, 130), width=14)
    cabin = Image.new("RGBA", (W, H), (8, 10, 20, 255)); cabin.paste(view, (0, 0), WS_MASK)
    d = ImageDraw.Draw(cabin)
    d.polygon([(70, 1150), (1010, 1150), (930, 520), (150, 520)], outline=(40, 46, 70), width=14)
    d.rectangle([0, 1150, W, H], fill=(14, 16, 28)); d.rounded_rectangle([40, 1130, 1040, 1220], 30, fill=(22, 26, 44))
    colon = ":" if (tt % 1) < .6 else " "
    d.text((780, 1176), "01" + colon + "12", font=F_CLOCK, fill=CYAN, anchor="mm")
    # driver from behind; after the call his head drops onto the wheel
    drop = ease((tt - 10.0) / .9)
    sway = 4 * math.sin(tt * 1.3) * (1 - drop)
    d.arc([180, 1250, 660, 1730], 200, 340, fill=(50, 56, 84), width=24)
    hx, hy = 420 + sway, 1430 + 5 * math.sin(tt * 2.2) + 90 * drop
    d.arc([hx - 190, hy + 60 - 60 * drop, hx + 190, hy + 360 - 60 * drop], 200, 340, fill=WHITE, width=8)
    r = 70 - 6 * drop
    d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=(18, 22, 44), outline=WHITE, width=9)
    d.arc([hx - r, hy - r, hx + r, hy + r], 200, 340, fill=(60, 66, 100), width=14)
    on = 1.0 if CALL_IN < tt < HANG + .3 else (.35 if tt >= HANG + .3 else 0.0)
    if on > 0:
        gl = PHONE_GLOW.copy(); gl.putalpha(gl.getchannel("A").point(lambda v: int(v * on * (0.8 + .2 * math.sin(tt * 9)))))
        cabin.alpha_composite(gl, (700 - gl.width // 2, 1500 - gl.height // 2)); d = ImageDraw.Draw(cabin)
        d.rounded_rectangle([650, 1420, 750, 1600], 16, fill=tuple(int(v * on) for v in (215, 232, 255)), outline=WHITE, width=3)
    else:
        d.rounded_rectangle([650, 1420, 750, 1600], 16, fill=(30, 32, 44), outline=(60, 64, 90), width=3)
    if CALL_IN < tt < 3.0:
        k = (tt - CALL_IN) / .35
        paste_scaled(cabin, BANNER, W / 2, 640 + 6 * math.sin(tt * 6), back(k) * .95, clamp(k * 3))
    return cabin

LINES = [("أيوه يا ماما!", 5.15), ("أنا تمام والله", 6.05), ("لا لا أكلت، متقلقيش", 6.95), ("يلا… سلام", 7.85)]
PX, PY, PW, PH = 150, 560, 780, 1200
def call_screen(tt):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, .5)
    d.rounded_rectangle([PX - 8, PY - 8, PX + PW + 8, PY + PH + 8], 92, fill=(60, 80, 160, 90))
    d.rounded_rectangle([PX, PY, PX + PW, PY + PH], 84, fill=(10, 12, 22), outline=(90, 100, 150), width=6)
    sx, sy, sw, sh = PX + 22, PY + 22, PW - 44, PH - 44
    d.rounded_rectangle([sx, sy, sx + sw, sy + sh], 64, fill=(18, 22, 42))
    d.rounded_rectangle([sx + sw // 2 - 70, sy + 18, sx + sw // 2 + 70, sy + 50], 16, fill=(0, 0, 0))
    cx, cy = sx + sw // 2, sy + 200
    ringing = tt < ANSWER
    if ringing:   # pulse rings
        for j in range(3):
            u = ((tt * .9) + j / 3) % 1; rr = 95 + 120 * u
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(200, 120, 140, int(160 * (1 - u))), width=4)
    d.ellipse([cx - 95, cy - 95, cx + 95, cy + 95], fill=(200, 120, 140))
    d.ellipse([cx - 34, cy - 60, cx + 34, cy + 8], fill=(250, 220, 228)); d.pieslice([cx - 70, cy + 6, cx + 70, cy + 120], 180, 360, fill=(250, 220, 228))
    T(d, (cx, cy + 115), "ماما", F_BIG, WHITE, anchor="ma")
    if ringing:
        T(d, (cx, cy + 250), "مكالمة واردة…", F_SMALL, MUTED, anchor="ma")
        # breathing circle before answering
        if tt > 3.3:
            b = .5 + .5 * math.sin((tt - 3.3) * 2.6 - math.pi / 2)
            rr = 70 + 90 * b
            d.ellipse([cx - rr, sy + 720 - rr, cx + rr, sy + 720 + rr], outline=YELLOW + (int(200),), width=5)
            T(d, (cx, sy + 720), "نفس…", F_NAME, YELLOW, anchor="mm")
        for k, (c, bx) in enumerate((((235, 70, 70), sx + 170), (GREEN, sx + sw - 170))):
            pr = 70 * (1 + (.08 * math.sin(tt * 10) if k == 1 else 0))
            d.ellipse([bx - pr, sy + sh - 200 - pr, bx + pr, sy + sh - 200 + pr], fill=c)
            d.rounded_rectangle([bx - 32, sy + sh - 212, bx + 32, sy + sh - 188], 10, fill=WHITE)
    else:
        secs = int((tt - ANSWER) * 22) if tt < HANG else int((HANG - ANSWER) * 22)
        d.text((cx, cy + 240), f"{secs // 60:02d}:{secs % 60:02d}", font=F_TIMER, fill=GREEN if tt < HANG else MUTED, anchor="ma")
        if tt >= HANG: T(d, (cx, cy + 310), "انتهت المكالمة", F_SMALL, MUTED, anchor="ma")
        for j, (s, t0) in enumerate(LINES):
            if tt >= t0:
                k = (tt - t0) / .3
                paste_scaled(img, BUB[j], sx + sw - 40 - BUB[j].width / 2, sy + 630 + j * 95, back(k) if k < 1 else 1, clamp(k * 3))
        d = ImageDraw.Draw(img)
        bx = cx; d.ellipse([bx - 60, sy + sh - 170, bx + 60, sy + sh - 50], fill=(235, 70, 70) if tt < HANG else (70, 50, 60))
        d.rounded_rectangle([bx - 30, sy + sh - 122, bx + 30, sy + sh - 98], 10, fill=WHITE)
    return img
BUB = [bubble_img(s, mine=True) for s, _ in LINES]

PHONE_SPOT = (700, 1510)
def frame(i):
    tt = i / FPS
    if tt < 2.7:
        img = cam(car(tt), 1.0 + .05 * tt, W / 2, H / 2).convert("RGBA"); img.alpha_composite(SCRIM)
        caption(img, tt, -1, "بتعرف تخلّي صوتك عادي…", "وإنت مش عادي خالص؟", y=270, t2=-1)
    elif tt < 3.2:
        k = ease((tt - 2.7) / .5)
        a = cam(car(tt), lerp(1.135, 3.4, k), lerp(W / 2, PHONE_SPOT[0], k), lerp(H / 2, PHONE_SPOT[1], k), blur=8 * k)
        b = cam(call_screen(tt), lerp(1.8, 1.0, k), W / 2, H / 2 + 100, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA"); img.alpha_composite(SCRIM)
        caption(img, tt, -1, "بتعرف تخلّي صوتك عادي…", "وإنت مش عادي خالص؟", y=270, t2=-1, t_out=2.72)
    elif tt < 8.9:
        img = cam(call_screen(tt), 1.0 + .012 * (tt - 3.2), W / 2, H / 2 + 100).convert("RGBA")
        caption(img, tt, 3.3, "بتاخد نفس…", "وترد بصوت عادي خالص.", y=260, t2=4.75, t_out=6.6)
        caption(img, tt, 6.7, "وإنت من دقيقة", "كنت بتعيط في العربية.", y=260, t2=7.3, t_out=8.75)
    elif tt < 9.4:
        k = ease((tt - 8.9) / .5)
        a = cam(call_screen(tt), lerp(1.07, 1.8, k), W / 2, H / 2 + 100, blur=8 * k)
        b = cam(car(tt), lerp(3.4, 1.1, k), lerp(PHONE_SPOT[0], W / 2, k), lerp(PHONE_SPOT[1], H / 2, k), blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < END_T:
        img = cam(car(tt), 1.1 + .03 * (tt - 9.4), W / 2, H / 2 + 60).convert("RGBA"); img.alpha_composite(SCRIM)
        caption(img, tt, 9.5, "وبعد ما تقفل…", "بترجع زي ما كنت.", y=270, t2=10.9, t_out=11.8)
    else:
        k = ease((tt - END_T) / .35)
        img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt)
        yl = YEL_GLOW.copy(); yl.putalpha(yl.getchannel("A").point(lambda v: int(v * (.6 + .3 * math.sin(tt * 3)))))
        img.alpha_composite(yl, (W // 2 - yl.width // 2, 1150 - yl.height // 2))
        paste_scaled(img, MOON, W / 2, 1150 + 12 * math.sin(tt * 3), back((tt - END_T) / .4) * 1.3, k)
        caption(img, tt, END_T, "إنت كمان بتعمل كده؟", "اكتب «أنا» في الكومنتات.", y=700, t2=END_T + .2)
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


# car: rain on the roof, wiper thumps, ringtone until he answers, hang-up tone, pops
rain = np.random.default_rng(41).standard_normal(n); rain = rain - np.convolve(rain, np.ones(8) / 8, mode="same")
mix += rain * .5 * np.where(ta > HANG + .4, 1.4, 1.0)
tq = np.arange(int(.18 * SR)) / SR; thump = np.sin(2 * np.pi * 70 * tq) * np.exp(-tq * 25)
t0w = 0.0
while t0w < HANG + .4: add(thump, t0w + WIPE_PERIOD * .5, .5); add(thump, t0w + WIPE_PERIOD, .5); t0w += WIPE_PERIOD
def tone(f, dur, g):
    tq = np.arange(int(dur * SR)) / SR; return g * (np.sin(2 * np.pi * f * tq) + .4 * np.sin(2 * np.pi * f * 2 * tq)) * np.minimum(1, tq / .01) * np.minimum(1, (dur - tq) / .02)
tr = CALL_IN
while tr < ANSWER - .2:
    add(tone(880, .12, .1), tr); add(tone(1175, .12, .1), tr + .15); add(tone(880, .12, .1), tr + .3); tr += 1.4
for k in range(3): add(tone(480, .14, .08), HANG + k * .2)
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
for s, t0 in LINES: pop(t0, .12)
for tp in (3.3, 4.75, 6.7, 7.3, 9.5, 10.9): pop(tp, .14)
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
