# [SHORT v2] Reel: "مامتك لما تقولك وإنت نازل: خد جاكيت معاك…" (setting: night street walk under streetlights) — 1080x1920, 30fps, 10.8s
# reveal: it is 22° and clear, it was never about the cold; the jacket glows, tag «من ماما». CTA: send it to your mom and tell her you took it. Hook full on frame 0.
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 10.8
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


TAU = 2 * math.pi
def lf(n): return TAU * n / DUR
# ---------- world: night street, walking home under streetlights (loop-safe scroll) ----------
GROUND = 1500
LAMP_GAP = 520
WALK = 520 * 9 / DUR          # world scroll speed chosen so the street repeats exactly at DUR
PAR = .35
PERIOD_B = DUR * WALK * PAR   # building strip period -> seamless loop
rng2 = np.random.default_rng(12)
BLDGS = []
x = 0
while x < PERIOD_B - 200:
    w = rng2.uniform(180, 320); h = rng2.uniform(380, 760)
    wins = [(rng2.uniform(0, 1) < .35) for _ in range(40)]
    BLDGS.append((x, w, h, wins)); x += w + rng2.uniform(10, 40)
STEP_HZ = round(1.14 * DUR) / DUR

def walker(d, x, ground, tt, col=WHITE, r=58):
    """profile stick figure walking left->right, hands in pockets, head a bit down; feet planted on `ground`."""
    ph = tt * 2 * math.pi * STEP_HZ
    TH, SH, TORSO = 135, 135, 250
    legs = []
    for s in (1, -1):
        sp = math.sin(ph + (0 if s > 0 else math.pi))
        cp = math.cos(ph + (0 if s > 0 else math.pi))
        a = .38 * sp                                   # thigh swing (+ = forward)
        bend = .9 * max(0, cp) * (1 - abs(sp) * .4)     # knee bends while the leg swings forward
        knee = (TH * math.sin(a), TH * math.cos(a))
        b2 = a - bend
        foot = (knee[0] + SH * math.sin(b2), knee[1] + SH * math.cos(b2))
        legs.append((knee, foot, cp))
    low = max(f[1] for _, f, _ in legs)
    hip = (x - 10, ground - low)
    hy = hip[1]
    neck = (x - 2, hy - TORSO); head = (x + 6, neck[1] - r)
    d.ellipse([head[0] - r, head[1] - r, head[0] + r, head[1] + r], fill=(18, 22, 44), outline=col, width=9)
    d.ellipse([head[0] + 24 - 8, head[1] + 8 - 9, head[0] + 24 + 8, head[1] + 8 + 9], fill=col)
    d.line([neck, hip], fill=col, width=10)
    sh = (neck[0] - 2, neck[1] + 50)
    d.line([sh, (sh[0] + 22, sh[1] + 105), (hip[0] + 14, hy - 30)], fill=col, width=10, joint="curve")
    for knee, foot, cp in sorted(legs, key=lambda L: L[2]):     # back leg first, dimmer
        c2 = col if cp > 0 else tuple(int(v * .75) for v in col)
        K = (hip[0] + knee[0], hy + knee[1]); F = (hip[0] + foot[0], hy + foot[1])
        d.line([hip, K, F], fill=c2, width=10, joint="curve")
        d.line([F, (F[0] + 26, F[1])], fill=c2, width=10)
    return neck, hip, head

def friend_fig(d, x, y, a):
    col = tuple(int(c * a + 14 * (1 - a)) for c in (200, 206, 230))
    r = 50
    d.ellipse([x - r, y - r, x + r, y + r], fill=(18, 22, 44), outline=col, width=8)
    d.line([x, y + r, x, y + r + 230], fill=col, width=9)
    d.line([x, y + r + 50, x - 40, y + r + 130, x - 10, y + r + 150], fill=col, width=9, joint="curve")
    d.line([x, y + r + 230, x - 45, GROUND], fill=col, width=9); d.line([x, y + r + 230, x + 45, GROUND], fill=col, width=9)

WK = [None]
def street(tt, friend=0.0):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, 0)
    img.alpha_composite(MOON_GLOW, (880 - MOON_GLOW.width // 2, 590 - MOON_GLOW.height // 2))
    d = ImageDraw.Draw(img); d.ellipse([845, 555, 915, 625], fill=(235, 232, 205))
    off = (tt * WALK * PAR) % PERIOD_B
    for rep in (0, 1):
        for (bx, bw, bh, wins) in BLDGS:
            X = bx - off + rep * PERIOD_B
            if X > W or X + bw < 0: continue
            d.rectangle([X, GROUND - 40 - bh, X + bw, GROUND - 40], fill=(17, 22, 46))
            k = 0
            for wy in range(int(GROUND - bh + 10), GROUND - 80, 70):
                for wx in range(int(X + 24), int(X + bw - 40), 62):
                    on = wins[k % 40]; k += 1
                    if on: d.rectangle([wx, wy, wx + 26, wy + 34], fill=(170, 138, 66))
    d.rectangle([0, GROUND, W, GROUND + 26], fill=(46, 54, 86))
    d.rectangle([0, GROUND + 26, W, H], fill=(12, 14, 28))
    for k in range(6):
        dx = (k * 260 - tt * WALK) % 1560 - 260
        d.rectangle([dx, GROUND + 180, dx + 120, GROUND + 192], fill=(60, 66, 96))
    fx = 470
    cones = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cd = ImageDraw.Draw(cones)
    lamps = []
    for k in range(-1, 4):
        lx = k * LAMP_GAP + 260 - (tt * WALK) % LAMP_GAP
        lamps.append(lx)
        cd.polygon([(lx + 60, 720), (lx - 150, GROUND + 20), (lx + 270, GROUND + 20)], fill=(245, 205, 120, 46))
        cd.ellipse([lx - 140, GROUND - 20, lx + 260, GROUND + 50], fill=(245, 205, 120, 55))
    img.alpha_composite(cones.filter(ImageFilter.GaussianBlur(22)))
    d = ImageDraw.Draw(img)
    for lx in lamps:
        d.line([lx, GROUND, lx, 700], fill=(70, 78, 110), width=12)
        d.line([lx, 704, lx + 60, 704], fill=(70, 78, 110), width=10)
        d.ellipse([lx + 40, 700, lx + 80, 730], fill=(255, 230, 160))
    near = min(lamps, key=lambda L: abs(L + 60 - fx))
    dist = fx - (near + 60)
    sl = clamp(abs(dist) / 260, .15, 1.6)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    sd.polygon([(fx - 20, GROUND + 6), (fx + 20, GROUND + 6), (fx + 20 + math.copysign(420 * sl, dist), GROUND + 34), (fx - 20 + math.copysign(420 * sl, dist), GROUND + 24)], fill=(0, 0, 0, 150))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    d = ImageDraw.Draw(img)
    if friend > 0:   # far down the street, under his own lamp, also on his phone
        fxx, fy = 900, GROUND - 330
        g2 = PHONE_GLOW.copy().resize((240, 240)); g2.putalpha(g2.getchannel("A").point(lambda v: int(v * friend)))
        img.alpha_composite(g2, (fxx - 40 - 120, fy + 150 - 120)); d = ImageDraw.Draw(img)
        friend_fig(d, fxx, fy, friend)
        d.rounded_rectangle([fxx - 52, fy + 120, fxx - 22, fy + 168], 6, fill=(int(215 * friend), int(232 * friend), int(255 * friend)))
    lit = clamp(1 - abs(dist) / 420, .35, 1)
    col = tuple(int(lerp(120, 245, lit)) for _ in range(3))
    WK[0] = walker(d, fx, GROUND + 4, tt, col)
    return img

F_CARD = font(46, b"Bold"); F_CS = font(38, b"SemiBold"); F_ROW = font(44, b"Bold"); F_ROWS = font(34, b"SemiBold")
F_PIN = font(44, b"Black"); F_CHAT = font(52, b"SemiBold"); F_TEMP = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 150)
T_SAY = 2.08 + VD; T_COLD = 4.36 + VD; T_THING = 5.64 + VD; T_HERS = 5.96 + VD; T_PLANE = 7.52 + VD
T_SEEN = 9.12 + VD; END_OUT = 10.0
def heart_poly(cx, cy, s):
    return [(cx + s * 16 * math.sin(t) ** 3, cy - s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in np.linspace(0, TAU, 60)]
def pill(s, fill, txt=(18, 20, 36)):
    L = text_layer(s, F_PIN, txt + (255,), False)
    bb = Image.new("RGBA", (L.width + 44, L.height + 12), (0, 0, 0, 0))
    ImageDraw.Draw(bb).rounded_rectangle([0, 0, bb.width - 1, bb.height - 1], 34, fill=fill + (255,)); bb.alpha_composite(L, (22, 6))
    return bb
def bub(s, mine=False, f=None):
    f = f or F_CHAT
    L = text_layer(s, f, ((18, 20, 36) if mine else WHITE) + (255,), False)
    bb = Image.new("RGBA", (L.width + 56, L.height + 20), (0, 0, 0, 0))
    ImageDraw.Draw(bb).rounded_rectangle([0, 0, bb.width - 1, bb.height - 1], 42, fill=(YELLOW if mine else (40, 48, 90)) + (255,))
    bb.alpha_composite(L, (28, 10)); return bb

def glow_amt(tt): return ease((tt - T_THING) / .35) * (1 - ease((tt - END_OUT) / .4))
JK_GLOW = glow_img(420, 520, (245, 185, 66, 120), 60)
def scene(tt):
    img = street(tt); d = ImageDraw.Draw(img)
    neck, hip, head = WK[0]
    g = glow_amt(tt)
    if g > 0:
        G = JK_GLOW.copy(); G.putalpha(G.getchannel("A").point(lambda v: int(v * g)))
        img.alpha_composite(G, (int(neck[0] - 210), int((neck[1] + hip[1]) / 2 - 260))); d = ImageDraw.Draw(img)
    col = tuple(int(lerp(a, b, g)) for a, b in zip((70, 84, 130), YELLOW))
    # the jacket: a shell over the torso, collar, sleeve
    d.polygon([(neck[0] - 42, neck[1] + 20), (neck[0] + 44, neck[1] + 20), (hip[0] + 50, hip[1] + 20), (hip[0] - 54, hip[1] + 20)], fill=col)
    d.polygon([(neck[0] - 30, neck[1] + 10), (neck[0], neck[1] + 46), (neck[0] + 32, neck[1] + 10)], fill=tuple(int(v * .8) for v in col))
    d.line([(neck[0] + 4, neck[1] + 46), (hip[0] + 4, hip[1] + 14)], fill=tuple(int(v * .7) for v in col), width=4)       # zip
    sh = (neck[0] - 2, neck[1] + 50)
    d.line([sh, (sh[0] + 22, sh[1] + 105), (hip[0] + 14, hip[1] - 30)], fill=tuple(int(v * .85) for v in col), width=22, joint="curve")
    if g > .3:
        k = clamp((g - .3) / .5)
        d.polygon(heart_poly(neck[0] - 14, neck[1] + 110, 1.6 * k), fill=(200, 60, 80))
    return img

def street_ui(img, tt):
    if T_SAY <= tt < 3.35:                                        # mama's call-out as a banner
        k = (tt - T_SAY) / .3; a = 1 - clamp((tt - 3.1) / .25)
        L = Image.new("RGBA", (880, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
        d.rounded_rectangle([0, 0, 879, 169], 46, fill=(30, 36, 66, 245), outline=(90, 100, 150, 255), width=3)
        d.ellipse([770, 45, 850, 125], fill=(220, 130, 150), outline=WHITE, width=3); T(d, (810, 85), "م", F_CARD, WHITE, anchor="mm")
        T(d, (745, 28), "ماما", F_CARD, WHITE, anchor="ra")
        T(d, (745, 96), "خد جاكيت معاك!", F_CS, (220, 222, 235), anchor="ra")
        paste_scaled(img, L, W / 2, 620, back(k) if k < 1 else 1, a * clamp(k * 3))
    if T_HERS <= tt < END_OUT + .3:                               # tag: from mama
        k = (tt - T_HERS) / .3; a = 1 - clamp((tt - END_OUT) / .3)
        neck, hip, head = WK[0]
        P = pill("من ماما", YELLOW)
        paste_scaled(img, P, neck[0] + 170, neck[1] + 60, back(k) if k < 1 else 1, a * clamp(k * 3), rot=-6)

PX, PY, PW, PH = 150, 520, 780, 1260
OLD = [("السبت", 3.65), ("امبارح", 3.85), ("النهارده", 4.05)]
def phone(tt):
    img = scene(tt).filter(ImageFilter.BoxBlur(14)); img.alpha_composite(Image.new("RGBA", (W, H), (6, 8, 18, 150))); d = ImageDraw.Draw(img)
    d.rounded_rectangle([PX - 8, PY - 8, PX + PW + 8, PY + PH + 8], 92, fill=(60, 80, 160, 90))
    d.rounded_rectangle([PX, PY, PX + PW, PY + PH], 84, fill=(12, 15, 30), outline=(90, 100, 150), width=6)
    sx, sy, sw = PX + 22, PY + 22, PW - 44
    d.rounded_rectangle([sx, sy, sx + sw, sy + 170], 60, fill=(22, 27, 52))
    d.ellipse([sx + sw - 130, sy + 40, sx + sw - 40, sy + 130], fill=(220, 130, 150)); T(d, (sx + sw - 85, sy + 85), "م", F_ROW, WHITE, anchor="mm")
    T(d, (sx + sw - 155, sy + 50), "ماما", F_ROW, WHITE, anchor="ra")
    B = bub("خد جاكيت معاك")
    for j, (day, t0) in enumerate(OLD):
        if tt < t0: break
        k = (tt - t0) / .25; y = sy + 270 + j * 170
        T(ImageDraw.Draw(img), (sx + sw / 2, y - 56), day, F_ROWS, MUTED, anchor="ma")
        paste_scaled(img, B, sx + 40 + B.width / 2, y + 20, back(k) if k < 1 else 1, clamp(k * 3))
    if tt >= T_COLD - .3:                                          # weather widget: it isn't even cold
        k = (tt - (T_COLD - .3)) / .3
        Wd = Image.new("RGBA", (680, 300), (0, 0, 0, 0)); wd = ImageDraw.Draw(Wd)
        wd.rounded_rectangle([0, 0, 679, 299], 46, fill=(40, 70, 130, 255))
        wd.ellipse([470, 60, 610, 200], fill=(250, 210, 110))
        wd.text((60, 150), "22°", font=F_TEMP, fill=WHITE, anchor="lm")
        T(wd, (560, 225), "صافي", F_CS, (220, 230, 250), anchor="ma")
        paste_scaled(img, Wd, sx + sw / 2, sy + 900, back(k) if k < 1 else 1, clamp(k * 3))
    if tt >= T_COLD:
        k = clamp((tt - T_COLD) / .3)
        P = Image.new("RGBA", (420, 120), (0, 0, 0, 0)); pd = ImageDraw.Draw(P)
        pd.rounded_rectangle([0, 0, 419, 119], 30, outline=(235, 80, 70, 255), width=8)
        T(pd, (210, 22), "مش برد", font(56, b"Black"), (235, 80, 70), anchor="ma")
        paste_scaled(img, P, sx + sw / 2 + 120, sy + 1110, (1.5 - .5 * ease(k)) if k < 1 else 1, clamp(k * 2.5), rot=-6)
    return img

def seen_card(img, tt):
    if tt < T_PLANE + .9: return
    a = clamp((tt - T_PLANE - .9) / .3) * (1 - clamp((tt - END_OUT) / .3))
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
    k = (tt - T_PLANE - .9) / .35
    paste_scaled(img, L, W / 2, 620 - 60 * (1 - ease(k)), 1, a)

_sc = np.zeros((560, W, 4), np.uint8); _sc[:, :, :3] = (8, 10, 22)
_sc[:, :, 3] = (235 * np.clip(1.15 - np.linspace(0, 1, 560), 0, 1) ** 1.4).astype(np.uint8)[:, None]
SCRIM = Image.fromarray(_sc, "RGBA")
WORDS = [("مامتك",.08),("لما",.48),("تقولك",.72),("وإنت",1.08),("نازل:",1.36),
         ("«خد",2.08),("*جاكيت",2.32),("معاك»…",2.667),
         ("هي",3.44),("مش",3.6),("خايفة",3.76),("عليك",4.08),("من",4.24),("*البرد.",4.36),
         ("هي",5.2),("عايزة",5.36),("*حاجة",5.64),
         ("*منها",5.96),("تفضل",6.32),("معاك.",6.72),
         ("ابعتها",7.52),("*لمامتك…",8.0),
         ("وقولها",8.8),("إنك",9.12),("*خدته.",9.4)]
GROUPS = [(0,5),(5,8),(8,14),(14,17),(17,20),(20,22),(22,25)]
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

GROUP_END = 10.22
def frame(i):
    tt = i / FPS
    if tt < 3.35:
        img = cam(scene(tt), 1.0 + .015 * tt, W / 2, H / 2 + 80).convert("RGBA"); street_ui(img, tt)
    elif tt < 3.65:
        k = ease((tt - 3.35) / .3)
        a = cam(scene(tt), lerp(1.05, 2.2, k), lerp(W / 2, 470, k), lerp(H / 2 + 80, 1150, k), blur=8 * k)
        b = cam(phone(tt), lerp(1.8, 1.0, k), W / 2, H / 2 + 60, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 5.35:
        img = cam(phone(tt), 1.0 + .01 * (tt - 3.65), W / 2, H / 2 + 60).convert("RGBA")
    elif tt < 5.65:
        k = ease((tt - 5.35) / .3)
        a = cam(phone(tt), lerp(1.02, 1.8, k), W / 2, H / 2 + 60, blur=8 * k)
        b = cam(scene(tt), lerp(1.7, 1.25, k), 470, 1150, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    else:
        k = ease((tt - 7.2) / 1.2)
        z = lerp(1.25, 1.0, k); ccx = lerp(470, W / 2, k); ccy = lerp(1150, H / 2 + 80, k)
        img = cam(scene(tt), z, ccx, ccy).convert("RGBA")
        neck, hip, head = WK[0]
        WK[0] = tuple(((p[0] - ccx) * z + W / 2, (p[1] - ccy) * z + H / 2) for p in (neck, hip, head))
        street_ui(img, tt)
        if T_PLANE <= tt < T_PLANE + .9:
            k = ease((tt - T_PLANE) / .9)
            hx, hy = WK[0][2]
            px, py = lerp(hx + 60, 820, k), lerp(hy + 140, 560, k) - 160 * math.sin(math.pi * k)
            d = ImageDraw.Draw(img)
            d.polygon([(px - 56, py - 16), (px + 42, py - 42), (px + 22, py - 6), (px + 36, py + 36)], fill=YELLOW)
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

# street: night ambience, footsteps, pops, swooshes, stamp thud, warm chord, plane, seen ding
amb = np.convolve(np.random.default_rng(55).standard_normal(n), np.ones(600) / 600, mode="same"); mix += amb * 6
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
def ding(tp, g=.2):
    for j, m in enumerate([88, 95]): add(piano(m, 1.0, 1.0), tp + j * .08, g)
stp = np.arange(int(.08 * SR)) / SR
st = np.random.default_rng(3).standard_normal(len(stp)) * np.exp(-stp * 60)
step_t = 1 / (2 * STEP_HZ)
tq0 = 0.0
while tq0 < DUR - .1:
    add(st, tq0, .05); tq0 += step_t
for w_, ts in WORDS:
    if w_.startswith("*"): pop(ts + VD, .12)
ding(T_SAY, .12)
for _, t0 in OLD: pop(t0, .08)
add(WH, 3.3, .5); add(WH[::-1].copy(), 5.3, .4)
tq = np.arange(int(.3 * SR)) / SR; add(np.sin(2 * np.pi * 70 * tq) * np.exp(-tq * 14), T_COLD + .1, .45)
for j, m in enumerate([76, 79, 84, 88]): add(piano(m, 1.8, 1.0), T_THING + j * .09, .1)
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
