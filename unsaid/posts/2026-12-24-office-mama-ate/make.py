# [SHORT v2] Reel: "مامتك لما بتتصل تسألك: كلت؟…" (setting: office after hours, phone buzzing on the desk) — 1080x1920, 30fps, 9.9s
# CTA: send it to your mom and call her yourself today. Hook fully readable on frame 0 (HANDOFF Format v2 #8).
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 9.9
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
# ---------- world: office after hours (night) / next morning ----------
FLOOR = 1700; DESK_Y = 1330; WIN0, WIN1 = 380, 1000
F_CLK = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 50)
rng3 = np.random.default_rng(21)
SKY = []
x = -20
while x < W:
    w = rng3.uniform(90, 190); h = rng3.uniform(220, 520)
    wins = [(rng3.uniform(0, 1) < .3) for _ in range(60)]
    SKY.append((x, w, h, wins)); x += w + rng3.uniform(4, 22)

def sky_grad(top, bot):
    a = np.zeros((WIN1 - WIN0, W, 4), np.uint8); t_ = np.linspace(0, 1, WIN1 - WIN0)[:, None]
    for c in range(3): a[:, :, c] = (top[c] * (1 - t_) + bot[c] * t_).astype(np.uint8)
    a[:, :, 3] = 255
    return Image.fromarray(a, "RGBA")
SKY_N = sky_grad((10, 14, 36), (30, 38, 78)); SKY_M = sky_grad((150, 190, 235), (250, 205, 160))
LAMP_CONE = Image.new("RGBA", (W, H), (0, 0, 0, 0))
_d = ImageDraw.Draw(LAMP_CONE)
_d.polygon([(905, 1185), (700, DESK_Y + 4), (1080, DESK_Y + 4)], fill=(245, 205, 120, 60))
_d.ellipse([640, DESK_Y - 30, 1080, DESK_Y + 40], fill=(245, 205, 120, 50))
LAMP_CONE = LAMP_CONE.filter(ImageFilter.GaussianBlur(26))
SUN = glow_img(900, 700, (255, 220, 160, 70), 90)

def seated(d, x, y, col, tt, look=0.0):
    """profile figure on a chair facing right, hands on the keyboard. look: 0 = at screen, 1 = up at the boss"""
    br = 4 * math.sin(lf(3) * tt)   # breathing (period divides the loop)
    hip = (x, y); neck = (x + 22, y - 235 + br)
    r = 58; hc = (neck[0] + 18 + 10 * look, neck[1] - r + 6)
    # chair
    d.line([(x - 70, y + 30), (x + 110, y + 30)], fill=(60, 66, 100), width=14)
    d.line([(x - 70, y + 30), (x - 95, y - 210)], fill=(60, 66, 100), width=14)
    d.line([(x + 20, y + 30), (x + 20, FLOOR - 40)], fill=(60, 66, 100), width=10)
    d.line([(x - 50, FLOOR - 20), (x + 90, FLOOR - 20)], fill=(60, 66, 100), width=10)
    # legs
    knee = (x + 175, y + 10); foot = (x + 185, FLOOR - 6)
    d.line([hip, knee, foot], fill=col, width=10, joint="curve"); d.line([foot, (foot[0] + 34, foot[1])], fill=col, width=10)
    d.line([hip, neck], fill=col, width=10)
    sh = (neck[0] + 4, neck[1] + 48)
    d.line([sh, (x + 120, y - 70), (x + 215, DESK_Y - 16)], fill=col, width=10, joint="curve")
    d.ellipse([hc[0] - r, hc[1] - r, hc[0] + r, hc[1] + r], fill=(18, 22, 44), outline=col, width=9)
    ex, ey = hc[0] + 26, hc[1] + 10 - 26 * look
    d.ellipse([ex - 8, ey - 9, ex + 8, ey + 9], fill=col)

def boss_fig(d, x, tt, a):
    col = tuple(int(c * a + 30 * (1 - a)) for c in (225, 228, 240))
    r = 60; hy = 1000
    d.ellipse([x - r, hy - r, x + r, hy + r], fill=(26, 30, 56), outline=col, width=9)
    d.ellipse([x - 34, hy + 2, x - 18, hy + 20], fill=col)
    d.line([x, hy + r, x, hy + r + 260], fill=col, width=10)
    d.line([x, hy + r + 50, x - 70, hy + r + 150, x - 105, hy + r + 120], fill=col, width=10, joint="curve")  # hand with mug
    d.rounded_rectangle([x - 140, hy + r + 85, x - 96, hy + r + 140], 8, fill=(245, 185, 66))
    d.line([x, hy + r + 50, x + 30, hy + r + 170], fill=col, width=10)

def office(tt, morning=0.0, boss=0.0, look=0.0):
    img = BASE.copy()
    sky = Image.blend(SKY_N, SKY_M, morning)
    img.alpha_composite(sky, (0, WIN0)); d = ImageDraw.Draw(img)
    if morning < 1:
        for (sx_, sy_, r, ph, sp) in STARS:
            if sy_ < WIN0 + 20 or sy_ > WIN1 - 200: continue
            tw = .5 + .5 * math.sin(lf(max(1, round(sp * 3))) * tt + ph); v = int((90 + 150 * tw) * (1 - morning))
            d.ellipse([sx_ - r, sy_ - r, sx_ + r, sy_ + r], fill=(v, v, min(255, v + 25)))
    if morning > 0:
        S2 = SUN.copy(); S2.putalpha(S2.getchannel("A").point(lambda v: int(v * morning)))
        img.alpha_composite(S2, (W // 2 - S2.width // 2, WIN1 - 150 - S2.height // 2)); d = ImageDraw.Draw(img)
    bc = tuple(int(lerp(a_, b_, morning)) for a_, b_ in zip((17, 22, 46), (120, 140, 180)))
    wc = tuple(int(lerp(a_, b_, morning)) for a_, b_ in zip((170, 138, 66), (150, 170, 205)))
    for (bx, bw, bh, wins) in SKY:
        d.rectangle([bx, WIN1 - bh, bx + bw, WIN1], fill=bc)
        k = 0
        for wy in range(int(WIN1 - bh + 14), WIN1 - 30, 46):
            for wx in range(int(bx + 14), int(bx + bw - 24), 38):
                if wins[k % 60]: d.rectangle([wx, wy, wx + 16, wy + 22], fill=wc)
                k += 1
    # window frame + mullions
    fc = tuple(int(lerp(a_, b_, morning)) for a_, b_ in zip((40, 46, 78), (200, 200, 210)))
    for mx in range(0, W + 1, 270): d.rectangle([mx - 8, WIN0, mx + 8, WIN1], fill=fc)
    d.rectangle([0, WIN0 - 12, W, WIN0 + 6], fill=fc); d.rectangle([0, WIN1 - 6, W, WIN1 + 14], fill=fc)
    # wall + floor
    wall = tuple(int(lerp(a_, b_, morning)) for a_, b_ in zip((16, 20, 42), (205, 196, 182)))
    flo = tuple(int(lerp(a_, b_, morning)) for a_, b_ in zip((11, 13, 28), (150, 140, 128)))
    d.rectangle([0, WIN1 + 14, W, FLOOR], fill=wall); d.rectangle([0, FLOOR, W, H], fill=flo)
    # ceiling lights
    for cx_ in (190, 540, 890):
        on = morning
        d.rounded_rectangle([cx_ - 110, 352, cx_ + 110, 368], 6, fill=tuple(int(lerp(a_, b_, on)) for a_, b_ in zip((40, 46, 78), (255, 248, 225))))
    # empty desks in the back (dark monitors at night)
    dk = tuple(int(lerp(a_, b_, morning)) for a_, b_ in zip((28, 34, 62), (120, 110, 100)))
    for bx in (40, 700):
        d.rectangle([bx, 1210, bx + 300, 1226], fill=dk)
        d.rectangle([bx + 100, 1120, bx + 210, 1196], fill=dk); d.rectangle([bx + 148, 1196, bx + 162, 1210], fill=dk)
    # clock
    d.rounded_rectangle([555, 1030, 805, 1110], 20, fill=(14, 16, 32), outline=(70, 80, 120), width=4)
    clk = "09:00 AM" if morning > .5 else "11:00 PM"
    d.text((680, 1071), clk, font=F_CLK, fill=(235, 90, 80) if morning <= .5 else (120, 220, 150), anchor="mm")
    if boss > 0: boss_fig(d, 950, tt, boss)
    # lamp cone (night)
    if morning < 1:
        L = LAMP_CONE.copy(); L.putalpha(L.getchannel("A").point(lambda v: int(v * (1 - morning))))
        img.alpha_composite(L); d = ImageDraw.Draw(img)
    # figure (lit by the laptop at night)
    gl = PHONE_GLOW.copy().resize((380, 380)); gl.putalpha(gl.getchannel("A").point(lambda v: int(v * (1 - .7 * morning))))
    img.alpha_composite(gl, (470 - 190, 1150 - 190)); d = ImageDraw.Draw(img)
    seated(d, 300, 1370, (235, 235, 242) if morning < .5 else (40, 44, 70), tt, look)
    # desk
    dc = tuple(int(lerp(a_, b_, morning)) for a_, b_ in zip((52, 58, 92), (110, 82, 60)))
    d.rectangle([430, DESK_Y, 1030, DESK_Y + 24], fill=dc)
    d.rectangle([450, DESK_Y + 24, 470, FLOOR], fill=dc); d.rectangle([990, DESK_Y + 24, 1010, FLOOR], fill=dc)
    # laptop (screen faces the figure) + mug
    d.rectangle([505, DESK_Y - 12, 715, DESK_Y], fill=(90, 100, 140))
    d.polygon([(560, DESK_Y - 12), (600, DESK_Y - 190), (622, DESK_Y - 190), (582, DESK_Y - 12)], fill=(110, 120, 165))
    d.rounded_rectangle([760, DESK_Y - 62, 812, DESK_Y], 8, fill=(200, 206, 230)); d.arc([800, DESK_Y - 50, 832, DESK_Y - 16], -90, 90, fill=(200, 206, 230), width=6)
    # desk lamp
    la = int(255 * (1 - boss))
    if la > 0:
        LL = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(LL); lc = (90, 100, 140, 255)
        ld.ellipse([930, DESK_Y - 14, 1010, DESK_Y + 4], fill=lc)
        ld.line([(970, DESK_Y - 8), (945, 1230), (905, 1180)], fill=lc, width=10, joint="curve")
        ld.polygon([(870, 1150), (950, 1175), (925, 1210), (860, 1185)], fill=lc)
        ld.ellipse([880, 1180, 912, 1204], fill=(255, int(230 * (1 - morning) + 100 * morning), 160, 255))
        if la < 255: LL.putalpha(LL.getchannel("A").point(lambda v: v * la // 255))
        img.alpha_composite(LL); d = ImageDraw.Draw(img)
    if morning > 0:   # warm wash
        img.alpha_composite(Image.new("RGBA", (W, H), (255, 225, 180, int(20 * morning))))
    return img

F_CARD = font(46, b"Bold"); F_CS = font(38, b"SemiBold"); F_ROW = font(44, b"Bold"); F_ROWS = font(34, b"SemiBold")
F_PIN = font(44, b"Black"); F_CHAT = font(52, b"SemiBold")
T_CALL = 0.76 + VD; T_ATE = 2.08 + VD; T_NOT = 3.2 + VD; T_FOOD = 3.88 + VD; T_VOICE = 5.04 + VD
T_PLANE = 6.32 + VD; T_RING = 7.1; T_TALK = 8.08 + VD; END_OUT = 9.1
PHONE_XY = (870, DESK_Y - 14)
def heart_poly(cx, cy, s):
    return [(cx + s * 16 * math.sin(t) ** 3, cy - s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in np.linspace(0, TAU, 60)]
def bub(s, mine=False, f=None, fill=None):
    f = f or F_CHAT
    L = text_layer(s, f, ((18, 20, 36) if mine else WHITE) + (255,), False)
    bb = Image.new("RGBA", (L.width + 56, L.height + 20), (0, 0, 0, 0))
    ImageDraw.Draw(bb).rounded_rectangle([0, 0, bb.width - 1, bb.height - 1], 42, fill=(fill or (YELLOW if mine else (40, 48, 90))) + (255,))
    bb.alpha_composite(L, (28, 10)); return bb

def desk_phone(img, tt):
    """phone face-down on the desk, buzzing with mama's call"""
    d = ImageDraw.Draw(img)
    x, y = PHONE_XY
    buzz = 3 * math.sin(tt * 60) if (T_CALL <= tt < 3.0) else 0
    on = T_CALL <= tt < 3.0
    if on:
        g = PHONE_GLOW.copy().resize((300, 300)); img.alpha_composite(g, (x - 150, y - 150)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([x - 50 + buzz, y - 12, x + 50 + buzz, y + 8], 6, fill=(200, 220, 255) if on else (70, 78, 110))

def call_card(img, tt):
    if not (T_CALL <= tt < 3.0): return
    k = (tt - T_CALL) / .3; a = 1 - clamp((tt - 2.75) / .25)
    L = Image.new("RGBA", (880, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([0, 0, 879, 169], 46, fill=(30, 36, 66, 245), outline=(90, 100, 150, 255), width=3)
    d.ellipse([770, 45, 850, 125], fill=(220, 130, 150), outline=WHITE, width=3); T(d, (810, 85), "م", F_CARD, WHITE, anchor="mm")
    T(d, (745, 28), "ماما", F_CARD, WHITE, anchor="ra")
    T(d, (745, 96), "مكالمة فايتة (٣)", F_CS, (235, 110, 100), anchor="ra")
    d.ellipse([40, 50, 110, 120], fill=(70, 190, 120)); d.ellipse([130, 50, 200, 120], fill=(220, 80, 80))
    paste_scaled(img, L, W / 2, 620, back(k) if k < 1 else 1, a * clamp(k * 3))
    if tt >= T_ATE:
        k = (tt - T_ATE) / .3
        B = bub("كلت؟")
        paste_scaled(img, B, 260, 790, back(k) if k < 1 else 1, a * clamp(k * 3))

# phone close-up: every day the same question; it flips to what she means
PX, PY, PW, PH = 150, 520, 780, 1260
DAYS = ["السبت", "الحد", "الاتنين", "التلات", "النهارده"]
B_ATE = bub("كلت؟"); B_MEAN = bub("وحشني صوتك", True)
def phone(tt):
    img = office(tt).filter(ImageFilter.BoxBlur(14)); img.alpha_composite(Image.new("RGBA", (W, H), (6, 8, 18, 150))); d = ImageDraw.Draw(img)
    d.rounded_rectangle([PX - 8, PY - 8, PX + PW + 8, PY + PH + 8], 92, fill=(60, 80, 160, 90))
    d.rounded_rectangle([PX, PY, PX + PW, PY + PH], 84, fill=(12, 15, 30), outline=(90, 100, 150), width=6)
    sx, sy, sw = PX + 22, PY + 22, PW - 44
    d.rounded_rectangle([sx, sy, sx + sw, sy + 170], 60, fill=(22, 27, 52))
    d.ellipse([sx + sw - 130, sy + 40, sx + sw - 40, sy + 130], fill=(220, 130, 150)); T(d, (sx + sw - 85, sy + 85), "م", F_ROW, WHITE, anchor="mm")
    T(d, (sx + sw - 155, sy + 50), "ماما", F_ROW, WHITE, anchor="ra")
    for j, day in enumerate(DAYS):
        t0 = 3.25 + j * .22
        if tt < t0: break
        k = (tt - t0) / .25
        y = sy + 260 + j * 200
        T(ImageDraw.Draw(img), (sx + sw / 2, y - 60), day, F_ROWS, MUTED, anchor="ma")
        tf = T_VOICE + j * .12
        fl = clamp((tt - tf) / .25)
        sc = (back(k) if k < 1 else 1) * (1 - .9 * math.sin(math.pi * fl) * (fl < 1))
        B = B_ATE if fl < .5 else B_MEAN
        x = sx + 40 + B.width / 2 if fl < .5 else sx + 40 + B.width / 2
        paste_scaled(img, B, x, y + 30, max(.05, sc), clamp(k * 3))
    if T_FOOD <= tt < T_VOICE:                                     # strike: it was never about the food
        k = clamp((tt - T_FOOD) / .3)
        d = ImageDraw.Draw(img)
        P = Image.new("RGBA", (560, 120), (0, 0, 0, 0)); pd = ImageDraw.Draw(P)
        pd.rounded_rectangle([0, 0, 559, 119], 30, outline=(235, 80, 70, 255), width=8)
        T(pd, (280, 22), "مش عن الأكل", font(56, b"Black"), (235, 80, 70), anchor="ma")
        paste_scaled(img, P, sx + sw - 300, sy + 640, (1.5 - .5 * ease(k)) if k < 1 else 1, clamp(k * 2.5) * (1 - clamp((tt - T_VOICE + .2) / .2)), rot=-6)
    return img

def ring_card(img, tt):
    if tt < T_RING: return
    a = clamp((tt - T_RING) / .3) * (1 - clamp((tt - END_OUT) / .3))
    if a <= 0: return
    L = Image.new("RGBA", (880, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([0, 0, 879, 169], 46, fill=(30, 36, 66, 245), outline=(90, 100, 150, 255), width=3)
    d.ellipse([770, 45, 850, 125], fill=(220, 130, 150), outline=WHITE, width=3); T(d, (810, 85), "م", F_CARD, WHITE, anchor="mm")
    T(d, (745, 28), "ماما", F_CARD, WHITE, anchor="ra")
    talk = tt >= T_TALK
    secs = int(max(0, tt - T_TALK)) + 1
    T(d, (745, 96), "ردت عليك" if talk else "بيرن…", F_CS, (120, 220, 150) if talk else (220, 222, 235), anchor="ra")
    if talk:
        k = clamp((tt - T_TALK - .1) / .3)
        d.polygon(heart_poly(90, 85, 2 * (.6 + .4 * k)), fill=YELLOW + (int(255 * k),))
    k = (tt - T_RING) / .35
    paste_scaled(img, L, W / 2, 680 - 60 * (1 - ease(k)), 1, a)

_sc = np.zeros((560, W, 4), np.uint8); _sc[:, :, :3] = (8, 10, 22)
_sc[:, :, 3] = (235 * np.clip(1.15 - np.linspace(0, 1, 560), 0, 1) ** 1.4).astype(np.uint8)[:, None]
SCRIM = Image.fromarray(_sc, "RGBA")
WORDS = [("مامتك",.08),("لما",.48),("بتتصل",.76),("تسألك:",1.24),("*«كلت؟»…",2.08),
         ("هي",3.04),("مش",3.2),("بتسأل",3.32),("على",3.72),("*الأكل.",3.88),
         ("هي",4.64),("عايزة",4.76),("تسمع",5.04),("*صوتك.",5.36),
         ("ابعتها",6.32),("*لمامتك…",6.72),
         ("وكلمها",7.56),("*إنت",8.08),("النهارده.",8.36)]
GROUPS = [(0,5),(5,10),(10,14),(14,16),(16,19)]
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

GROUP_END = 9.35
FZ = (780, 1250)
def frame(i):
    tt = i / FPS
    if tt < 3.0:
        k = ease((tt - 2.4) / .6)
        o = office(tt); desk_phone(o, tt)
        img = cam(o, lerp(1.0, 1.2, k), lerp(W / 2, FZ[0], k), lerp(H / 2, FZ[1], k)).convert("RGBA")
        call_card(img, tt)
    elif tt < 3.3:
        k = ease((tt - 3.0) / .3)
        o = office(tt); desk_phone(o, tt)
        a = cam(o, lerp(1.2, 2.8, k), FZ[0], lerp(FZ[1], PHONE_XY[1], k), blur=8 * k)
        b = cam(phone(tt), lerp(1.8, 1.0, k), W / 2, H / 2 + 60, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 6.4:
        img = cam(phone(tt), 1.0 + .01 * (tt - 3.3), W / 2, H / 2 + 60).convert("RGBA")
    elif tt < 6.7:
        k = ease((tt - 6.4) / .3)
        o = office(tt); desk_phone(o, tt)
        a = cam(phone(tt), lerp(1.03, 1.8, k), W / 2, H / 2 + 60, blur=8 * k)
        b = cam(o, lerp(1.6, 1.0, k), W / 2, H / 2, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    else:
        o = office(tt); desk_phone(o, tt); img = o
        if T_PLANE <= tt < T_PLANE + .9:
            k = ease((tt - T_PLANE) / .9)
            px, py = lerp(PHONE_XY[0] - 40, 760, k), lerp(PHONE_XY[1] - 30, 560, k) - 160 * math.sin(math.pi * k)
            d = ImageDraw.Draw(img)
            d.polygon([(px - 56, py - 16), (px + 42, py - 42), (px + 22, py - 6), (px + 36, py + 36)], fill=YELLOW)
        ring_card(img, tt)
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

# office: AC hum, phone buzz, pops, swooshes, stamp thud, flip chimes, plane, ring + pickup
hum = np.sin(2 * np.pi * 60 * ta) * .5 + np.convolve(np.random.default_rng(31).standard_normal(n), np.ones(400) / 400, mode="same") * 6; mix += hum * .4
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
for b0 in (T_CALL, T_CALL + 1.0):
    bq = np.arange(int(.45 * SR)) / SR; add(np.sign(np.sin(2 * np.pi * 150 * bq)) * (np.sin(2 * np.pi * 9 * bq) > 0) * .3, b0, .06)
for w_, ts in WORDS:
    if w_.startswith("*"): pop(ts + VD, .12)
for j in range(5): pop(3.25 + j * .22, .07)
add(WH, 2.95, .5); add(WH[::-1].copy(), 6.35, .4)
tq = np.arange(int(.3 * SR)) / SR; add(np.sin(2 * np.pi * 70 * tq) * np.exp(-tq * 14), T_FOOD + .1, .45)
for j, m in enumerate([76, 79, 83, 86, 88]): add(piano(m, 1.2, 1.0), T_VOICE + j * .12, .08)
add(WH[::-1].copy(), T_PLANE, .65)
rq = np.arange(int(.35 * SR)) / SR; add((np.sin(2 * np.pi * 440 * rq) + np.sin(2 * np.pi * 480 * rq)) * .5, T_RING + .2, .05)
for j, m in enumerate([84, 88, 91]): add(piano(m, 1.4, 1.0), T_TALK + j * .07, .1)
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
