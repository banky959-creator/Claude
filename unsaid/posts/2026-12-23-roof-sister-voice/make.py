# [STORY v2] Reel: "أختك الكبيرة بقالها أسبوع بتطلع السطح لوحدها…" (setting: family rooftop at night, stairwell door behind her) — 1080x1920, 30fps, 22.5s
# head fake: you think she is upset or hiding something; she is replaying an old voice note from you as a kid. CTA: send it to your sister. Hook fully readable on frame 0 (README rule 1).
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 22.5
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


# ---------- world: family rooftop at night; your big sister on the ledge, the stairwell door behind her ----------
TAU = 2 * math.pi
def lf(n): return TAU * n / DUR
ROOF = 1460; LEDGE = 1390
F_CARD = font(46, b"Bold"); F_CS = font(38, b"SemiBold"); F_ROW = font(44, b"Bold"); F_ROWS = font(36, b"SemiBold")
F_PIN = font(44, b"Black"); F_CHAT = font(52, b"SemiBold"); F_BIG = font(60, b"Black")
T_WEEK = 1.32 + VD; T_ALONE = 2.48 + VD; T_ANGRY = 4.72 + VD; T_HIDE = 6.08 + VD
T_DOOR = 7.6 + VD; T_FOUND = 8.6 + VD; T_VOICE = 9.92 + VD; T_OLD = 10.64 + VD; T_KID = 12.24 + VD
T_LINE = 13.333 + VD; T_GIVE = 14.32 + VD; T_NOT = 16.24 + VD; T_MISS = 17.8 + VD; T_PLANE = 18.96 + VD
T_SEEN = 20.48 + VD; END_OUT = 21.5
rng3 = np.random.default_rng(23)
CITY = []
x = -30
while x < W + 30:
    w = rng3.uniform(80, 170); h = rng3.uniform(160, 420)
    CITY.append((x, w, h, [(rng3.uniform(0, 1) < .3) for _ in range(50)], rng3.uniform(0, 6.3))); x += w + rng3.uniform(2, 14)
SIS = (470, LEDGE - 20)
DOOR_GLOW = glow_img(520, 700, (255, 200, 130, 120), 70)
HEART_GLOW = glow_img(360, 360, (245, 185, 66, 120), 50)

def heart_poly(cx, cy, s):
    return [(cx + s * 16 * math.sin(t) ** 3, cy - s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in np.linspace(0, TAU, 60)]

def sister(d, x, y, col, tt, turn=0.0):
    br = 3 * math.sin(lf(4) * tt)
    hip = (x, y); neck = (x + 30, y - 225 + br); r = 56
    hc = (neck[0] + 22 - 30 * turn, neck[1] - r + 10)
    knee = (x + 150, y + 8); foot = (x + 140, y + 150)
    hs = 1 - 2 * turn                                              # hair falls on the back side
    d.polygon([(hc[0] - hs * 40, hc[1] - 40), (hc[0] - hs * 78, hc[1] + 20), (hc[0] - hs * 70, hc[1] + r + 70),
               (hc[0] - hs * 30, hc[1] + r + 50), (hc[0], hc[1])], fill=col)
    d.line([hip, knee, foot], fill=col, width=10, joint="curve")
    d.line([hip, neck], fill=col, width=10)
    ph = (x + 175, y - 95)
    d.line([(neck[0] + 4, neck[1] + 50), (x + 110, y - 40), ph], fill=col, width=10, joint="curve")
    d.ellipse([hc[0] - r, hc[1] - r, hc[0] + r, hc[1] + r], fill=(18, 22, 44), outline=col, width=9)
    ex = hc[0] + lerp(24, -24, turn)
    d.ellipse([ex - 8, hc[1] + 22 - 9, ex + 8, hc[1] + 22 + 9], fill=col)
    return ph, hc

def door_amt(tt): return ease((tt - T_DOOR) / .45) * (1 - ease((tt - END_OUT) / .4))
def turn_amt(tt): return ease((tt - T_NOT) / .5) * (1 - ease((tt - END_OUT) / .4))

def roof(tt):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, .9)
    img.alpha_composite(MOON_GLOW, (860 - MOON_GLOW.width // 2, 600 - MOON_GLOW.height // 2))
    d = ImageDraw.Draw(img); d.ellipse([825, 565, 895, 635], fill=(235, 232, 205))
    base_y = 1240
    for (bx, bw, bh, wins, ph) in CITY:
        d.rectangle([bx, base_y - bh, bx + bw, base_y], fill=(20, 26, 52))
        k = 0
        for wy in range(int(base_y - bh + 14), base_y - 20, 44):
            for wx in range(int(bx + 12), int(bx + bw - 20), 34):
                if wins[k % 50]:
                    fl = .8 + .2 * math.sin(lf(2) * tt + ph + k)
                    d.rectangle([wx, wy, wx + 14, wy + 20], fill=(int(170 * fl), int(138 * fl), int(66 * fl)))
                k += 1
    d.rectangle([0, ROOF, W, H], fill=(14, 16, 32))
    d.rectangle([0, LEDGE, W, ROOF], fill=(44, 50, 84)); d.rectangle([0, LEDGE - 12, W, LEDGE], fill=(58, 64, 100))
    # stairwell hut on the left, its door behind her
    d.rectangle([0, 1000, 300, ROOF], fill=(34, 40, 72)); d.rectangle([0, 990, 320, 1010], fill=(48, 54, 90))
    dx0, dx1, dy0, dy1 = 90, 230, 1150, ROOF
    da = door_amt(tt)
    if da > 0:
        g = DOOR_GLOW.copy(); g.putalpha(g.getchannel("A").point(lambda v: int(v * da)))
        img.alpha_composite(g, (int((dx0 + dx1) / 2 - g.width / 2 + 120), int(dy0 + 160 - g.height / 2))); d = ImageDraw.Draw(img)
        d.rectangle([dx0, dy0, dx1, dy1], fill=tuple(int(lerp(a, b, da)) for a, b in zip((22, 26, 50), (255, 214, 150))))
        sp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sp).polygon([(dx1, dy1), (dx0, dy1), (dx0 + 330 * da, H - 120), (dx1 + 520 * da, H - 120)], fill=(255, 214, 150, int(60 * da)))
        img.alpha_composite(sp.filter(ImageFilter.GaussianBlur(18))); d = ImageDraw.Draw(img)
        # you, small, in the doorway
        yc = (40, 34, 50)
        hx, hy = 160, dy0 + 70
        d.ellipse([hx - 30, hy - 30, hx + 30, hy + 30], outline=yc + (int(255 * da),), width=6)
        d.line([hx, hy + 30, hx, hy + 170], fill=yc + (int(255 * da),), width=7)
        d.line([hx, hy + 170, hx - 24, dy1 - 6], fill=yc + (int(255 * da),), width=7); d.line([hx, hy + 170, hx + 24, dy1 - 6], fill=yc + (int(255 * da),), width=7)
        d.line([hx, hy + 70, hx - 40, hy + 140], fill=yc + (int(255 * da),), width=7); d.line([hx, hy + 70, hx + 40, hy + 140], fill=yc + (int(255 * da),), width=7)
        dw = (dx1 - dx0) * (1 - .8 * da)                              # door swings open
        d.polygon([(dx0, dy0), (dx0 + dw, dy0 + 20 * da), (dx0 + dw, dy1 - 20 * da), (dx0, dy1)], fill=(60, 52, 60))
    else:
        d.rectangle([dx0, dy0, dx1, dy1], fill=(60, 52, 60)); d.ellipse([dx1 - 34, 1300, dx1 - 20, 1314], fill=(150, 140, 120))
    # water tank on the right
    tc = (36, 42, 74)
    for lx in (840, 1000): d.line([lx, LEDGE - 210, lx + 10, LEDGE], fill=tc, width=12)
    d.rounded_rectangle([800, LEDGE - 470, 1040, LEDGE - 200], 40, fill=tc)
    for yy in (LEDGE - 400, LEDGE - 300): d.line([808, yy, 1032, yy], fill=(28, 32, 60), width=6)
    # laundry line with sheets swaying (loop-safe)
    y0, y1 = 860, 820
    pts = [(xx, lerp(y0, y1, xx / W) + 36 * math.sin(math.pi * xx / W)) for xx in range(0, W + 1, 20)]
    d.line(pts, fill=(90, 96, 130), width=3)
    for k, (cx, cw, chh, col) in enumerate(((380, 120, 160, (150, 110, 120)), (560, 90, 120, (90, 120, 150)), (700, 110, 140, (140, 130, 90)))):
        cy = lerp(y0, y1, cx / W) + 36 * math.sin(math.pi * cx / W)
        sw = 10 * math.sin(lf(2) * tt + k * 1.3)
        d.polygon([(cx - cw / 2, cy), (cx + cw / 2, cy), (cx + cw / 2 + sw, cy + chh), (cx - cw / 2 + sw, cy + chh)], fill=col)
    # big sister on the ledge, phone glowing
    g = PHONE_GLOW.copy().resize((320, 320)); img.alpha_composite(g, (SIS[0] + 175 - 160, SIS[1] - 95 - 160)); d = ImageDraw.Draw(img)
    tu = turn_amt(tt)
    ph, hc = sister(d, SIS[0], SIS[1], (245, 226, 230), tt, tu)
    d.rounded_rectangle([ph[0] - 4, ph[1] - 34, ph[0] + 26, ph[1] + 20], 6, fill=(200, 220, 255), outline=WHITE, width=3)
    if tu > .6:                                                    # small smile once she turns
        d.arc([hc[0] - 44, hc[1] + 10, hc[0] - 4, hc[1] + 40], 20, 160, fill=(245, 226, 230), width=5)
    return img, hc

def pill(s, fill, txt=(18, 20, 36)):
    L = text_layer(s, F_PIN, txt + (255,), False)
    bb = Image.new("RGBA", (L.width + 44, L.height + 12), (0, 0, 0, 0))
    ImageDraw.Draw(bb).rounded_rectangle([0, 0, bb.width - 1, bb.height - 1], 34, fill=fill + (255,)); bb.alpha_composite(L, (22, 6))
    return bb
P_WEEK = pill("٧ ليالي", YELLOW); P_ALONE = pill("لوحدها", (50, 58, 96), WHITE)
P_ANGRY = pill("زعلانة مني؟", (50, 58, 96), WHITE); P_HIDE = pill("مخبية حاجة؟", (50, 58, 96), WHITE)
def roof_ui(img, tt, hc):
    for P, t0, (x, y) in ((P_WEEK, T_WEEK, (640, 980)), (P_ALONE, T_ALONE, (420, 1080))):
        if t0 <= tt < 4.1:
            k = (tt - t0) / .3; a = 1 - clamp((tt - 3.75) / .25)
            paste_scaled(img, P, x, y + 4 * math.sin(lf(9) * tt), back(k) if k < 1 else 1, a * clamp(k * 3))
    if T_MISS <= tt < END_OUT + .3:                                 # heart over her head
        k = (tt - T_MISS) / .4; a = 1 - clamp((tt - END_OUT) / .3)
        s = 5.2 * (back(k) if k < 1 else 1 + .04 * math.sin(lf(10) * tt))
        hx, hy = hc[0] - 10, hc[1] - 170
        g = HEART_GLOW.copy(); g.putalpha(g.getchannel("A").point(lambda v: int(v * a)))
        img.alpha_composite(g, (int(hx - 180), int(hy - 180)))
        d = ImageDraw.Draw(img); d.polygon(heart_poly(hx, hy, s), fill=YELLOW + (int(255 * a * clamp(k * 3)),))

# ---------- phone frame shared by both close-ups ----------
PX, PY, PW, PH = 150, 520, 780, 1260
def phone_shell(bg):
    img = bg.filter(ImageFilter.BoxBlur(14)); img.alpha_composite(Image.new("RGBA", (W, H), (6, 8, 18, 150))); d = ImageDraw.Draw(img)
    d.rounded_rectangle([PX - 8, PY - 8, PX + PW + 8, PY + PH + 8], 92, fill=(60, 80, 160, 90))
    d.rounded_rectangle([PX, PY, PX + PW, PY + PH], 84, fill=(12, 15, 30), outline=(90, 100, 150), width=6)
    sx, sy, sw = PX + 22, PY + 22, PW - 44
    d.rounded_rectangle([sx, sy, sx + sw, sy + 170], 60, fill=(22, 27, 52))
    return img, d, sx, sy, sw

def chat_bubble(s, mine, f=None):
    f = f or F_CHAT
    L = text_layer(s, f, ((18, 20, 36) if mine else WHITE) + (255,), False)
    bb = Image.new("RGBA", (L.width + 56, L.height + 20), (0, 0, 0, 0))
    ImageDraw.Draw(bb).rounded_rectangle([0, 0, bb.width - 1, bb.height - 1], 42, fill=(YELLOW if mine else (40, 48, 90)) + (255,))
    bb.alpha_composite(L, (28, 10)); return bb

# your phone: you asked her, she saw it, no answer
B_ASK = chat_bubble("إنتي كويسة؟", True)
def your_phone(tt):
    bg, _ = roof(tt)
    img, d, sx, sy, sw = phone_shell(bg)
    d.ellipse([sx + sw - 130, sy + 40, sx + sw - 40, sy + 130], fill=(200, 120, 140)); T(d, (sx + sw - 85, sy + 85), "أ", F_ROW, WHITE, anchor="mm")
    T(d, (sx + sw - 155, sy + 50), "أختي", F_ROW, WHITE, anchor="ra")
    T(d, (sx + sw / 2, sy + 230), "النهارده", F_CS, MUTED, anchor="ma")
    k = (tt - 4.25) / .3
    paste_scaled(img, B_ASK, sx + sw - 40 - B_ASK.width / 2, sy + 360, back(k) if k < 1 else 1, clamp(k * 3))
    d = ImageDraw.Draw(img)
    if tt >= 4.7:
        T(d, (sx + sw - 40, sy + 420), "اتشافت ١١:٤٠", F_ROWS, (120, 220, 150), anchor="ra")
    if 5.0 <= tt < 6.0:                                            # she starts typing… and stops
        a = math.sin(math.pi * clamp((tt - 5.0) / 1.0))
        d.rounded_rectangle([sx + 40, sy + 500, sx + 220, sy + 580], 40, fill=(40, 48, 90, int(255 * a)))
        for q in range(3):
            bob = 8 * math.sin(tt * 12 + q)
            d.ellipse([sx + 80 + q * 46 - 10, sy + 540 - 10 + bob, sx + 80 + q * 46 + 10, sy + 540 + 10 + bob], fill=(170, 176, 210, int(255 * a)))
    for P, t0, y in ((P_ANGRY, T_ANGRY, sy + 820), (P_HIDE, T_HIDE, sy + 940)):
        if tt >= t0:
            k = (tt - t0) / .3
            paste_scaled(img, P, sx + sw / 2, y, back(k) if k < 1 else 1, clamp(k * 3))
    return img

# her phone: the old voice note from you, as a kid
rngw = np.random.default_rng(7)
WAVE = [abs(math.sin(i * .7)) * .6 + rngw.uniform(.15, .45) for i in range(28)]
def her_phone(tt):
    bg, _ = roof(tt)
    img, d, sx, sy, sw = phone_shell(bg)
    d.ellipse([sx + sw - 130, sy + 40, sx + sw - 40, sy + 130], fill=(70, 86, 160)); T(d, (sx + sw - 85, sy + 85), "ص", F_ROW, WHITE, anchor="mm")
    T(d, (sx + sw - 155, sy + 50), "أخويا الصغير", F_ROW, WHITE, anchor="ra")
    if tt >= T_OLD:                                                 # date chip: years ago
        k = (tt - T_OLD) / .3
        P = pill("١٢ أغسطس ٢٠١١", (50, 58, 96), WHITE)
        paste_scaled(img, P, sx + sw / 2, sy + 250, back(k) if k < 1 else 1, clamp(k * 3))
    # the voice note bubble (incoming, left)
    k = (tt - T_VOICE) / .3
    if k > 0:
        V = Image.new("RGBA", (600, 150), (0, 0, 0, 0)); vd = ImageDraw.Draw(V)
        vd.rounded_rectangle([0, 0, 599, 149], 50, fill=(40, 48, 90, 255))
        prog = clamp((tt - T_VOICE - .2) / (16.2 - T_VOICE - .2))
        vd.ellipse([24, 35, 104, 115], fill=YELLOW + (255,))
        if prog < 1 and tt > T_VOICE + .2:                          # pause icon while playing
            vd.rectangle([50, 55, 60, 95], fill=(18, 20, 36)); vd.rectangle([68, 55, 78, 95], fill=(18, 20, 36))
        else:
            vd.polygon([(54, 52), (54, 98), (88, 75)], fill=(18, 20, 36))
        for i, a in enumerate(WAVE):
            bx = 134 + i * 12; hgt = 10 + 70 * a
            on = i / len(WAVE) < prog
            vd.rounded_rectangle([bx, 75 - hgt / 2, bx + 6, 75 + hgt / 2], 3, fill=(YELLOW if on else (110, 118, 160)) + (255,))
        secs = int(prog * 7)
        vd.text((560, 118), f"0:0{secs}", font=F_ROWS, fill=MUTED, anchor="rs")
        paste_scaled(img, V, sx + 40 + 300, sy + 420, back(k) if k < 1 else 1, clamp(k * 3))
    if tt >= T_KID:                                                 # you, aged 8
        k = (tt - T_KID) / .3
        P = pill("إنت • ٨ سنين", YELLOW)
        paste_scaled(img, P, sx + 40 + P.width / 2, sy + 590, back(k) if k < 1 else 1, clamp(k * 3))
    if tt >= T_LINE:                                                # the line itself, as a card
        k = (tt - T_LINE) / .35
        C = Image.new("RGBA", (680, 300), (0, 0, 0, 0)); cd = ImageDraw.Draw(C)
        cd.rounded_rectangle([0, 0, 679, 299], 46, fill=(255, 246, 220, 255))
        T(cd, (340, 40), "«لما أكبر…", F_BIG, (18, 20, 36), anchor="ma")
        hl = clamp((tt - T_GIVE) / .25)
        if hl > 0:
            L = text_layer("هجيبلك كل حاجة»", F_BIG, (18, 20, 36, 255), False)
            box = Image.new("RGBA", (L.width + 40, L.height + 10), (0, 0, 0, 0))
            ImageDraw.Draw(box).rounded_rectangle([0, 0, box.width - 1, box.height - 1], 24, fill=YELLOW + (int(255 * hl),))
            box.alpha_composite(L, (20, 5)); C.alpha_composite(box, (int(340 - box.width / 2), 150))
        paste_scaled(img, C, sx + sw / 2, sy + 830, back(k) if k < 1 else 1, clamp(k * 3), rot=-2)
    if tt >= 15.2:                                                  # her reply under it, from back then
        k = (tt - 15.2) / .3
        B = chat_bubble("ماشي يا حبيبي 🤍".replace(" 🤍", ""), True, F_CS)
        paste_scaled(img, B, sx + sw - 40 - B.width / 2, sy + 1080, back(k) if k < 1 else 1, clamp(k * 3))
    return img

# ---------- end: the sister chat card ----------
def sis_card(img, tt):
    if tt < T_PLANE + .9: return
    a = clamp((tt - T_PLANE - .9) / .3) * (1 - clamp((tt - END_OUT) / .4))
    if a <= 0: return
    L = Image.new("RGBA", (880, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([0, 0, 879, 169], 46, fill=(30, 36, 66, 245), outline=(90, 100, 150, 255), width=3)
    d.ellipse([770, 45, 850, 125], fill=(200, 120, 140), outline=WHITE, width=3); T(d, (810, 85), "أ", F_CARD, WHITE, anchor="mm")
    T(d, (745, 28), "أختي", F_CARD, WHITE, anchor="ra")
    seen = tt >= T_SEEN
    T(d, (745, 96), "اتشافت" if seen else "بعتّلها ريل", F_CS, (120, 220, 150) if seen else (220, 222, 235), anchor="ra")
    if seen:
        k = clamp((tt - T_SEEN - .2) / .3)
        if k > 0: d.polygon(heart_poly(90, 85, 2 * (.6 + .4 * k)), fill=YELLOW + (int(255 * k),))
    k = (tt - T_PLANE - .9) / .35
    paste_scaled(img, L, W / 2, 700 - 60 * (1 - ease(k)), 1, a)

_sc = np.zeros((560, W, 4), np.uint8); _sc[:, :, :3] = (8, 10, 22)
_sc[:, :, 3] = (235 * np.clip(1.15 - np.linspace(0, 1, 560), 0, 1) ** 1.4).astype(np.uint8)[:, None]
SCRIM = Image.fromarray(_sc, "RGBA")
WORDS = [("أختك",.08),("الكبيرة",.48),("بقالها",.92),("*أسبوع",1.32),
         ("بتطلع",1.8),("السطح",2.12),("*لوحدها",2.48),("بالليل.",3.0),
         ("وإنت",3.92),("فاكر",4.24),("إنها",4.48),("*زعلانة",4.72),("منك…",5.12),
         ("أو",5.96),("*مخبية",6.08),("حاجة.",6.6),
         ("*طلعتلها…",7.6),
         ("لقيتها",8.6),("ماسكة",9.013),("*الموبايل،",9.24),
         ("وبتسمع",9.92),("فويس",10.4),("*قديم…",10.64),
         ("منك",11.48),("إنت،",11.72),("وإنت",11.973),("*صغير:",12.24),
         ("«لما",13.333),("أكبر…",13.56),
         ("*هجيبلك",14.32),("كل",14.96),("حاجة».",15.16),
         ("هي",16.24),("مش",16.4),("*زعلانة…",16.56),
         ("إنت",17.48),("*وحشتها.",17.8),
         ("ابعتها",18.96),("*لأختك…",19.32),
         ("وقولها",20.08),("إنك",20.48),("لسه",20.76),("*فاكر.",20.96)]
GROUPS = [(0,4),(4,8),(8,13),(13,16),(16,17),(17,20),(20,23),(23,27),(27,29),(29,32),(32,35),(35,37),(37,39),(39,43)]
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

GROUP_END = 21.95
F_BEAT = font(34, b"Bold")
def beat_dots(img, tt):
    beat = 0 if (tt < 3.9 or tt > GROUP_END) else 1 if tt < 7.4 else 2 if tt < 16.2 else 3
    d = ImageDraw.Draw(img)
    for j in range(4):
        cx, cy = 1000 - j * 58, 120
        on = j <= beat
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(YELLOW + (255,)) if on else (40, 46, 78, 255), outline=(90, 100, 150, 255), width=2)
        T(d, (cx, cy + 1), "١٢٣٤"[j], F_BEAT, (18, 20, 36) if on else MUTED, anchor="mm")

FOC = (SIS[0] + 120, SIS[1] - 200)
def frame(i):
    tt = i / FPS
    if tt < 3.9:
        r, hc = roof(tt)
        img = cam(r, 1.0 + .012 * tt, W / 2, H / 2).convert("RGBA"); roof_ui(img, tt, hc)
    elif tt < 4.25:
        k = ease((tt - 3.9) / .35)
        r, _ = roof(tt)
        a = cam(r, lerp(1.05, 2.6, k), lerp(W / 2, FOC[0], k), lerp(H / 2, FOC[1], k), blur=8 * k)
        b = cam(your_phone(tt), lerp(1.8, 1.0, k), W / 2, H / 2 + 60, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 7.3:
        img = cam(your_phone(tt), 1.0 + .01 * (tt - 4.25), W / 2, H / 2 + 60).convert("RGBA")
    elif tt < 7.65:
        k = ease((tt - 7.3) / .35)
        r, _ = roof(tt)
        a = cam(your_phone(tt), lerp(1.03, 1.8, k), W / 2, H / 2 + 60, blur=8 * k)
        b = cam(r, lerp(1.6, 1.0, k), W / 2, H / 2, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 9.9:
        k = ease((tt - T_FOUND) / 1.2)
        r, hc = roof(tt)
        img = cam(r, lerp(1.0, 1.45, k), lerp(W / 2, FOC[0], k), lerp(H / 2, FOC[1], k)).convert("RGBA")
    elif tt < 10.25:
        k = ease((tt - 9.9) / .35)
        r, _ = roof(tt)
        a = cam(r, lerp(1.45, 3.2, k), FOC[0], lerp(FOC[1], SIS[1] - 95, k), blur=8 * k)
        b = cam(her_phone(tt), lerp(1.8, 1.0, k), W / 2, H / 2 + 60, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 16.2:
        z = 1.0 + .006 * (tt - 10.25)
        if T_GIVE <= tt < T_GIVE + .4: z += .04 * math.sin(math.pi * (tt - T_GIVE) / .4)
        img = cam(her_phone(tt), z, W / 2, H / 2 + 60).convert("RGBA")
    elif tt < 16.55:
        k = ease((tt - 16.2) / .35)
        r, _ = roof(tt)
        a = cam(her_phone(tt), lerp(1.04, 1.8, k), W / 2, H / 2 + 60, blur=8 * k)
        b = cam(r, lerp(1.8, 1.25, k), FOC[0], FOC[1], blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    else:
        k = ease((tt - 18.8) / 1.2)
        r, hc = roof(tt)
        img = cam(r, lerp(1.25, 1.0, k), lerp(FOC[0], W / 2, k), lerp(FOC[1], H / 2, k)).convert("RGBA")
        z = lerp(1.25, 1.0, k); ccx = lerp(FOC[0], W / 2, k); ccy = lerp(FOC[1], H / 2, k)
        hc2 = ((hc[0] - ccx) * z + W / 2, (hc[1] - ccy) * z + H / 2)
        roof_ui(img, tt, hc2)
        if T_PLANE <= tt < T_PLANE + 1.0:
            k = ease((tt - T_PLANE) / 1.0)
            px, py = lerp(540, 900, k), lerp(1900, 700, k) - 160 * math.sin(math.pi * k)
            d = ImageDraw.Draw(img)
            d.polygon([(px - 56, py - 16), (px + 42, py - 42), (px + 22, py - 6), (px + 36, py + 36)], fill=YELLOW)
        sis_card(img, tt)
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

# rooftop: wind bed, pops, door creak, voice-note click, warm chord on the line, plane, seen ding
wind = np.convolve(np.random.default_rng(123).standard_normal(n), np.ones(700) / 700, mode="same")
mix += wind * 8 * (1 + .3 * np.sin(2 * np.pi * ta * 2 / DUR))
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
def ding(tp, g=.2):
    for j, m in enumerate([88, 95]): add(piano(m, 1.0, 1.0), tp + j * .08, g)
for w_, ts in WORDS:
    if w_.startswith("*"): pop(ts + VD, .12)
for t0 in (T_WEEK, T_ALONE, T_ANGRY, T_HIDE, T_OLD, T_KID): pop(t0, .14)
add(WH, 3.85, .5); add(WH[::-1].copy(), 7.25, .4); add(WH, 9.85, .5); add(WH[::-1].copy(), 16.15, .45)
cq = np.arange(int(.7 * SR)) / SR                                    # door creak
add(np.sin(2 * np.pi * (180 + 60 * np.sin(cq * 9)) * cq) * np.exp(-cq * 3) * (np.random.default_rng(5).standard_normal(len(cq)) * .3 + 1), T_DOOR, .05)
tq = np.arange(int(.05 * SR)) / SR; add(np.sin(2 * np.pi * 1500 * tq) * np.exp(-tq * 90), T_VOICE + .2, .25)
for j, m in enumerate([72, 76, 79, 84]): add(piano(m, 2.2, 1.0), T_GIVE + j * .1, .11)
for j, m in enumerate([79, 84, 88]): add(piano(m, 1.8, 1.0), T_MISS + j * .08, .1)
add(WH[::-1].copy(), T_PLANE, .7)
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
