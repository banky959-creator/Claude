# [SHORT v2] Reel: "مامتك لما تركب جنبك في العربية وتقولك: براحة…" (setting: night drive, seen from the back seat, mama in the passenger seat) — 1080x1920, 30fps, 13.4s
# reveal: not fear of your driving (40 km/h, «مش خوف»): she still cannot believe you grew up (photos 2004 -> now). CTA: send it to your mom and tell her: I will drive you to the end of the world. Hook full on frame 0.
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 13.4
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


# ---------- world: night drive, seen from the back seat: you at the wheel, mama beside you ----------
TAU = 2 * math.pi
def lf(n): return TAU * n / DUR
CYAN = (90, 210, 230)
F_CARD = font(46, b"Bold"); F_CS = font(38, b"SemiBold"); F_PIN = font(44, b"Black"); F_SPD = font(64, b"Black")
F_CLK = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 40)
T_SLOW = 2.96 + VD; T_DRIVE = 4.44 + VD; T_GREW = 6.68 + VD; T_OLD = 5.52 + VD; T_DRIVER = 8.08 + VD
T_PLANE = 8.88 + VD; T_CARD = 9.6 + VD; T_SEEN = 10.8 + VD; T_END = 11.56 + VD; GROUP_END = 12.95
VX, VY = 540, 760
def heart_poly(cx, cy, s):
    return [(cx + s * 16 * math.sin(t) ** 3, cy - s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in np.linspace(0, TAU, 60)]
def pill(s, fill, txt=(18, 20, 36), f=None):
    L = text_layer(s, f or F_PIN, txt + (255,), False)
    bb = Image.new("RGBA", (L.width + 44, L.height + 12), (0, 0, 0, 0))
    ImageDraw.Draw(bb).rounded_rectangle([0, 0, bb.width - 1, bb.height - 1], 34, fill=fill + (255,)); bb.alpha_composite(L, (22, 6))
    return bb
def road(img, tt):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 380, W, VY], fill=(12, 15, 34))
    for k in range(12):                                            # far city lights
        x = (k * 97 + 30) % W; d.rectangle([x, VY - 40 - (k * 37) % 120, x + 50, VY], fill=(20, 25, 50))
        if k % 2: d.rectangle([x + 16, VY - 30 - (k * 37) % 100, x + 28, VY - 18 - (k * 37) % 100], fill=(170, 136, 70))
    d.rectangle([0, VY, W, 1200], fill=(18, 20, 36))
    d.polygon([(VX - 30, VY), (VX + 30, VY), (W + 400, 1200), (-400, 1200)], fill=(28, 32, 52))
    for k in range(6):                                             # dashes rushing toward us (loop-safe)
        f0 = (k / 6 + tt / DUR * 12) % 1; f1 = min(1, f0 + .06)
        y0 = VY + (1200 - VY) * f0 ** 2; y1 = VY + (1200 - VY) * f1 ** 2
        w0, w1 = 3 + 22 * f0 ** 2, 3 + 22 * f1 ** 2
        d.polygon([(VX - w0, y0), (VX + w0, y0), (VX + w1, y1), (VX - w1, y1)], fill=(200, 196, 150))
    for side in (-1, 1):                                           # streetlights passing
        for k in range(3):
            f = (k / 3 + tt / DUR * 6 + (.17 if side > 0 else 0)) % 1; e = f ** 2
            x = VX + side * (60 + 900 * e); top = VY - 40 - 600 * e
            d.line([x, VY + 300 * e, x, top], fill=(50, 56, 86), width=int(2 + 12 * e))
            g = glow_img(int(60 + 200 * e), int(60 + 200 * e), (255, 210, 140, int(40 + 80 * e)), int(10 + 20 * e))
            img.alpha_composite(g, (int(x - g.width / 2), int(top - g.height / 2))); d = ImageDraw.Draw(img)
            d.ellipse([x - 6 - 14 * e, top - 6 - 14 * e, x + 6 + 14 * e, top + 6 + 14 * e], fill=(255, 225, 170))
def cabin(tt, turn=0.0):
    img = BASE.copy(); stars(ImageDraw.Draw(img), tt, .5); road(img, tt)
    d = ImageDraw.Draw(img)
    # windshield frame, roof, dash
    d.rectangle([0, 0, W, 380], fill=(8, 10, 20)); d.polygon([(0, 380), (90, 380), (0, 1200)], fill=(8, 10, 20)); d.polygon([(W, 380), (W - 90, 380), (W, 1200)], fill=(8, 10, 20))
    d.line([90, 380, W - 90, 380], fill=(40, 46, 70), width=12)
    d.rounded_rectangle([470, 390, 610, 440], 12, fill=(30, 34, 52))   # mirror
    d.rectangle([0, 1180, W, H], fill=(12, 14, 26)); d.rounded_rectangle([20, 1150, 1060, 1290], 40, fill=(22, 26, 44))
    d.text((540, 1215), "21:40", font=F_CLK, fill=CYAN, anchor="mm")
    # your phone on the dash mount
    d.rounded_rectangle([140, 1100, 230, 1250], 14, fill=(70, 100, 190), outline=WHITE, width=3)
    # you at the wheel (left), from behind
    sway = 3 * math.sin(lf(3) * tt)
    d.arc([140, 1290, 560, 1710], 200, 340, fill=(50, 56, 84), width=24)
    hx, hy = 350 + sway, 1450
    d.arc([hx - 190, hy + 40, hx + 190, hy + 340], 200, 340, fill=WHITE, width=8)
    d.ellipse([hx - 66, hy - 66, hx + 66, hy + 66], fill=(18, 22, 44), outline=WHITE, width=9)
    # mama (right) in her headscarf, turning toward you at the end
    mx, my = 760 - 18 * turn, 1440 + 2 * math.sin(lf(4) * tt)
    scarf = tuple(int(lerp(a, b, turn)) for a, b in zip((150, 110, 130), YELLOW))
    d.arc([mx - 180, my + 50, mx + 180, my + 340], 200, 340, fill=WHITE, width=8)
    d.polygon([(mx - 86, my + 10), (mx + 86, my + 10), (mx + 120, my + 150), (mx - 120, my + 150)], fill=scarf)
    d.ellipse([mx - 80, my - 80, mx + 80, my + 70], fill=scarf, outline=WHITE, width=8)
    if turn > 0:                                                   # her face turning in profile
        d.ellipse([mx - 70 - 6, my - 16, mx - 50, my + 4], fill=(18, 22, 44))
    # her phone in her lap
    on = clamp((tt - T_CARD) / .3) * (1 - clamp((tt - GROUP_END) / .3))
    if on > 0:
        g = PHONE_GLOW.copy().resize((300, 300)); g.putalpha(g.getchannel("A").point(lambda v: int(v * on)))
        img.alpha_composite(g, (int(mx + 60 - 150), int(1640 - 150))); d = ImageDraw.Draw(img)
    d.rounded_rectangle([mx + 30, 1600, mx + 90, 1690], 10, fill=tuple(int(lerp(40, v, on)) for v in (215, 232, 255)), outline=(150, 160, 190), width=3)
    return img

def cabin_ui(img, tt):
    if T_SLOW <= tt < 4.0:                                         # her «براحة»
        k = (tt - T_SLOW) / .3; a = 1 - clamp((tt - 3.75) / .25)
        B = Image.new("RGBA", (380, 170), (0, 0, 0, 0)); bd = ImageDraw.Draw(B)
        bd.rounded_rectangle([0, 0, 379, 120], 50, fill=YELLOW + (255,)); bd.polygon([(240, 118), (290, 118), (300, 168)], fill=YELLOW + (255,))
        T(bd, (190, 22), "براحة!", font(64, b"Black"), (18, 20, 36), anchor="ma")
        paste_scaled(img, B, 640, 1240, back(k) if k < 1 else 1, a * clamp(k * 3), rot=-4)
    if T_DRIVE - .3 <= tt < 5.35:                                  # speedometer: 40 km/h
        k = (tt - T_DRIVE + .3) / .3; a = 1 - clamp((tt - 5.1) / .25)
        P = pill("٤٠ كم/س", (40, 120, 140), WHITE, F_SPD)
        paste_scaled(img, P, 540, 1060, back(k) if k < 1 else 1, a * clamp(k * 3))
        if tt >= T_DRIVE + .1:
            kk = clamp((tt - T_DRIVE - .1) / .3)
            paste_scaled(img, pill("مش خوف", (235, 80, 70), WHITE), 540, 920, (1.5 - .5 * ease(kk)) if kk < 1 else 1, clamp(kk * 2.5), rot=-6)
    if tt >= T_DRIVER and tt < 9.4:                                # ring on you at the wheel
        k = (tt - T_DRIVER) / .4; a = 1 - clamp((tt - 9.1) / .3); r = 120 * (back(k) if k < 1 else 1)
        ImageDraw.Draw(img).ellipse([350 - r, 1450 - r, 350 + r, 1450 + r], outline=YELLOW + (int(255 * a),), width=8)
    if tt >= T_END:
        k = (tt - T_END) / .3; a = 1 - clamp((tt - GROUP_END) / .3)
        paste_scaled(img, pill("لآخر الدنيا", YELLOW), VX, 960, back(k) if k < 1 else 1, a * clamp(k * 3))

# memory cards: then and now
def photo(label, kid):
    L = Image.new("RGBA", (440, 500), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rectangle([0, 0, 439, 499], fill=(236, 232, 220, 255)); d.rectangle([24, 24, 415, 400], fill=(50, 62, 104, 255))
    d.arc([60, 230, 380, 520], 200, 340, fill=(90, 100, 150, 255), width=14)      # steering wheel / seat
    if kid:                                                         # small you in the back seat, mama driving
        d.rounded_rectangle([250, 210, 380, 390], 24, fill=(80, 70, 90, 255))
        d.ellipse([285, 220, 345, 280], outline=(250, 250, 250, 255), width=6); d.line([315, 280, 315, 360], fill=(250, 250, 250, 255), width=6)
        d.ellipse([90, 120, 190, 220], fill=(150, 110, 130, 255), outline=(250, 250, 250, 255), width=6)
    else:                                                           # you at the wheel, grown
        d.ellipse([150, 110, 270, 230], outline=(250, 250, 250, 255), width=7); d.line([210, 230, 210, 360], fill=(250, 250, 250, 255), width=7)
        d.line([210, 280, 140, 330], fill=(250, 250, 250, 255), width=7); d.line([210, 280, 290, 330], fill=(250, 250, 250, 255), width=7)
    T(d, (220, 420), label, F_CARD, (40, 40, 50), anchor="ma")
    return L
P_OLD = photo("إنت • ٢٠٠٤", True); P_NOW = photo("إنت • دلوقتي", False)
def memory(tt):
    img = cabin(tt).filter(ImageFilter.BoxBlur(14)); img.alpha_composite(Image.new("RGBA", (W, H), (6, 8, 18, 150)))
    k = (tt - T_OLD) / .35
    if tt >= T_OLD: paste_scaled(img, P_OLD, 380, 900, back(k) if k < 1 else 1, clamp(k * 3), rot=-7)
    if tt >= T_GREW:
        k = (tt - T_GREW) / .35
        paste_scaled(img, P_NOW, 700, 1260, back(k) if k < 1 else 1, clamp(k * 3), rot=6)
        if k > .5:
            d = ImageDraw.Draw(img)
            d.line([470, 1050, 600, 1120], fill=YELLOW, width=10); d.polygon([(600, 1120), (560, 1124), (586, 1090)], fill=YELLOW)
    return img

def seen_card(img, tt):
    if tt < T_CARD: return
    a = clamp((tt - T_CARD) / .3) * (1 - clamp((tt - GROUP_END) / .3))
    if a <= 0: return
    L = Image.new("RGBA", (880, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([0, 0, 879, 169], 46, fill=(30, 36, 66, 245), outline=(90, 100, 150, 255), width=3)
    d.ellipse([770, 45, 850, 125], fill=(220, 130, 150), outline=WHITE, width=3); T(d, (810, 85), "م", F_CARD, WHITE, anchor="mm")
    T(d, (745, 28), "ماما", F_CARD, WHITE, anchor="ra")
    seen = tt >= T_SEEN
    T(d, (745, 96), "اتشاف" if seen else "بعتّلها ريل", F_CS, (120, 220, 150) if seen else (220, 222, 235), anchor="ra")
    if seen:
        k = clamp((tt - T_SEEN - .1) / .3)
        if k > 0: d.polygon(heart_poly(90, 85, 2 * (.6 + .4 * k)), fill=YELLOW + (int(255 * k),))
    k = (tt - T_CARD) / .35
    paste_scaled(img, L, W / 2, 620 - 60 * (1 - ease(k)), 1, a)

_sc = np.zeros((560, W, 4), np.uint8); _sc[:, :, :3] = (8, 10, 22)
_sc[:, :, 3] = (235 * np.clip(1.15 - np.linspace(0, 1, 560), 0, 1) ** 1.4).astype(np.uint8)[:, None]
SCRIM = Image.fromarray(_sc, "RGBA")
WORDS = [("مامتك",.08),("لما",.48),("تركب",.72),("جنبك",1.04),("في",1.4),("*العربية",1.48),
         ("وتقولك:",2.04),("*«براحة»…",2.96),
         ("مش",3.92),("خايفة",4.04),("من",4.32),("*سواقتك.",4.44),
         ("هي",5.36),("لسه",5.52),("مش",5.76),("*مصدقة",5.92),("إنك",6.36),("كبرت…",6.68),
         ("وبقيت",7.36),("إنت",7.68),("اللي",7.88),("*سايق.",8.08),
         ("ابعتها",8.88),("*لمامتك…",9.28),
         ("وقولها:",10.0),("*هوصلك",10.8),("لآخر",11.56),("الدنيا.",12.0)]
GROUPS = [(0,4),(4,6),(6,8),(8,12),(12,18),(18,22),(22,24),(24,28)]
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
    turn = clamp((tt - T_SEEN) / .4) * (1 - clamp((tt - GROUP_END) / .3))
    if tt < 5.1:
        img = cam(cabin(tt), 1.0 + .012 * tt, W / 2, H / 2 + 40).convert("RGBA"); cabin_ui(img, tt)
    elif tt < 5.4:
        k = ease((tt - 5.1) / .3)
        a = cam(cabin(tt), lerp(1.06, 1.8, k), W / 2, H / 2 + 40, blur=8 * k)
        b = cam(memory(tt), lerp(1.5, 1.0, k), W / 2, H / 2 + 60, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 7.75:
        img = cam(memory(tt), 1.0 + .012 * (tt - 5.4), W / 2, H / 2 + 60).convert("RGBA")
    elif tt < 8.05:
        k = ease((tt - 7.75) / .3)
        a = cam(memory(tt), lerp(1.03, 1.7, k), W / 2, H / 2 + 60, blur=8 * k)
        b = cam(cabin(tt), lerp(1.5, 1.0, k), W / 2, H / 2 + 40, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    else:
        img = cam(cabin(tt, turn), 1.0, W / 2, H / 2 + 40).convert("RGBA"); cabin_ui(img, tt)
        if T_PLANE <= tt < T_PLANE + .8:
            k = ease((tt - T_PLANE) / .8)
            px, py = lerp(185, 820, k), lerp(1100, 1600, k) - 260 * math.sin(math.pi * k)
            ImageDraw.Draw(img).polygon([(px - 56, py - 16), (px + 42, py - 42), (px + 22, py - 6), (px + 36, py + 36)], fill=YELLOW)
        if tt >= T_SEEN + .3 and tt < GROUP_END + .3:
            k = clamp((tt - T_SEEN - .3) / .35); a = 1 - clamp((tt - GROUP_END) / .3)
            if a > 0: ImageDraw.Draw(img).polygon(heart_poly(555, 1300, 2.6 * back(k) * a), fill=YELLOW)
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

# night drive: road rumble, indicator-free, pops, swooshes, thud, warm chord, plane, seen ding
rum = np.convolve(np.random.default_rng(58).standard_normal(n), np.ones(1100) / 1100, mode="same"); mix += rum * 9
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
def ding(tp, g=.2):
    for j, m in enumerate([88, 95]): add(piano(m, 1.0, 1.0), tp + j * .08, g)
for w_, ts in WORDS:
    if w_.startswith("*"): pop(ts + VD, .1)
add(WH, 5.05, .5); add(WH[::-1].copy(), 7.7, .4)
tq = np.arange(int(.3 * SR)) / SR; add(np.sin(2 * np.pi * 70 * tq) * np.exp(-tq * 14), T_DRIVE + .1, .4)
for j, m in enumerate([76, 79, 84, 88]): add(piano(m, 1.8, 1.0), T_GREW + j * .09, .1)
add(WH[::-1].copy(), T_PLANE, .65)
ding(T_SEEN, .14)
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
