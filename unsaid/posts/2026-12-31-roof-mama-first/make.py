# [STORY v2] Reel: "ليلة راس السنة… مامتك تقولك: انزل اتبسط مع صحابك." (setting: NYE rooftop with friends; mama at her lit window across town) — 1080x1920, 30fps, 20.3s
# head fake: does not care? will sleep early? -> no: at 00:00 she is awake, phone in hand, waiting for your message before anyone. CTA: send it to your mom: كل سنة وإنتي أول حد. Hook full on frame 0.
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 20.3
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


# ---------- world: New Year's Eve on a Cairo rooftop with friends; mama at her window across town ----------
TAU = 2 * math.pi
def lf(n): return TAU * n / DUR
F_CARD = font(46, b"Bold"); F_CS = font(38, b"SemiBold"); F_PIN = font(44, b"Black"); F_BEAT = font(30, b"Black")
F_CLK = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 110)
T_SAY = 2.933 + VD; T_CARE = 5.12 + VD; T_SLEEP = 6.52 + VD; T_NO = 8.24 + VD
T_TWELVE = 9.6 + VD; T_AWAKE = 11.32 + VD; T_WAIT = 13.16 + VD; T_FIRST = 14.36 + VD
T_PLANE = 15.52 + VD; T_CARD = 16.3 + VD; T_SEEN = 18.52 + VD; GROUP_END = 19.8
ROOF = 1500
def heart_poly(cx, cy, s):
    return [(cx + s * 16 * math.sin(t) ** 3, cy - s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in np.linspace(0, TAU, 60)]
def pill(s, fill, txt=(18, 20, 36)):
    L = text_layer(s, F_PIN, txt + (255,), False)
    bb = Image.new("RGBA", (L.width + 44, L.height + 12), (0, 0, 0, 0))
    ImageDraw.Draw(bb).rounded_rectangle([0, 0, bb.width - 1, bb.height - 1], 34, fill=fill + (255,)); bb.alpha_composite(L, (22, 6))
    return bb
FW_COLS = [(245, 185, 66), (235, 110, 120), (120, 200, 230), (250, 240, 210)]
BURSTS_A = [(9.9 + VD + k * .55, 200 + (k * 290) % 700, 560 + (k * 130) % 260, FW_COLS[k % 4]) for k in range(9)]
BURSTS_B = [(15.5 + k * .5, 180 + (k * 330) % 760, 600 + (k * 170) % 280, FW_COLS[(k + 1) % 4]) for k in range(8)]
def fireworks(img, tt, bursts, fade=1.0):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); any_ = False
    for (t0, cx, cy, col) in bursts:
        s = tt - t0
        if s < -.5 or s > 1.4: continue
        any_ = True
        if s < 0:                                                  # rising trail
            y = cy + 500 * (-s / .5); d.line([cx, y, cx, y + 60], fill=col + (int(200 * fade),), width=5); continue
        r = 40 + 220 * ease_out(s / 1.0); a = int(255 * (1 - clamp(s / 1.4)) * fade)
        for j in range(22):
            ang = TAU * j / 22; x0, y0 = cx + math.cos(ang) * r * .6, cy + math.sin(ang) * r * .6 + 30 * s * s
            x1, y1 = cx + math.cos(ang) * r, cy + math.sin(ang) * r + 40 * s * s
            d.line([x0, y0, x1, y1], fill=col + (a,), width=5); d.ellipse([x1 - 6, y1 - 6, x1 + 6, y1 + 6], fill=col + (a,))
    if any_:
        img.alpha_composite(L.filter(ImageFilter.GaussianBlur(6))); img.alpha_composite(L)
rngn = np.random.default_rng(31)
SKY = [(int(x), int(rngn.uniform(150, 430)), int(rngn.uniform(80, 170)), rngn.uniform(0, 6.3)) for x in np.arange(-20, W, 100)]
def figure(d, x, y, col, r=56, phone=False):
    d.ellipse([x - r, y - r, x + r, y + r], fill=(18, 22, 44), outline=col, width=9)
    d.arc([x - 160, y + r, x + 160, y + 320], 200, 340, fill=col, width=9)
    d.line([x, y + r, x, y + 330], fill=col, width=10)
def roof(tt, bursts=None, fade=1.0):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, .8)
    if bursts: fireworks(img, tt, bursts, fade); d = ImageDraw.Draw(img)
    for (x, h, w, ph) in SKY:
        d.rectangle([x, 1260 - h, x + w, 1260], fill=(20, 26, 52))
        for wy in range(1260 - h + 20, 1240, 46):
            for wx in range(x + 14, x + w - 18, 36):
                if (wx * 7 + wy * 3) % 5 == 0: d.rectangle([wx, wy, wx + 14, wy + 20], fill=(170, 138, 66))
    d.rectangle([0, 1260, W, H], fill=(14, 16, 32)); d.rectangle([0, 1250, W, 1270], fill=(58, 64, 100))
    # string lights (loop-safe twinkle)
    pts = [(xx, 900 + 90 * math.sin(math.pi * xx / W)) for xx in range(0, W + 1, 20)]
    d.line(pts, fill=(80, 86, 120), width=3)
    for k, xx in enumerate(range(30, W, 70)):
        yy = 900 + 90 * math.sin(math.pi * xx / W) + 16
        on = .55 + .45 * math.sin(lf(6) * tt + k * 1.7) ** 2
        c = FW_COLS[k % 4]; d.ellipse([xx - 11, yy - 11, xx + 11, yy + 11], fill=tuple(int(v * on) for v in c))
    # friends (dim) and you (center, phone glowing in your hand)
    figure(d, 230, 1230, (110, 118, 150)); figure(d, 850, 1240, (110, 118, 150))
    g = PHONE_GLOW.copy(); g.putalpha(g.getchannel("A").point(lambda v: int(v * .7))); img.alpha_composite(g, (640 - 210, 1460 - 210)); d = ImageDraw.Draw(img)
    figure(d, 540, 1200, WHITE)
    d.line([540, 1300, 620, 1400], fill=WHITE, width=10); d.rounded_rectangle([605, 1385, 665, 1475], 10, fill=(70, 100, 190), outline=WHITE, width=3)
    return img

def roof_ui(img, tt):
    if tt < 8.7:
        paste_scaled(img, pill("١١:٥٨ م", (60, 70, 120), WHITE), 540, 620, 1, 1 - clamp((tt - 8.4) / .3))
    if T_SAY - .2 <= tt < 4.9:                                     # mama's message banner
        k = (tt - T_SAY + .2) / .3; a = 1 - clamp((tt - 4.6) / .3)
        L = Image.new("RGBA", (880, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
        d.rounded_rectangle([0, 0, 879, 169], 46, fill=(30, 36, 66, 245), outline=(90, 100, 150, 255), width=3)
        d.ellipse([770, 45, 850, 125], fill=(220, 130, 150), outline=WHITE, width=3); T(d, (810, 85), "م", F_CARD, WHITE, anchor="mm")
        T(d, (745, 28), "ماما", F_CARD, WHITE, anchor="ra"); T(d, (745, 96), "انزل اتبسط مع صحابك", F_CS, (220, 222, 235), anchor="ra")
        paste_scaled(img, L, W / 2, 760, back(k) if k < 1 else 1, a * clamp(k * 3))
    for s, t0, x, y, rot in PILLS:
        if t0 <= tt < 8.7:
            k = (tt - t0) / .3; a = 1 - clamp((tt - 8.45) / .25)
            paste_scaled(img, pill(s, (60, 70, 120), WHITE), x, y, back(k) if k < 1 else 1, a * clamp(k * 3), rot=rot)
            if tt >= T_NO:
                kk = clamp((tt - T_NO) / .15); d = ImageDraw.Draw(img)
                d.line([x - 190 * kk, y + 14, x + 190 * kk, y - 14], fill=(235, 80, 70, int(255 * a)), width=12)
PILLS = [("مش فارق معاها؟", T_CARE, 330, 790, 5), ("هتنام بدري؟", T_SLEEP, 760, 900, -5)]

# mama's side: her building, one window lit, she is awake with the phone in her hand
rngm = np.random.default_rng(12)
MW = [(c, r, rngm.uniform(0, 1) < .2) for r in range(7) for c in range(4)]
BWX, BWY, BWW, BWH = 300, 860, 480, 440
def mama(tt):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, .8)
    fireworks(img, tt, BURSTS_A); d = ImageDraw.Draw(img)
    d.rectangle([90, 520, 990, H], fill=(20, 26, 52))
    for (c, r, on) in MW:
        x = 140 + c * 215; y = 580 + r * 200
        if BWX - 30 < x + 150 and x < BWX + BWW + 30 and BWY - 30 < y + 140 and y < BWY + BWH + 30: continue
        d.rectangle([x, y, x + 150, y + 140], fill=(120, 98, 56) if on else (14, 18, 36))
    d.rectangle([BWX, BWY, BWX + BWW, BWY + BWH], fill=(70, 62, 60), outline=(46, 54, 86), width=14)
    hx, hy = BWX + 200, BWY + 160 + 3 * math.sin(lf(6) * tt)
    d.line([BWX + 14, BWY + 330, BWX + BWW - 14, BWY + 330], fill=(50, 44, 46), width=30)
    d.polygon([(hx - 58, hy - 6), (hx + 58, hy - 6), (hx + 80, hy + 120), (hx - 80, hy + 120)], fill=(150, 110, 130))
    d.ellipse([hx - 54, hy - 54, hx + 54, hy + 50], fill=(150, 110, 130), outline=WHITE, width=7)
    d.line([hx, hy + 110, hx + 10, BWY + 315], fill=WHITE, width=9)
    d.line([hx + 10, BWY + 315, hx + 120, BWY + 320, hx + 130, BWY + BWH - 20], fill=WHITE, width=9, joint="curve")
    ph = (hx + 100, hy + 120)
    d.line([hx + 4, hy + 100, ph[0] - 10, ph[1] + 20], fill=WHITE, width=9)
    g = PHONE_GLOW.copy().resize((280, 280)); img.alpha_composite(g, (int(ph[0] - 140), int(ph[1] - 140))); d = ImageDraw.Draw(img)
    d.rounded_rectangle([ph[0] - 18, ph[1] - 30, ph[0] + 18, ph[1] + 30], 6, fill=(215, 232, 255))
    return img, ph

def mama_ui(img, tt, ph):
    twelve = tt >= T_TWELVE
    k = clamp((tt - T_TWELVE) / .3)
    Lc = Image.new("RGBA", (520, 170), (0, 0, 0, 0)); cd = ImageDraw.Draw(Lc)
    cd.rounded_rectangle([0, 0, 519, 169], 40, fill=((245, 185, 66) if twelve else (40, 46, 80)) + (240,))
    cd.text((260, 85), "00:00" if twelve else "23:59", font=F_CLK, fill=(18, 20, 36) if twelve else WHITE, anchor="mm")
    paste_scaled(img, Lc, 540, 650, (1.2 - .2 * ease(k)) if twelve and k < 1 else 1, 1)
    if tt >= T_AWAKE:
        kk = (tt - T_AWAKE) / .3
        paste_scaled(img, pill("صاحية", YELLOW), BWX + 80, BWY - 60, back(kk) if kk < 1 else 1, clamp(kk * 3), rot=-5)
    if tt >= T_WAIT:                                               # her chat with you: open, nothing yet
        kk = (tt - T_WAIT) / .3
        L = Image.new("RGBA", (560, 230), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
        d.rounded_rectangle([0, 0, 559, 229], 40, fill=(22, 27, 52, 245), outline=(90, 100, 150, 255), width=3)
        d.ellipse([460, 30, 530, 100], fill=(110, 150, 220)); T(d, (495, 65), "ب", F_CARD, WHITE, anchor="mm")
        T(d, (440, 34), "ابني", F_CARD, WHITE, anchor="ra")
        for q in range(3):
            a = .4 + .6 * abs(math.sin(tt * 5 + q))
            d.ellipse([60 + q * 40, 150, 84 + q * 40, 174], fill=(150, 160, 190, int(255 * a)))
        T(d, (440, 140), "مستنية…", F_CS, (200, 204, 225), anchor="ra")
        paste_scaled(img, L, 700, BWY + BWH + 190, back(kk) if kk < 1 else 1, clamp(kk * 3))
    if tt >= T_FIRST:
        kk = (tt - T_FIRST) / .3
        paste_scaled(img, pill("قبل أي حد", YELLOW), 300, BWY + BWH + 380, back(kk) if kk < 1 else 1, clamp(kk * 3), rot=4)

def seen_card(img, tt):
    if tt < T_CARD: return
    a = clamp((tt - T_CARD) / .3) * (1 - clamp((tt - GROUP_END) / .3))
    if a <= 0: return
    L = Image.new("RGBA", (880, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([0, 0, 879, 169], 46, fill=(30, 36, 66, 245), outline=(90, 100, 150, 255), width=3)
    d.ellipse([770, 45, 850, 125], fill=(220, 130, 150), outline=WHITE, width=3); T(d, (810, 85), "م", F_CARD, WHITE, anchor="mm")
    T(d, (745, 28), "ماما", F_CARD, WHITE, anchor="ra")
    seen = tt >= T_SEEN
    T(d, (745, 96), "اتشاف • أول رسالة" if seen else "كل سنة وإنتي أول حد", F_CS, (120, 220, 150) if seen else (220, 222, 235), anchor="ra")
    if seen:
        k = clamp((tt - T_SEEN - .1) / .3)
        if k > 0: d.polygon(heart_poly(90, 85, 2 * (.6 + .4 * k)), fill=YELLOW + (int(255 * k),))
    k = (tt - T_CARD) / .35
    paste_scaled(img, L, W / 2, 680 - 60 * (1 - ease(k)), 1, a)

def beat_dots(img, tt):
    beat = 0 if (tt < 4.8 or tt > GROUP_END) else 1 if tt < 8.6 else 2 if tt < 15.5 else 3
    d = ImageDraw.Draw(img)
    for j in range(4):
        cx, cy = 1000 - j * 58, 120
        on = j <= beat
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(YELLOW + (255,)) if on else (40, 46, 78, 255), outline=(90, 100, 150, 255), width=2)
        T(d, (cx, cy + 1), "١٢٣٤"[j], F_BEAT, (18, 20, 36) if on else MUTED, anchor="mm")

_sc = np.zeros((560, W, 4), np.uint8); _sc[:, :, :3] = (8, 10, 22)
_sc[:, :, 3] = (235 * np.clip(1.15 - np.linspace(0, 1, 560), 0, 1) ** 1.4).astype(np.uint8)[:, None]
SCRIM = Image.fromarray(_sc, "RGBA")
WORDS = [("ليلة",.08),("راس",.52),("*السنة…",.72),
         ("مامتك",1.68),("تقولك:",2.04),("«انزل",2.933),("*اتبسط",3.2),("مع",3.6),("صحابك».",3.84),
         ("فاكرها",4.64),("مش",4.96),("*فارق",5.12),("معاها؟",5.36),
         ("فاكرها",6.16),("*هتنام",6.52),("بدري",6.88),("زي",7.2),("كل",7.4),("سنة؟",7.64),
         ("*لأ.",8.24),
         ("الساعة",9.12),("*اتناشر",9.6),("بالظبط…",10.08),
         ("هي",11.08),("*صاحية،",11.32),("والموبايل",11.92),("في",12.4),("إيدها،",12.507),
         ("*مستنية",13.16),("رسالتك",13.6),("قبل",14.16),("أي",14.36),("حد.",14.64),
         ("ابعتها",15.52),("*لمامتك…",15.867),
         ("وقولها:",16.72),("كل",17.64),("سنة",17.84),("وإنتي",18.12),("*أول",18.52),("حد.",18.88)]
GROUPS = [(0,3),(3,9),(9,13),(13,19),(19,20),(20,23),(23,28),(28,33),(33,35),(35,41)]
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
    if tt < 8.6:
        img = cam(roof(tt), 1.0 + .01 * tt, W / 2, H / 2 + 40).convert("RGBA"); roof_ui(img, tt)
    elif tt < 8.95:
        k = ease((tt - 8.6) / .35)
        a = cam(roof(tt), lerp(1.086, 2.2, k), 620, 1400, blur=8 * k)
        m, _ = mama(tt); b = cam(m, lerp(1.6, 1.0, k), W / 2, H / 2 + 60, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 15.4:
        m, ph = mama(tt)
        img = cam(m, 1.0, W / 2, H / 2 + 60).convert("RGBA"); mama_ui(img, tt, ph)
    elif tt < 15.75:
        k = ease((tt - 15.4) / .35)
        m, _ = mama(tt); a = cam(m, lerp(1.0, 1.8, k), W / 2, H / 2 + 60, blur=8 * k)
        b = cam(roof(tt, BURSTS_B), lerp(1.5, 1.0, k), W / 2, H / 2 + 40, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    else:
        fade = 1 - clamp((tt - GROUP_END + .4) / .4)
        img = cam(roof(tt, BURSTS_B, fade), 1.0, W / 2, H / 2 + 40).convert("RGBA")
        if T_PLANE <= tt < T_PLANE + .9:
            k = ease((tt - T_PLANE) / .9)
            px, py = lerp(640, 900, k), lerp(1420, 680, k) - 200 * math.sin(math.pi * k)
            ImageDraw.Draw(img).polygon([(px - 56, py - 16), (px + 42, py - 42), (px + 22, py - 6), (px + 36, py + 36)], fill=YELLOW)
        if tt >= T_SEEN + .3 and tt < GROUP_END + .3:
            k = clamp((tt - T_SEEN - .3) / .35); a = 1 - clamp((tt - GROUP_END) / .3)
            if a > 0: ImageDraw.Draw(img).polygon(heart_poly(540, 1040, 3.0 * back(k) * a), fill=YELLOW)
        seen_card(img, tt)
        if tt >= GROUP_END - .3:
            paste_scaled(img, pill("١١:٥٨ م", (60, 70, 120), WHITE), 540, 620, 1, clamp((tt - GROUP_END + .3) / .3))
    if tt >= GROUP_END:
        k = math.sin(math.pi * clamp((tt - GROUP_END) / (DUR - GROUP_END)))
        img = Image.blend(img, img.filter(ImageFilter.BoxBlur(3)), .6 * k)
        sl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sl)
        for yy in range(0, H, 8): sd.line([0, yy, W, yy], fill=(0, 0, 0, int(60 * k)))
        img.alpha_composite(sl)
    img.alpha_composite(SCRIM)
    beat_dots(img, tt)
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

# rooftop NYE: crowd murmur, pops, swooshes, thud, firework cracks, warm chord at midnight, plane, seen ding
amb = np.convolve(np.random.default_rng(59).standard_normal(n), np.ones(500) / 500, mode="same"); mix += amb * 7
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
def ding(tp, g=.2):
    for j, m in enumerate([88, 95]): add(piano(m, 1.0, 1.0), tp + j * .08, g)
tq = np.arange(int(.5 * SR)) / SR
crack = np.random.default_rng(6).standard_normal(len(tq)) * np.exp(-tq * 9)
for (t0, *_r) in BURSTS_A + BURSTS_B:
    if t0 < GROUP_END: add(crack, t0, .05)
for w_, ts in WORDS:
    if w_.startswith("*"): pop(ts + VD, .1)
ding(T_SAY - .2, .12)
add(WH, 8.55, .55); add(WH[::-1].copy(), 15.35, .45)
tq = np.arange(int(.3 * SR)) / SR; add(np.sin(2 * np.pi * 70 * tq) * np.exp(-tq * 14), T_NO, .45)
for j, m in enumerate([72, 76, 79, 84]): add(piano(m, 2.4, 1.0), T_TWELVE + j * .1, .1)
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
