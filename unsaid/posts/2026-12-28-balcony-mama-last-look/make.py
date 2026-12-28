# [SHORT v2] Reel: "مامتك لما تفضل واقفة في البلكونة… لحد ما عربيتك تختفي." (setting: Cairo apartment balcony, seen from the street, then her view down the street) — 1080x1920, 30fps, 12.0s
# reveal: she is not checking you left, she is taking the last look (viewfinder on the tail lights). CTA: send it to your mom and look up next time. Hook full on frame 0.
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 12.0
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
VD = 0.2


# ---------- world: a Cairo apartment block at night, mom on the balcony, your car pulling away ----------
TAU = 2 * math.pi
def lf(n): return TAU * n / DUR
F_CARD = font(46, b"Bold"); F_CS = font(38, b"SemiBold"); F_PIN = font(44, b"Black")
T_GONE = 3.56 + VD; T_SURE = 4.88 + VD; T_LAST = 6.72 + VD; T_LOOK = 7.12 + VD
T_PLANE = 8.32 + VD; T_CARD = 8.9 + VD; T_UP = 9.72 + VD; GROUP_END = 11.45
def heart_poly(cx, cy, s):
    return [(cx + s * 16 * math.sin(t) ** 3, cy - s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in np.linspace(0, TAU, 60)]
def pill(s, fill, txt=(18, 20, 36)):
    L = text_layer(s, F_PIN, txt + (255,), False)
    bb = Image.new("RGBA", (L.width + 44, L.height + 12), (0, 0, 0, 0))
    ImageDraw.Draw(bb).rounded_rectangle([0, 0, bb.width - 1, bb.height - 1], 34, fill=fill + (255,)); bb.alpha_composite(L, (22, 6))
    return bb
rngb = np.random.default_rng(28)
FWIN = [(c, r, rngb.uniform(0, 1) < .3, rngb.uniform(0, 6.3)) for r in range(9) for c in range(4)]
STREET_Y = 1520
CAR0 = 600
def car_x(tt):
    if tt < 8.3: return CAR0 + 900 * ease((tt - .3) / 3.8)
    return CAR0
def mom(d, x, y, col, wave=0.0):
    r = 40
    d.polygon([(x - 8, y + r + 40), (x + 8, y + r + 40), (x + 50, y + r + 150), (x - 50, y + r + 150)], fill=(150, 110, 120))   # her galabeya
    d.ellipse([x - r, y - r, x + r, y + r], fill=(18, 22, 44), outline=col, width=8)
    d.line([x, y + r, x, y + r + 60], fill=col, width=9)
    d.line([x, y + r + 40, x + 60, y + r + 100], fill=col, width=9)                # hand on the railing
    a = -1.2 - .5 * math.sin(lf(14) * wave * 0 + wave * 9) if wave > 0 else 0
    if wave > 0:
        d.line([x, y + r + 40, x - 50, y - 10 - 30 * wave], fill=col, width=9)
    else:
        d.line([x, y + r + 40, x - 60, y + r + 100], fill=col, width=9)
def car(d, x, y, you=0.0):
    d.rounded_rectangle([x - 190, y - 120, x + 190, y - 20], 30, fill=(70, 78, 118))
    d.polygon([(x - 110, y - 120), (x - 70, y - 200), (x + 90, y - 200), (x + 140, y - 120)], fill=(58, 66, 104))
    d.polygon([(x - 92, y - 124), (x - 62, y - 186), (x - 4, y - 186), (x - 4, y - 124)], fill=(24, 30, 58))
    d.polygon([(x + 6, y - 124), (x + 6, y - 186), (x + 84, y - 186), (x + 124, y - 124)], fill=(24, 30, 58))
    for wx in (x - 110, x + 110):
        d.ellipse([wx - 44, y - 64, wx + 44, y + 24], fill=(14, 16, 28), outline=(90, 98, 130), width=6)
    d.rectangle([x - 196, y - 104, x - 180, y - 80], fill=(235, 70, 70))           # tail light (car drives right)
    if you > 0:                                                                     # you in the back seat window, looking up
        col = tuple(int(lerp(a, b, you)) for a, b in zip((200, 206, 230), YELLOW))
        d.ellipse([x - 70, y - 186, x - 16, y - 132], fill=(18, 22, 44), outline=col, width=6)
def outside(tt, you=0.0, wave=0.0):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, .7)
    img.alpha_composite(MOON_GLOW, (900 - 130, 380 - 130)); d = ImageDraw.Draw(img); d.ellipse([875, 355, 925, 405], fill=(235, 232, 200))
    d.rectangle([60, 520, 720, STREET_Y], fill=(22, 27, 52))
    for (c, r, on, ph) in FWIN:
        x = 100 + c * 150; y = 560 + r * 104
        if 380 <= y <= 800 and c in (1, 2): continue
        lit = on and math.sin(lf(2) * tt + ph) > -.6
        d.rectangle([x, y, x + 90, y + 66], fill=(160, 128, 66) if lit else (14, 18, 36))
    # her balcony: lit door behind, railing in front
    bx0, by0, bx1, by1 = 230, 600, 560, 860
    gl = YEL_GLOW.copy().resize((520, 520)); img.alpha_composite(gl, (395 - 260, 730 - 260)); d = ImageDraw.Draw(img)
    d.rectangle([bx0, by0, bx1, by1], fill=(120, 96, 60)); d.rectangle([bx0 + 60, by0 + 20, bx1 - 60, by1], fill=(196, 160, 96))
    mom(d, 395, 700, WHITE, wave)
    d.rectangle([bx0 - 20, by1 - 120, bx1 + 20, by1 - 104], fill=(80, 88, 124))
    for x in range(bx0 - 10, bx1 + 20, 34): d.rectangle([x, by1 - 104, x + 10, by1], fill=(58, 64, 98))
    d.rectangle([bx0 - 30, by1, bx1 + 30, by1 + 20], fill=(46, 54, 86))
    # street + lamp
    d.rectangle([0, STREET_Y, W, H], fill=(16, 18, 34)); d.rectangle([0, STREET_Y - 16, W, STREET_Y], fill=(46, 54, 86))
    for k in range(5): d.rectangle([k * 260 + 40, STREET_Y + 190, k * 260 + 160, STREET_Y + 202], fill=(60, 66, 96))
    cn = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cd = ImageDraw.Draw(cn)
    cd.polygon([(940, 1040), (780, STREET_Y + 120), (1100, STREET_Y + 120)], fill=(245, 205, 120, 40)); img.alpha_composite(cn.filter(ImageFilter.GaussianBlur(20)))
    d = ImageDraw.Draw(img); d.line([940, STREET_Y, 940, 1020], fill=(70, 78, 110), width=12); d.ellipse([920, 1010, 960, 1040], fill=(255, 230, 160))
    car(d, car_x(tt), STREET_Y + 150, you)
    return img

# her view: looking down the street from the balcony, the tail lights getting smaller
def pov(tt):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, .5)
    VX, VY = 560, 820
    d.rectangle([0, VY, W, H], fill=(14, 16, 30))
    d.polygon([(VX - 20, VY), (VX + 20, VY), (W + 300, H), (-300, H)], fill=(24, 28, 48))
    for k in range(8):
        f0 = (k / 8 + tt * .15) % 1; f1 = f0 + .04
        y0 = VY + (H - VY) * f0 ** 2; y1 = VY + (H - VY) * f1 ** 2
        w0 = 4 + 30 * f0 ** 2; d.polygon([(VX - w0, y0), (VX + w0, y0), (VX + w0 * 1.2, y1), (VX - w0 * 1.2, y1)], fill=(70, 76, 104))
    for side in (-1, 1):                                           # buildings lining the street
        for k in range(7):
            f = k / 7; x = VX + side * (60 + 900 * f ** 1.6); h = 80 + 700 * f ** 1.6
            d.rectangle([min(x, x + side * 160 * (f + .2)), VY - h, max(x, x + side * 160 * (f + .2)), VY + 20 + 300 * f], fill=(20, 25, 50))
    k = ease((tt - 4.3) / 4.2)                                     # tail lights shrinking toward the end of the street
    cy = lerp(1500, VY + 30, k); s = lerp(1.0, .08, k); cx = VX + 40 * (1 - k)
    g = glow_img(int(380 * s) + 20, int(200 * s) + 20, (235, 70, 70, 140), max(2, int(30 * s)))
    img.alpha_composite(g, (int(cx - g.width / 2), int(cy - g.height / 2))); d = ImageDraw.Draw(img)
    for sx in (-1, 1):
        d.rounded_rectangle([cx + sx * 120 * s - 26 * s, cy - 14 * s, cx + sx * 120 * s + 26 * s, cy + 14 * s], max(1, int(6 * s)), fill=(255, 90, 80))
    # her hands on the railing, foreground
    d.rectangle([0, 1640, W, 1672], fill=(80, 88, 124))
    for x in range(10, W, 70): d.rectangle([x, 1672, x + 14, H], fill=(58, 64, 98))
    for hx in (360, 720):
        d.ellipse([hx - 50, 1612, hx + 50, 1680], fill=(18, 22, 44), outline=WHITE, width=8)
        d.line([hx, 1680, hx + (hx - 540) * .3, H], fill=WHITE, width=10)
    return img, (cx, cy, s)

def pov_ui(img, tt, tl):
    cx, cy, s = tl
    if tt >= T_SURE:
        k = (tt - T_SURE) / .3; a = 1 - clamp((tt - T_LAST + .1) / .3)
        P = pill("بتتأكد إنك مشيت؟", (60, 70, 120), WHITE)
        paste_scaled(img, P, 540, 640, back(k) if k < 1 else 1, a * clamp(k * 3))
        if 5.6 + VD <= tt < T_LAST - .1:
            kk = clamp((tt - 5.6 - VD) / .15); d = ImageDraw.Draw(img)
            d.line([540 - 230 * kk, 654, 540 + 230 * kk, 626], fill=(235, 80, 70), width=12)
    if tt >= T_LOOK - .2:                                          # viewfinder locking on the tail lights
        k = clamp((tt - T_LOOK + .2) / .4); d = ImageDraw.Draw(img)
        r = lerp(260, 90, ease(k)); c = YELLOW
        for sx in (-1, 1):
            for sy in (-1, 1):
                x0, y0 = cx + sx * r, cy + sy * r * .7
                d.line([x0, y0, x0 - sx * 46, y0], fill=c, width=8); d.line([x0, y0, x0, y0 - sy * 46], fill=c, width=8)
        if k >= 1:
            kk = (tt - T_LOOK - .2) / .3
            paste_scaled(img, pill("آخر بصة", YELLOW), cx, cy - 150, back(kk) if kk < 1 else 1, clamp(kk * 3))

def seen_card(img, tt):
    if tt < T_CARD: return
    a = clamp((tt - T_CARD) / .3) * (1 - clamp((tt - GROUP_END) / .3))
    if a <= 0: return
    L = Image.new("RGBA", (880, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([0, 0, 879, 169], 46, fill=(30, 36, 66, 245), outline=(90, 100, 150, 255), width=3)
    d.ellipse([770, 45, 850, 125], fill=(220, 130, 150), outline=WHITE, width=3); T(d, (810, 85), "م", F_CARD, WHITE, anchor="mm")
    T(d, (745, 28), "ماما", F_CARD, WHITE, anchor="ra")
    seen = tt >= T_UP
    T(d, (745, 96), "اتشاف" if seen else "بعتّلها ريل", F_CS, (120, 220, 150) if seen else (220, 222, 235), anchor="ra")
    if seen:
        k = clamp((tt - T_UP - .1) / .3)
        if k > 0: d.polygon(heart_poly(90, 85, 2 * (.6 + .4 * k)), fill=YELLOW + (int(255 * k),))
    k = (tt - T_CARD) / .35
    paste_scaled(img, L, W / 2, 1220 - 60 * (1 - ease(k)), 1, a)

_sc = np.zeros((560, W, 4), np.uint8); _sc[:, :, :3] = (8, 10, 22)
_sc[:, :, 3] = (235 * np.clip(1.15 - np.linspace(0, 1, 560), 0, 1) ** 1.4).astype(np.uint8)[:, None]
SCRIM = Image.fromarray(_sc, "RGBA")
WORDS = [("مامتك",.08),("لما",.48),("تفضل",.72),("واقفة",1.08),("في",1.32),("*البلكونة…",1.4),
         ("لحد",2.56),("ما",3.0),("عربيتك",3.12),("*تختفي.",3.56),
         ("هي",4.48),("مش",4.72),("*بتتأكد",4.88),("إنك",5.36),("مشيت.",5.6),
         ("هي",6.48),("بتاخد",6.72),("*آخر",7.12),("*بصة.",7.52),
         ("ابعتها",8.32),("*لمامتك…",8.76),
         ("وبص",9.72),("*لفوق",10.0),("المرة",10.24),("الجاية.",10.52)]
GROUPS = [(0,4),(4,6),(6,10),(10,15),(15,19),(19,21),(21,25)]
F_W = font(92, b"Black")
WCACHE = {}
def word_layer(w, state):
    k = (w, state)
    if k not in WCACHE:
        key = w.startswith("*"); s = w.lstrip("*")
        if key and state == 1:
            L = text_layer(s, F_W, (18, 20, 36, 255), False)
            box = Image.new("RGBA", (L.width + 44, L.height + 14), (0, 0, 0, 0))
            ImageDraw.Draw(box).rounded_rectangle([0, 0, box.width - 1, box.height - 1], 22, fill=YELLOW + (255,))
            box.alpha_composite(L, (22, 7)); L = box
        else:
            L = text_layer(s, F_W, WHITE + (255,))
        WCACHE[k] = L
    return WCACHE[k]
def draw_group(img, tt, gi, fade=1.0, ghost=False, y=270):
    a, b = GROUPS[gi]; ws = WORDS[a:b]
    layers = [word_layer(w, 1) for w, _ in ws]
    gap = 24; tot = sum(L.width for L in layers) + gap * (len(layers) - 1)
    sc = min(1.0, 980 / tot)
    x = W / 2 + tot * sc / 2
    for (w, ws_t), L in zip(ws, layers):
        cx = x - L.width * sc / 2
        ts = ws_t + VD
        if not ghost and tt >= ts:
            k = (tt - ts) / .18
            paste_scaled(img, L, cx, y, sc * (back(k) if k < 1 else 1), clamp(k * 4) * fade)
        else:
            paste_scaled(img, word_layer(w, 0), cx, y, sc, (1.0 if gi == 0 else .42) * fade)
        x -= L.width * sc + gap * sc
def words_caption(img, tt):
    if tt >= GROUP_END:
        draw_group(img, tt, 0, clamp((tt - GROUP_END) / .25), ghost=True); return
    for gi, (a, b) in enumerate(GROUPS):
        g0 = WORDS[a][1] + VD if gi else -1.0
        g1 = (WORDS[GROUPS[gi + 1][0]][1] + VD) if gi + 1 < len(GROUPS) else GROUP_END
        if not (g0 - .05 <= tt < g1): continue
        fade = 1 - clamp((tt - (g1 - .1)) / .1) if gi + 1 == len(GROUPS) else 1
        draw_group(img, tt, gi, fade); return

def frame(i):
    tt = i / FPS
    you = clamp((tt - T_UP) / .3) * (1 - clamp((tt - GROUP_END) / .3))
    wave = clamp((tt - T_UP - .2) / .3) * (1 - clamp((tt - GROUP_END) / .3))
    if tt < 4.3:
        img = cam(outside(tt), 1.0 + .015 * tt, W / 2, H / 2 + 60).convert("RGBA")
        if tt >= T_GONE:
            k = (tt - T_GONE) / .3
            paste_scaled(img, pill("لحد ما تختفي", YELLOW), 400, 520, back(k) if k < 1 else 1, clamp(k * 3), rot=-4)
    elif tt < 4.6:
        k = ease((tt - 4.3) / .3)
        a = cam(outside(tt), lerp(1.065, 2.4, k), 395, 760, blur=8 * k)
        p, _ = pov(tt); b = cam(p, lerp(1.6, 1.0, k), W / 2, H / 2, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 8.2:
        p, tl = pov(tt)
        img = cam(p, 1.0 + .015 * (tt - 4.6), W / 2, H / 2).convert("RGBA")
        z = 1.0 + .015 * (tt - 4.6)
        tl2 = ((tl[0] - W / 2) * z + W / 2, (tl[1] - H / 2) * z + H / 2, tl[2])
        pov_ui(img, tt, tl2)
    elif tt < 8.5:
        k = ease((tt - 8.2) / .3)
        p, _ = pov(tt); a = cam(p, lerp(1.054, 1.8, k), W / 2, H / 2, blur=8 * k)
        b = cam(outside(tt), lerp(1.5, 1.0, k), W / 2, H / 2 + 60, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    else:
        img = cam(outside(tt, you, wave), 1.0, W / 2, H / 2 + 60).convert("RGBA")
        d = ImageDraw.Draw(img)
        if T_PLANE <= tt < T_PLANE + .9:
            k = ease((tt - T_PLANE) / .9)
            px, py = lerp(CAR0 - 40, 470, k), lerp(1520, 700, k) - 160 * math.sin(math.pi * k)
            d.polygon([(px - 56, py - 16), (px + 42, py - 42), (px + 22, py - 6), (px + 36, py + 36)], fill=YELLOW)
        if tt >= T_UP + .3 and tt < GROUP_END + .3:
            k = clamp((tt - T_UP - .3) / .35); a = 1 - clamp((tt - GROUP_END) / .3)
            if a > 0: d.polygon(heart_poly(395, 560, 3.2 * back(k) * a), fill=YELLOW)
        seen_card(img, tt)
    if tt >= GROUP_END:
        k = math.sin(math.pi * clamp((tt - GROUP_END) / (DUR - GROUP_END)))
        img = Image.blend(img, img.filter(ImageFilter.BoxBlur(3)), .6 * k)
        sl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sl)
        for yy in range(0, H, 8): sd.line([0, yy, W, yy], fill=(0, 0, 0, int(60 * k)))
        img.alpha_composite(sl)
    img.alpha_composite(SCRIM)
    words_caption(img, tt)
    return img.convert("RGB")

def stars(d, tt, a=1.0):
    for (x, y, r, ph, sp) in STARS:
        tw = .5 + .5 * math.sin(tt * 2.2 * sp + ph); v = int((90 + 150 * tw) * a)
        x2 = x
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

# balcony street: night air, car engine pulling away, pops, swooshes, thud, warm chord, plane, seen ding
amb = np.convolve(np.random.default_rng(57).standard_normal(n), np.ones(700) / 700, mode="same"); mix += amb * 6
eng = np.sin(2 * np.pi * (48 + 20 * np.clip((ta - .3) / 3.8, 0, 1)) * ta) * np.clip(1 - (ta - .3) / 4.5, 0, 1) * (ta > .2)
mix += eng * .05
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
def ding(tp, g=.2):
    for j, m in enumerate([88, 95]): add(piano(m, 1.0, 1.0), tp + j * .08, g)
for w_, ts in WORDS:
    if w_.startswith("*"): pop(ts + VD, .1)
add(WH, 4.25, .5); add(WH[::-1].copy(), 8.15, .4)
tq = np.arange(int(.3 * SR)) / SR; add(np.sin(2 * np.pi * 70 * tq) * np.exp(-tq * 14), 5.6 + VD, .4)
tq = np.arange(int(.08 * SR)) / SR; add(np.sin(2 * np.pi * 1400 * tq) * np.exp(-tq * 40), T_LOOK + .2, .15)
for j, m in enumerate([76, 79, 84, 88]): add(piano(m, 1.8, 1.0), T_LOOK + .25 + j * .09, .1)
add(WH[::-1].copy(), T_PLANE, .65)
ding(T_UP, .14)
add(WH[::-1].copy(), GROUP_END - .1, .5)
mix *= np.minimum(1, (DUR - ta) / .3) * np.minimum(1, ta / .05)
mix /= np.max(np.abs(mix)) + 1e-9
with wave.open(OUT + ".wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * .9 * 32767).astype(np.int16).tobytes())


p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-i", OUT + ".wav",
                      "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "19",
                      "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
for i in range(N): p.stdin.write(frame(i).tobytes())
p.stdin.close(); p.wait(); print("done", OUT)
