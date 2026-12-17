# [STORY v2] Reel: "بقاله شهر قافل على نفسه." (setting: Nile bridge at night) — 1080x1920, 30fps, 22.0s
# head fake: he decides nobody remembers him; then كريم sends him a reel with no words. Sending the reel IS the CTA.
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 22.0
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

VD = 0.2


# ---------- world: Qasr El Nil-style bridge at night (loop-safe motion) ----------
TAU = 2 * math.pi
def lf(n_): return TAU * n_ / DUR      # angular speed with n_ whole cycles per loop
RAIL, DECK, WATER = 1170, 1330, 1400
LAMP_GLOW = glow_img(160, 160, (255, 210, 130, 140), 40)
SKY2 = np.random.default_rng(21); BANK = []
x = -40
while x < W + 40:
    bw = SKY2.uniform(70, 150); bh = SKY2.uniform(80, 300)
    BANK.append((x, bw, bh, [(SKY2.uniform(.15, .85), SKY2.uniform(.1, .9), SKY2.random() < .5) for _ in range(int(bw * bh / 5000))]))
    x += bw + SKY2.uniform(0, 20)
SP_W = round(1.2 * DUR) / DUR
T_LIT = 12.8 + 0.2           # 'نوّر'

def walker(d, x, ground, tt, col=WHITE, r=58):
    ph = tt * TAU * SP_W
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

def felucca(d, x, y, tt, k):
    d.polygon([(x - 90, y), (x + 90, y), (x + 65, y + 30), (x - 65, y + 30)], fill=(30, 34, 58))
    d.line([x, y, x, y - 170], fill=(60, 64, 96), width=5)
    for j in range(9):
        for end in (-1, 1):
            u = j / 8; bx = lerp(x, x + end * 90, u); by = lerp(y - 170, y, u)
            on = math.sin(tt * lf(14) + j + k + end) > -.5
            col = [(255, 90, 90), (90, 200, 255), (255, 210, 90), (140, 255, 150)][(j + k) % 4]
            if on: d.ellipse([bx - 5, by - 5, bx + 5, by + 5], fill=col)

def him(img, d, x, y, tt, lit):
    """standing at the rail, head down, phone in his right hand at chest height."""
    col = WHITE; r = 66
    if lit > 0:
        g = PHONE_GLOW.copy().resize((300, 300)); g.putalpha(g.getchannel("A").point(lambda v: int(v * lit)))
        img.alpha_composite(g, (int(x + 70 - 150), int(y + r + 140 - 150))); d = ImageDraw.Draw(img)
    d.ellipse([x - r, y - r, x + r, y + r], fill=(18, 22, 44), outline=col, width=9)
    for ox in (-22, 22): d.ellipse([x + ox - 8, y + 6 - 9, x + ox + 8, y + 6 + 9], fill=col)
    neck = y + r
    d.line([x, neck, x, neck + 250], fill=col, width=10)
    d.line([x, neck + 60, x - 80, neck + 200], fill=col, width=10); d.line([x - 80, neck + 200, x - 95, RAIL], fill=col, width=10)
    d.line([x, neck + 60, x + 60, neck + 170, x + 70, neck + 120], fill=col, width=10, joint="curve")
    pc = tuple(int(lerp(a_, b_, lit)) for a_, b_ in zip((60, 66, 100), (215, 232, 255)))
    d.rounded_rectangle([x + 52, neck + 95, x + 90, neck + 150], 6, fill=pc, outline=col, width=3)
    for s in (-1, 1): d.line([x, neck + 250, x + s * 40, DECK], fill=col, width=10)
    return d

def bridge(tt, lit=0.0, dim=0.0):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, .8)
    tx = 830
    d.polygon([(tx - 28, 1150), (tx + 28, 1150), (tx + 16, 700), (tx - 16, 700)], fill=(26, 32, 62))
    d.ellipse([tx - 46, 660, tx + 46, 720], fill=(30, 38, 70)); d.rectangle([tx - 4, 600, tx + 4, 665], fill=(30, 38, 70))
    if (tt * 29 / DUR) % 1 < .5: d.ellipse([tx - 6, 592, tx + 6, 604], fill=(235, 80, 80))
    for (bx, bw, bh, wins) in BANK:
        top = 1170 - bh; d.rectangle([bx, top, bx + bw, 1200], fill=(18, 23, 48))
        for (u, v, warm) in wins: d.rectangle([bx + u * bw - 5, top + v * bh - 7, bx + u * bw + 5, top + v * bh + 7], fill=(130, 105, 55) if warm else (55, 70, 112))
    d.rectangle([0, WATER, W, H], fill=(10, 14, 34))
    for j in range(46):
        rx = [110, 970, 830, 540][j % 4]; ry = WATER + 30 + (j * 37) % (H - WATER - 40)
        wv = 30 + 26 * math.sin(tt * lf(10) + j * 1.7)
        col = (130, 100, 50) if rx != 830 else (80, 90, 140)
        if rx == 540: col = (60, 70, 120)
        d.line([rx - wv + 12 * math.sin(tt * lf(7) + j), ry, rx + wv + 12 * math.sin(tt * lf(7) + j), ry], fill=col, width=5)
    for k, (x0, y0) in enumerate(((1250, 1640), (300, 1800))):
        fx = (x0 - tt * (W + 400) / DUR) % (W + 400) - 200; felucca(d, fx, y0 + 6 * math.sin(tt * lf(6) + k), tt, k)
    for lx in (110, 970):
        d.line([lx, DECK, lx, 860], fill=(64, 70, 104), width=10); d.line([lx, 870, lx + (40 if lx < 500 else -40), 860], fill=(64, 70, 104), width=8)
        img.alpha_composite(LAMP_GLOW, (int(lx + (40 if lx < 500 else -40) - LAMP_GLOW.width / 2), int(875 - LAMP_GLOW.height / 2)))
        d = ImageDraw.Draw(img); d.ellipse([lx + (40 if lx < 500 else -40) - 14, 862, lx + (40 if lx < 500 else -40) + 14, 890], fill=(255, 226, 160))
    for (x0, v, col) in ((-200, 2, (105, 112, 145)), (700, 1, (90, 96, 128))):
        walker(d, (x0 + tt * v * (W + 400) / DUR) % (W + 400) - 200, DECK, tt + x0 / 7, col)
    d = him(img, d, 540, 712 + 3 * math.sin(tt * lf(5)), tt, lit)
    d.rectangle([0, RAIL - 12, W, RAIL + 6], fill=(78, 86, 122))
    for bx in range(10, W, 56): d.rectangle([bx, RAIL + 6, bx + 16, DECK], fill=(52, 58, 90))
    d.rectangle([0, DECK, W, WATER], fill=(32, 37, 66)); d.line([0, DECK, W, DECK], fill=(70, 78, 112), width=4)
    if dim > 0: img.alpha_composite(Image.new("RGBA", (W, H), (4, 6, 16, int(120 * dim))))
    return img

# ---------- UI over the river: the notifications he leaves unanswered ----------
F_N1 = font(44, b"Bold"); F_N2 = font(38, b"SemiBold"); F_DAY = font(50, b"Black")
NOTES = [("ماما", "٣ مكالمات فايتة", 2.56), ("أحمد", "إنت فين يا عم؟", 3.0), ("الشلة", "٤٧ رسالة جديدة", 3.8)]
NOUT = [8.25, 8.68, 9.08]
def note_layer(name, body, muted=False, tag=False):
    L = Image.new("RGBA", (860, 130), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([0, 0, 859, 129], 40, fill=(30, 36, 66, 240), outline=(90, 100, 150, 255), width=3)
    d.ellipse([760, 30, 830, 100], fill=(70, 86, 160), outline=WHITE, width=3)
    T(d, (740, 22), name, F_N1, WHITE, anchor="ra"); T(d, (740, 76), body, F_N2, (210, 214, 230), anchor="ra")
    if muted:   # bell with a slash
        d.arc([40, 34, 90, 84], 180, 360, fill=MUTED, width=5); d.line([40, 60, 40, 84], fill=MUTED, width=5); d.line([90, 60, 90, 84], fill=MUTED, width=5)
        d.line([34, 86, 96, 86], fill=MUTED, width=5); d.line([34, 30, 98, 98], fill=RED, width=6)
    if tag:
        d.rounded_rectangle([130, 38, 250, 92], 26, fill=YELLOW + (255,)); T(d, (190, 65), "بكرة", F_N2, (18, 20, 36), anchor="mm")
    return L
NL = [[note_layer(n, b, i == 2 and m, t) for m in (False, True) for t in (False, True)] for i, (n, b, _) in enumerate(NOTES)]
def notes(img, tt, dy=0):
    for i, (n, b, t0) in enumerate(NOTES):
        ts = t0 + VD
        if tt < ts: continue
        out = clamp((tt - (NOUT[i] + VD)) / .35)
        if out >= 1: continue
        k = (tt - ts) / .3
        muted = tt >= 4.24 + VD; tag = tt >= 6.92 + VD
        L = NL[i][(2 if (i == 2 and muted) else 0) + (1 if tag else 0)]
        y = 1480 + i * 145 + dy
        paste_scaled(img, L, W / 2 + 900 * ease(out), y, back(k) if k < 1 else 1, clamp(k * 3) * (1 - out))
def day_chip(img, tt):
    a = clamp((tt - .3) / .25) * (1 - clamp((tt - 7.7) / .3))
    if a <= 0: return
    day = 1 + int(29 * ease((tt - .3) / 1.6))
    s = f"اليوم {'٠١٢٣٤٥٦٧٨٩'[day // 10] if day >= 10 else ''}{'٠١٢٣٤٥٦٧٨٩'[day % 10]}"
    L = text_layer(s, F_DAY, (18, 20, 36, 255), False)
    im = Image.new("RGBA", (L.width + 50, L.height + 10), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, im.width - 1, im.height - 1], 30, fill=(YELLOW if day >= 30 else (200, 206, 230)) + (255,))
    im.alpha_composite(L, (25, 5))
    paste_scaled(img, im, W / 2, 540, 1, a)
F_EMPTY = font(44, b"SemiBold")
def empty_card(img, tt):
    a = clamp((tt - 9.6) / .4) * (1 - clamp((tt - 12.6) / .2))
    if a <= 0: return
    L = Image.new("RGBA", (860, 130), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([0, 0, 859, 129], 40, outline=(90, 100, 150, 255), width=3)
    T(d, (430, 65), "مفيش إشعارات جديدة", F_EMPTY, MUTED, anchor="mm")
    paste_scaled(img, L, W / 2, 1625, 1, a * .9)

# ---------- phone close-up: كريم sent a reel, no words ----------
PX, PY, PW, PH = 150, 470, 780, 1330
F_LIST = font(68, b"Black"); F_LH = font(44, b"SemiBold")
LIST = [("رسالة طويلة", 13.84), ("عتاب", 15.04)]
T_REEL = 16.52 + 0.2
def phone(tt):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, .5)
    d.rounded_rectangle([PX - 8, PY - 8, PX + PW + 8, PY + PH + 8], 92, fill=(60, 80, 160, 90))
    d.rounded_rectangle([PX, PY, PX + PW, PY + PH], 84, fill=(12, 15, 30), outline=(90, 100, 150), width=6)
    sx, sy, sw = PX + 22, PY + 22, PW - 44
    d.rounded_rectangle([sx, sy, sx + sw, sy + 150], 64, fill=(22, 27, 52))
    ax, ay = sx + sw - 90, sy + 80
    d.ellipse([ax - 42, ay - 42, ax + 42, ay + 42], fill=(70, 86, 160), outline=WHITE, width=4)
    T(d, (ax - 64, ay - 40), "كريم", F_NAME, WHITE, anchor="ra")
    T(d, (ax - 64, ay + 12), "متصل الآن", F_SMALL, (120, 220, 150), anchor="ra")
    # list: what he did NOT send
    cy0 = sy + 190
    d.rounded_rectangle([sx + 40, cy0, sx + sw - 40, cy0 + 300], 40, fill=(26, 32, 62), outline=(90, 100, 150), width=3)
    T(d, (sx + sw - 80, cy0 + 24), "مبعتش:", F_LH, MUTED, anchor="ra")
    y = cy0 + 100
    for s, t0 in LIST:
        ts = t0 + VD
        if tt < ts - .5: break
        k = clamp((tt - (ts - .5)) / .25)
        L = text_layer(s, F_LIST, WHITE + (255,), False)
        paste_scaled(img, L, sx + sw - 90 - L.width / 2, y + 40, back(k) if k < 1 else 1, clamp(k * 3)); d = ImageDraw.Draw(img)
        ks = clamp((tt - ts) / .3)
        if ks > 0:
            x1 = sx + sw - 90; x0 = x1 - L.width * ks
            d.line([x1 + 8, y + 48, x0 - 8, y + 48], fill=RED, width=9)
        y += 95
    # the shared reel (theirs, left) pops in big with a glow
    if tt >= T_REEL - .1:
        k = (tt - (T_REEL - .1)) / .35
        R = Image.new("RGBA", (420, 600), (0, 0, 0, 0)); rd = ImageDraw.Draw(R)
        rd.rounded_rectangle([0, 0, 419, 599], 36, fill=(30, 36, 66, 255), outline=YELLOW + (255,), width=6)
        rd.rounded_rectangle([18, 18, 401, 490], 26, fill=(14, 18, 38, 255))
        for (xx, yy, rr) in ((90, 110, 3), (300, 70, 2), (210, 170, 3), (340, 230, 2)): rd.ellipse([xx - rr, yy - rr, xx + rr, yy + rr], fill=(200, 200, 220, 255))
        rd.ellipse([160, 210, 260, 310], fill=(255, 255, 255, 60), outline=WHITE + (255,), width=4)
        rd.polygon([(197, 235), (197, 285), (238, 260)], fill=WHITE + (255,))
        T(rd, (390, 515), "the.unsaid.eg", F_SMALL, MUTED, anchor="ra")
        img.alpha_composite(YEL_GLOW, (int(sx + 30 + 210 - YEL_GLOW.width / 2), int(cy0 + 340 + 300 - YEL_GLOW.height / 2)))
        paste_scaled(img, R, sx + 30 + 210, cy0 + 340 + 300, back(k) if k < 1 else 1, clamp(k * 3))
    return img

_sc = np.zeros((560, W, 4), np.uint8); _sc[:, :, :3] = (8, 10, 22)
_sc[:, :, 3] = (235 * np.clip(1.15 - np.linspace(0, 1, 560), 0, 1) ** 1.4).astype(np.uint8)[:, None]
SCRIM = Image.fromarray(_sc, "RGBA")
WORDS = [("بقاله",.08),("*شهر",.48),("قافل",.84),("على",1.2),("نفسه.",1.44),
         ("مش",2.08),("*بيرد",2.36),("على",2.72),("حد،",3.0),
         ("والجروب",3.6),("عامله",4.04),("*ميوت…",4.24),
         ("وكل",5.28),("يوم",5.64),("يقول:",5.8),("*«بكرة",6.48),("هرد».",6.92),
         ("ولما",7.76),("الرسايل",8.053),("*بطلت",8.48),("تيجي…",8.88),
         ("قال",9.6),("خلاص،",9.76),("*محدش",10.6),("فاكرني.",11.0),
         ("لحد",11.92),("ما",12.28),("الموبايل",12.36),("*نوّر.",12.8),
         ("مش",13.68),("رسالة",13.84),("*طويلة،",14.2),("ولا",14.88),("*عتاب…",15.04),
         ("صاحبه",15.84),("بعتله",16.16),("*الريل",16.52),("ده.",16.88),
         ("لو",17.44),("حد",17.64),("*غاب",17.8),("عنك",18.08),("الفترة",18.36),("دي…",18.72),
         ("*ابعتهوله.",19.2),("مش",20.08),("لازم",20.28),("تقول",20.44),("*حاجة.",20.68)]
GROUPS = [(0,5),(5,9),(9,12),(12,17),(17,21),(21,23),(23,25),(25,29),(29,32),(32,34),(34,38),(38,42),(42,44),(44,45),(45,49)]
GROUP_END = 21.55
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
            paste_scaled(img, word_layer(w, 0), cx, y, sc, .42 * fade)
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

F_BEAT = font(34, b"Bold")
def beat_dots(img, tt):
    beat = 0 if (tt < 7.96 or tt > 21.6) else 1 if tt < 12.6 else 2 if tt < 17.6 else 3
    d = ImageDraw.Draw(img)
    for j in range(4):
        cx, cy = 1000 - j * 58, 120
        on = j <= beat
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(YELLOW + (255,)) if on else (40, 46, 78, 255), outline=(90, 100, 150, 255), width=2)
        T(d, (cx, cy + 1), "١٢٣٤"[j], F_BEAT, (18, 20, 36) if on else MUTED, anchor="mm")

PHONE_AT = (610, 925)
def frame(i):
    tt = i / FPS
    lit = clamp((tt - T_LIT) / .2) * (1 - clamp((tt - 20.8) / .6))
    dim = clamp((tt - 8.2) / 2.5) * (1 - clamp((tt - T_LIT) / .3))
    zb = 1.0 + .06 * ease(tt / 7.96) * (1 - ease((tt - 7.96) / .8))
    if tt < 12.75:
        img = cam(bridge(tt, lit, dim), zb, W / 2, 1000).convert("RGBA")
    elif tt < 13.15:
        k = ease((tt - 12.75) / .4)
        a = cam(bridge(tt, lit, dim), lerp(1.0, 3.2, k), lerp(W / 2, PHONE_AT[0], k), lerp(1000, PHONE_AT[1], k), blur=8 * k)
        b = cam(phone(tt), lerp(1.8, 1.0, k), W / 2, H / 2 + 60, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 17.6:
        z = 1.0 + .012 * (tt - 13.15)
        if T_REEL <= tt < T_REEL + .4: z += .05 * math.sin(math.pi * (tt - T_REEL) / .4)
        img = cam(phone(tt), z, W / 2, H / 2 + 60).convert("RGBA")
    elif tt < 17.95:
        k = ease((tt - 17.6) / .35)
        a = cam(phone(tt), lerp(1.053, 1.8, k), W / 2, H / 2 + 60, blur=8 * k)
        b = cam(bridge(tt, lit, 0), lerp(2.4, 1.0, k), lerp(PHONE_AT[0], W / 2, k), lerp(PHONE_AT[1], 1000, k), blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    else:
        img = cam(bridge(tt, lit, 0), 1.0, W / 2, 1000).convert("RGBA")
    if T_LIT <= tt < T_LIT + .35:
        f = 1 - clamp((tt - T_LIT) / .35)
        img.alpha_composite(Image.new("RGBA", (W, H), (200, 220, 255, int(90 * f))))
    day_chip(img, tt)
    if tt < 10: notes(img, tt)
    empty_card(img, tt)
    T_PL = 19.2 + VD
    if T_PL <= tt < T_PL + 1.4:
        k = ease((tt - T_PL) / 1.4)
        px, py = lerp(PHONE_AT[0], 1180, k), lerp(PHONE_AT[1], 560, k) - 200 * math.sin(math.pi * k)
        d = ImageDraw.Draw(img)
        d.polygon([(px + 56, py - 16), (px - 42, py - 42), (px - 22, py - 6), (px - 36, py + 36)], fill=YELLOW)
    img.alpha_composite(SCRIM)
    beat_dots(img, tt)
    words_caption(img, tt)
    return img.convert("RGB")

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

# bridge: river + traffic bed, notification pops, swipe-outs, phone-light chime, strike scratches, reel pop, plane swoosh
bed = np.convolve(np.random.default_rng(61).standard_normal(n), np.ones(500) / 500, mode="same"); mix += bed * 5
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
def ding(tp, g=.2):
    for j, m in enumerate([88, 95]): add(piano(m, 1.0, 1.0), tp + j * .08, g)
for _, _, t0 in NOTES: ding(t0 + VD, .07)
for t0 in NOUT: add(WH[::2].copy(), t0 + VD, .25)
for j, m in enumerate([72, 76, 79, 84]): add(piano(m, 2.0, 1.0), T_LIT + j * .06, .13)
add(WH, 12.7, .5); add(WH, 17.55, .45)
for _, t0 in LIST: add(noise(.25, 12), t0 + VD, .18)
ding(T_REEL, .16)
add(WH[::-1].copy(), 19.4, .7)
for w_, ts in WORDS:
    if w_.startswith("*"): pop(ts + VD, .12)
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
