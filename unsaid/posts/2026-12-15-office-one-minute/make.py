# [STORY v2] Reel: "مديرك يبعتلك الساعة حداشر بالليل: «عندك دقيقة بكرة الصبح؟»" (setting: office desk after hours) — 1080x1920, 30fps, 21.8s
# head fake: he lists every mistake and expects to be fired; next morning the boss only asks «إنت كويس؟»
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 21.8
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
    br = 4 * math.sin(tt * 2 * math.pi / 3.633)   # breathing (period divides the loop)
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
    r = 60; hy = 1000 + 3 * math.sin(tt * 2)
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
            tw = .5 + .5 * math.sin(tt * 2.2 * sp + ph); v = int((90 + 150 * tw) * (1 - morning))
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

# ---------- laptop close-up: notes app "غلطاتي" ----------
LX0, LY0, LX1, LY1 = 70, 560, 1010, 1440
F_NOTE = font(50, b"SemiBold"); F_NH = font(56, b"Black"); F_MSG = font(44, b"SemiBold"); F_STAMP = font(120, b"Black")
ITEMS = [("الإيميل اللي اتأخر", 7.36), ("الاجتماع اللي سكتّ فيه", 8.64), ("الإيموجي اللي بعته في الجروب", 9.5), ("إني قلت «حاضر» بسرعة", 10.1)]
ITEM_L = [text_layer(s, F_NOTE, WHITE + (255,), False) for s, _ in ITEMS]
def stamp_layer():
    L = text_layer("هيمشّيني", F_STAMP, RED + (255,), False)
    im = Image.new("RGBA", (L.width + 70, L.height + 30), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([4, 4, im.width - 5, im.height - 5], 30, outline=RED + (255,), width=12, fill=(40, 10, 16, 150))
    im.alpha_composite(L, (35, 15)); return im
STAMP = stamp_layer()
T_STAMP = 11.16 + 0.2
def laptop(tt):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, .4)
    # body + screen
    d.polygon([(LX0 - 40, LY1 + 20), (LX1 + 40, LY1 + 20), (LX1 + 120, LY1 + 240), (LX0 - 120, LY1 + 240)], fill=(70, 78, 112))
    for r_ in range(4):
        for c_ in range(11):
            kx = LX0 + 10 + c_ * 86 - r_ * 6; ky = LY1 + 48 + r_ * 44
            d.rounded_rectangle([kx, ky, kx + 70, ky + 32], 6, fill=(44, 50, 80))
    d.rounded_rectangle([LX0 - 16, LY0 - 16, LX1 + 16, LY1 + 16], 34, fill=(30, 34, 54), outline=(90, 100, 150), width=6)
    d.rectangle([LX0, LY0, LX1, LY1], fill=(16, 19, 36))
    # notes header
    d.rectangle([LX0, LY0, LX1, LY0 + 110], fill=(24, 28, 52))
    T(d, (LX1 - 40, LY0 + 28), "غلطاتي", F_NH, YELLOW, anchor="ra")
    n_items = sum(1 for _, t0 in ITEMS if tt >= t0 + VD)
    if n_items:
        T(d, (LX0 + 40, LY0 + 34), f"{'٠١٢٣٤'[n_items]} غلطات", F_SMALL, RED, anchor="la")
    # pinned message card from the boss
    d.rounded_rectangle([LX0 + 30, LY0 + 140, LX1 - 30, LY0 + 290], 30, fill=(32, 38, 70), outline=(90, 100, 150), width=3)
    d.ellipse([LX1 - 130, LY0 + 175, LX1 - 60, LY0 + 245], fill=(150, 100, 80), outline=WHITE, width=3)
    T(d, (LX1 - 150, LY0 + 160), "أ. هشام · 11:00 م", F_SMALL, MUTED, anchor="ra")
    T(d, (LX1 - 150, LY0 + 212), "عندك دقيقة بكرة الصبح؟", F_MSG, WHITE, anchor="ra")
    # items
    y = LY0 + 340
    for j, ((s, t0), L) in enumerate(zip(ITEMS, ITEM_L)):
        ts = t0 + VD
        if tt < ts:
            if j == 0 or tt >= ITEMS[j - 1][1] + VD:
                if int(tt * 2.5) % 2 == 0: d.line([LX1 - 110, y + 6, LX1 - 110, y + 62], fill=YELLOW, width=4)
            break
        k = (tt - ts) / .25
        d.ellipse([LX1 - 86, y + 12, LX1 - 44, y + 54], outline=RED, width=5)
        if k > .4:
            d.line([LX1 - 76, y + 22, LX1 - 54, y + 44], fill=RED, width=5); d.line([LX1 - 54, y + 22, LX1 - 76, y + 44], fill=RED, width=5)
        paste_scaled(img, L, LX1 - 110 - L.width / 2, y + 34, back(k) if k < 1 else 1, clamp(k * 3))
        d = ImageDraw.Draw(img)
        y += 120
    # 'خلاص…' dims the screen, then the stamp
    dim = clamp((tt - (10.6 + VD)) / .3)
    if dim > 0: img.alpha_composite(Image.new("RGBA", (W, H), (60, 0, 0, int(70 * dim))))
    if tt >= T_STAMP:
        k = (tt - T_STAMP) / .22
        s = lerp(2.4, 1.0, ease_out(k)) if k < 1 else 1
        paste_scaled(img, STAMP, W / 2, 1180, s, clamp(k * 2), rot=8)
    return img

# ---------- "next day" chip + boss speech bubble ----------
F_CHIP = font(46, b"Bold")
CHIP = text_layer("تاني يوم · 9:00 ص", F_CHIP, (18, 20, 36, 255), False)
def chip(img, tt, t0, t1):
    a = clamp((tt - t0) / .25) * (1 - clamp((tt - t1) / .25))
    if a <= 0: return
    im = Image.new("RGBA", (CHIP.width + 50, CHIP.height + 10), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, im.width - 1, im.height - 1], 30, fill=(120, 220, 150, 255))
    im.alpha_composite(CHIP, (25, 5))
    k = (tt - t0) / .35
    paste_scaled(img, im, W / 2, 520, back(k) if k < 1 else 1, a)

F_BUB = font(60, b"Black")
B_OK = text_layer("إنت كويس؟", F_BUB, (18, 20, 36, 255), False)
def boss_bubble(img, tt):
    if not (13.5 <= tt < 18.0): return
    a = clamp((tt - 13.5) / .25) * (1 - clamp((tt - 17.75) / .25))
    bx, by = 800, 760
    d = ImageDraw.Draw(img)
    if tt < 16.72 + VD:
        w_ = 200
        d.rounded_rectangle([bx - w_ / 2, by - 50, bx + w_ / 2, by + 50], 44, fill=(240, 240, 245, int(255 * a)))
        d.polygon([(bx + 40, by + 46), (bx + 110, by + 120), (bx + 80, by + 46)], fill=(240, 240, 245, int(255 * a)))
        for j in range(3):
            o = 8 * math.sin(tt * 10 - j)
            d.ellipse([bx - 50 + j * 50 - 13, by - 13 + o, bx - 50 + j * 50 + 13, by + 13 + o], fill=(80, 86, 120, int(255 * a)))
    else:
        k = (tt - 16.72 - VD) / .3
        im = Image.new("RGBA", (B_OK.width + 90, B_OK.height + 40), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
        dd.rounded_rectangle([0, 0, im.width - 1, im.height - 1], 50, fill=YELLOW + (255,))
        im.alpha_composite(B_OK, (45, 20))
        paste_scaled(img, im, bx, by, back(k) if k < 1 else 1, a)
        d = ImageDraw.Draw(img)
        d.polygon([(bx + 40, by + 50), (bx + 110, by + 120), (bx + 80, by + 50)], fill=YELLOW + (int(255 * a * clamp(k * 3)),))

# ---------- notification banner (night) ----------
def banner(img, tt, y=540):
    a = clamp((tt - 2.85) / .25) * (1 - clamp((tt - 4.45) / .2))
    if a <= 0: return
    L = Image.new("RGBA", (900, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([0, 0, 899, 149], 44, fill=(30, 36, 66, 240), outline=(90, 100, 150, 255), width=3)
    d.ellipse([800, 35, 870, 105], fill=(150, 100, 80), outline=WHITE, width=3)
    T(d, (775, 30), "أ. هشام", F_NAME, WHITE, anchor="ra")
    T(d, (775, 88), "عندك دقيقة بكرة الصبح؟", F_SMALL, (220, 222, 235), anchor="ra")
    T(d, (40, 30), "11:00 م", F_SMALL, MUTED, anchor="la")
    k = (tt - 2.85) / .35
    paste_scaled(img, L, W / 2, y - 60 * (1 - ease(k)), 1, a)

_sc = np.zeros((560, W, 4), np.uint8); _sc[:, :, :3] = (8, 10, 22)
_sc[:, :, 3] = (235 * np.clip(1.15 - np.linspace(0, 1, 560), 0, 1) ** 1.4).astype(np.uint8)[:, None]
SCRIM = Image.fromarray(_sc, "RGBA")
WORDS = [("مديرك",.08),("يبعتلك",.56),("الساعة",1.0),("*حداشر",1.36),("بالليل:",1.8),
         ("«عندك",2.68),("*دقيقة",3.08),("بكرة",3.32),("الصبح؟»…",3.56),
         ("وإنت",4.44),("تقعد",4.8),("تعدّ",5.12),("*غلطاتك",5.56),("واحدة",6.16),("واحدة.",6.56),
         ("الإيميل",7.36),("اللي",7.72),("*اتأخر.",7.88),("الاجتماع",8.64),("اللي",9.08),("*سكتّ",9.24),("فيه.",9.68),
         ("خلاص…",10.6),("*هيمشّيني.",11.16),("وتاني",12.24),("يوم",12.56),("يقولك:",12.72),
         ("«أنا",13.547),("بس",13.8),("ملاحظ",13.96),("إنك",14.4),("*آخر",14.8),("واحد",15.04),("بيمشي",15.28),("كل",15.72),("يوم…",15.96),
         ("إنت",16.52),("*كويس؟»",16.8),("ابعت",17.68),("الريل",17.96),("ده",18.2),("*لصاحبك",18.32),
         ("اللي",18.84),("دايمًا",19.04),("بيقفل",19.44),("*النور",19.8),("ورا",20.08),("الكل.",20.267)]
GROUPS = [(0,5),(5,9),(9,13),(13,15),(15,18),(18,22),(22,24),(24,27),(27,30),(30,33),(33,36),(36,38),(38,42),(42,45),(45,48)]
GROUP_END = 21.25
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
def draw_group(img, tt, gi, fade=1.0, ghost=False):
    a, b = GROUPS[gi]; ws = WORDS[a:b]; y = 270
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
    if tt >= GROUP_END + .1:          # loop: hook group back, faint, like frame 0
        draw_group(img, tt, 0, clamp((tt - GROUP_END - .1) / .25), ghost=True); return
    for gi, (a, b) in enumerate(GROUPS):
        g0 = WORDS[a][1] + VD if gi else -1.0
        g1 = (WORDS[GROUPS[gi + 1][0]][1] + VD) if gi + 1 < len(GROUPS) else GROUP_END
        if not (g0 - .05 <= tt < g1): continue
        fade = 1 - clamp((tt - (g1 - .1)) / .1) if gi + 1 == len(GROUPS) else 1
        draw_group(img, tt, gi, fade); return

F_BEAT = font(34, b"Bold")
def beat_dots(img, tt):
    beat = 0 if (tt < 4.55 or tt > 21.3) else 1 if tt < 12.25 else 2 if tt < 17.7 else 3
    d = ImageDraw.Draw(img)
    for j in range(4):
        cx, cy = 1000 - j * 58, 120
        on = j <= beat
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(YELLOW + (255,)) if on else (40, 46, 78, 255), outline=(90, 100, 150, 255), width=2)
        T(d, (cx, cy + 1), "١٢٣٤"[j], F_BEAT, (18, 20, 36) if on else MUTED, anchor="mm")

LAPSPOT = (600, 1230)
def frame(i):
    tt = i / FPS
    if tt < 4.55:
        img = cam(office(tt), 1.0 + .008 * tt, W / 2, H / 2).convert("RGBA")
    elif tt < 5.05:
        k = ease((tt - 4.55) / .5)
        a = cam(office(tt), lerp(1.036, 3.0, k), lerp(W / 2, LAPSPOT[0], k), lerp(H / 2, LAPSPOT[1], k), blur=8 * k)
        b = cam(laptop(tt), lerp(1.8, 1.0, k), W / 2, 1050, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 12.25:
        z = 1.0 + .01 * (tt - 5.05)
        if T_STAMP <= tt < T_STAMP + .4: z += .06 * math.sin(math.pi * (tt - T_STAMP) / .4)
        img = cam(laptop(tt), z, W / 2, 1050).convert("RGBA")
        if T_STAMP <= tt < T_STAMP + .5:
            f = 1 - clamp((tt - T_STAMP) / .5)
            img.alpha_composite(Image.new("RGBA", (W, H), (235, 70, 70, int(80 * f))))
    elif tt < 17.7:
        m = ease((tt - 12.25) / .45); bo = ease((tt - 12.5) / .5); lk = ease((tt - 13.6) / .4)
        z = 1.0 + .03 * clamp((tt - 12.25) / 5.4)
        img = cam(office(tt, m, bo, lk), z, 640, 1150).convert("RGBA")
        if tt < 12.6:
            f = 1 - clamp((tt - 12.25) / .35)
            img.alpha_composite(Image.new("RGBA", (W, H), (255, 245, 225, int(230 * f))))
        boss_bubble(img, tt)
    elif tt < 18.3:
        k = ease((tt - 17.7) / .6)
        img = cam(office(tt, 1 - k, 1 - k, 1 - k), lerp(1.03, 1.0, k), lerp(640, W / 2, k), lerp(1150, H / 2, k)).convert("RGBA")
        boss_bubble(img, tt)
    else:
        img = cam(office(tt), 1.0, W / 2, H / 2).convert("RGBA")
    img.alpha_composite(SCRIM)
    banner(img, tt)
    chip(img, tt, 12.4, 13.6)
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

# office: AC hum, notification ding, typing per item, stamp thud, morning chime, whooshes
hum = np.convolve(np.random.default_rng(41).standard_normal(n), np.ones(600) / 600, mode="same"); mix += hum * 4
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
def ding(tp, g=.2):
    for j, m in enumerate([88, 95]): add(piano(m, 1.0, 1.0), tp + j * .08, g)
def click(tp, g=.06):
    tq = np.arange(int(.025 * SR)) / SR; add(np.sin(2 * np.pi * 3200 * tq) * np.exp(-tq * 200), tp, g)
def thud(tp, g=.6):
    tq = np.arange(int(.5 * SR)) / SR; f = 40 + 70 * np.exp(-tq * 25)
    add(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tq * 7), tp, g); add(noise(.2, 30) * .6, tp, g * .5)
ding(2.85, .14)
for _, t0 in ITEMS:
    for k in range(8): click(t0 + VD - .45 + k * .06)
thud(T_STAMP, .7)
add(WH, 4.5, .5); add(WH, 17.65, .45)
for j, m in enumerate([72, 76, 79, 84]): add(piano(m, 2.0, 1.0), 12.25 + j * .06, .12)
ding(16.92, .16)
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
