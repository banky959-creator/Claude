# [STORY v2] Reel: "أختك… من ساعة ما اتجوزت، كل ما تيجي تبات عندكم، تصحى الساعة تلاتة الفجر…" (setting: kitchen at 3am, only the fridge light on) — 1080x1920, 30fps, 18.7s
# head fake: hungry? not comfortable there? -> no: she is looking for home, in mama s mahshi box labelled for her. CTA: send it to your sister and tell her home is still waiting. Hook full on frame 0.
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 18.7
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


# ---------- world: kitchen at 3am, only the fridge light on ----------
TAU = 2 * math.pi
def lf(n): return TAU * n / DUR
CYAN = (90, 210, 230); WARM = (255, 196, 120); FRIDGE = (236, 240, 222)
F_CARD = font(46, b"Bold"); F_CS = font(38, b"SemiBold"); F_CHAT = font(52, b"SemiBold"); F_PIN = font(40, b"Black")
F_Z = font(54, b"Black"); F_HEAD = font(50, b"Bold")
FLOOR = 1380
T_NOTHUNGRY = 3.96 + VD; T_LIGHT = 5.84 + VD
T_NO = 8.96 + VD; T_ONLINE = 9.92 + VD; T_TYPING = 13.84 + VD - .6; T_MSG = 14.72 + VD
T_TYPE0, T_TYPE1, T_SEND = 16.52 + VD, 17.3 + VD, 17.7 + VD
T_MAMA = 19.4; T_PLANE = 20.64 + VD; END_OUT = 22.5

def person(d, x, y, col=WHITE, fill=(14, 16, 30), s=1.0, tt=0.0):
    br = 3 * math.sin(lf(5) * tt)                                    # breathing
    r = 62 * s
    d.line([x, y + r, x, y + 330 * s], fill=col, width=int(9 * s))
    d.arc([x - 150 * s, y + r + 10 * s + br, x + 150 * s, y + 300 * s + br], 200, 340, fill=col, width=int(9 * s))
    d.line([x, y + 330 * s, x - 55 * s, FLOOR if s == 1 else y + 520 * s], fill=col, width=int(9 * s))
    d.line([x, y + 330 * s, x + 55 * s, FLOOR if s == 1 else y + 520 * s], fill=col, width=int(9 * s))
    d.ellipse([x - r, y - r + br, x + r, y + r + br], fill=fill, outline=col, width=int(9 * s))

def kitchen(tt, mama=0.0, kettle=0.0):
    img = BASE.copy(); d = ImageDraw.Draw(img)
    d.rectangle([0, 560, W, FLOOR], fill=(18, 22, 42))               # wall
    for k in range(9):                                                  # floor tiles
        d.line([k * 135, FLOOR, k * 135 - 80, H], fill=(26, 30, 52), width=3)
    d.rectangle([0, FLOOR, W, H], fill=(14, 17, 32)); d.line([0, FLOOR, W, FLOOR], fill=(40, 46, 78), width=4)
    # window with moon
    d.rectangle([60, 640, 330, 900], fill=(10, 14, 34), outline=(44, 52, 88), width=8); d.line([195, 640, 195, 900], fill=(44, 52, 88), width=6)
    img.alpha_composite(MOON_GLOW.resize((160, 160)), (210, 650)); d = ImageDraw.Draw(img)
    d.ellipse([268, 708, 312, 752], fill=(235, 232, 200))
    # doorway to the hallway (mama appears here at the end)
    d.rectangle([420, 820, 580, FLOOR], fill=(8, 10, 22), outline=(40, 46, 78), width=6)
    if mama > 0:
        hall = glow_img(240, 600, WARM + (int(70 * mama),), 40); img.alpha_composite(hall, (380, 760)); d = ImageDraw.Draw(img)
        person(d, 500, 1000, col=tuple(int(lerp(14, v, mama)) for v in WARM), fill=(14, 16, 30), s=.72, tt=tt)
    # counter + stove + kettle (left)
    d.rectangle([0, 1130, 400, FLOOR], fill=(24, 28, 50), outline=(44, 52, 88), width=4); d.rectangle([0, 1110, 410, 1135], fill=(36, 42, 72))
    d.rectangle([60, 900, 300, 990], fill=(24, 28, 50), outline=(44, 52, 88), width=4)   # microwave on the shelf
    d.rectangle([80, 915, 200, 975], fill=(10, 12, 24))
    d.text((140, 945), "03:02", font=F_CLOCK2, fill=CYAN, anchor="mm")
    kx, ky = 250, 1110
    d.rounded_rectangle([kx - 55, ky - 90, kx + 55, ky], 20, fill=(50, 58, 96), outline=(90, 100, 150), width=4)
    d.line([kx + 55, ky - 60, kx + 90, ky - 85], fill=(90, 100, 150), width=8)
    if kettle > 0:
        fl = glow_img(180, 60, (120, 160, 255, int(120 * kettle)), 14); img.alpha_composite(fl, (kx - 90, ky - 20)); d = ImageDraw.Draw(img)
        for j in range(3):
            ph = (tt * .7 + j / 3) % 1
            sx = kx + 70 + 20 * math.sin(ph * 6 + j); sy = ky - 90 - ph * 160
            d.ellipse([sx - 14 - ph * 16, sy - 14 - ph * 16, sx + 14 + ph * 16, sy + 14 + ph * 16], outline=(200, 210, 240, int(170 * kettle * (1 - ph))), width=4)
    # fridge (right), door open toward us
    hum = .92 + .08 * math.sin(lf(4) * tt) ** 2
    pulse = math.sin(math.pi * clamp((tt - T_LIGHT) / 1.0)) if T_LIGHT <= tt < T_LIGHT + 1 else 0
    cone = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cd = ImageDraw.Draw(cone)
    cd.polygon([(640, FLOOR - 10), (960, FLOOR - 10), (1080, H), (420, H)], fill=FRIDGE + (int((46 + 40 * pulse) * hum),))
    cone = cone.filter(ImageFilter.GaussianBlur(30)); img.alpha_composite(cone)
    g = glow_img(620, 900, FRIDGE + (int((70 + 60 * pulse) * hum),), 90); img.alpha_composite(g, (800 - 310, 1000 - 450)); d = ImageDraw.Draw(img)
    d.rectangle([640, 660, 960, FLOOR], fill=tuple(int(v * hum) for v in FRIDGE), outline=(150, 156, 170), width=6)
    for yy in (800, 960, 1120): d.line([650, yy, 950, yy], fill=(190, 196, 200), width=6)
    for (x0, y0, w0, h0, c) in ((670, 720, 60, 78, (230, 120, 90)), (760, 740, 90, 58, (120, 170, 110)), (880, 880, 50, 78, (240, 200, 110)),
                                (690, 1040, 120, 78, (170, 150, 220)), (840, 1200, 90, 100, (110, 160, 210))):
        d.rounded_rectangle([x0, y0, x0 + w0, y0 + h0], 10, fill=tuple(int(v * .85 * hum) for v in c))
    d.polygon([(960, 660), (1070, 610), (1070, 1440), (960, FLOOR)], fill=(170, 176, 190), outline=(120, 126, 140))   # open door
    d.line([980, 900, 980, 1060], fill=(110, 116, 130), width=10)
    # you, silhouetted against the fridge light
    person(d, 800, 1000, col=WHITE, fill=(14, 16, 30), tt=tt)
    return img

F_CLOCK2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 40)

T_LIGHT = 6.52 + VD; T_NOTHUNGRY = 99
T_MARRIED = 1.56 + VD; T_STAY = 3.08 + VD; T_THREE = 4.8 + VD
T_HUNGRY = 7.84 + VD; T_COMF = 9.12 + VD; T_NO = 10.28 + VD
T_HOME = 11.8 + VD; T_BOX = 13.0 + VD; T_MAMA = 13.72 + VD
T_PLANE = 14.56 + VD; T_CARD = 15.3 + VD; T_SEEN = 16.96 + VD; GROUP_END = 18.25
F_BEAT = font(30, b"Black")
def heart_poly(cx, cy, s):
    return [(cx + s * 16 * math.sin(t) ** 3, cy - s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in np.linspace(0, TAU, 60)]
def pill(s, fill, txt=(18, 20, 36)):
    L = text_layer(s, F_PIN, txt + (255,), False)
    bb = Image.new("RGBA", (L.width + 44, L.height + 12), (0, 0, 0, 0))
    ImageDraw.Draw(bb).rounded_rectangle([0, 0, bb.width - 1, bb.height - 1], 34, fill=fill + (255,)); bb.alpha_composite(L, (22, 6))
    return bb
def sister(tt):
    img = kitchen(tt); d = ImageDraw.Draw(img)
    br = 3 * math.sin(lf(5) * tt); x, y = 800, 1000 + br
    for sx in (-1, 1):                                             # her hair, down to the shoulders
        d.arc([x - 78, y - 74, x + 78, y + 82], 180 if sx < 0 else 270, 270 if sx < 0 else 360, fill=(120, 90, 80), width=16)
        d.line([x + sx * 74, y + 4, x + sx * 70, y + 110], fill=(120, 90, 80), width=16)
    return img

def kitchen_ui(img, tt):
    if T_MARRIED <= tt < 4.3:
        k = (tt - T_MARRIED) / .3; a = 1 - clamp((tt - 4.0) / .3)
        L = Image.new("RGBA", (300, 340), (0, 0, 0, 0)); d = ImageDraw.Draw(L)          # wedding polaroid
        d.rectangle([0, 0, 299, 339], fill=(236, 232, 220, 255)); d.rectangle([20, 20, 279, 250], fill=(70, 70, 110, 255))
        d.ellipse([110, 70, 170, 130], outline=(250, 250, 250, 255), width=6)
        d.polygon([(140, 130), (90, 245), (190, 245)], fill=(250, 250, 250, 255))
        T(d, (150, 268), "أختي • الفرح", F_CS, (40, 40, 50), anchor="ma")
        paste_scaled(img, L, 300, 820, back(k) if k < 1 else 1, a * clamp(k * 3), rot=-7)
    if T_STAY <= tt < 4.3:
        k = (tt - T_STAY) / .3; a = 1 - clamp((tt - 4.0) / .3)
        paste_scaled(img, pill("بايتة عندنا", YELLOW), 800, 860, back(k) if k < 1 else 1, a * clamp(k * 3), rot=5)
    if T_THREE <= tt < 7.3:
        k = (tt - T_THREE) / .3; a = 1 - clamp((tt - 7.0) / .3)
        paste_scaled(img, pill("٣:٠٠ الفجر", (40, 120, 140), WHITE), 180, 860, back(k) if k < 1 else 1, a * clamp(k * 3))
PILLS = [("جعانة؟", T_HUNGRY, 560, 880, 6), ("مش مرتاحة هناك؟", T_COMF, 740, 1000, -5)]

# inside the fridge: mama's mahshi box, labelled for her
def fridge_in(tt):
    img = Image.new("RGBA", (W, H), (226, 230, 214, 255)); d = ImageDraw.Draw(img)
    g = glow_img(900, 700, (255, 255, 240, 120), 80); img.alpha_composite(g, (90, 120)); d = ImageDraw.Draw(img)
    for yy in (620, 1120, 1620):
        d.rectangle([0, yy, W, yy + 22], fill=(190, 196, 200)); d.line([0, yy + 22, W, yy + 22], fill=(160, 166, 172), width=4)
    for (x0, y0, w0, h0, c) in ((80, 420, 170, 200, (230, 120, 90)), (300, 470, 230, 150, (120, 170, 110)), (820, 400, 150, 220, (240, 200, 110)),
                                (60, 1440, 260, 180, (110, 160, 210)), (760, 1460, 240, 160, (170, 150, 220))):
        d.rounded_rectangle([x0, y0, x0 + w0, y0 + h0], 18, fill=c)
    hl = clamp((tt - T_BOX) / .4)
    if hl > 0:
        gg = YEL_GLOW.copy(); gg.putalpha(gg.getchannel("A").point(lambda v: int(v * hl))); img.alpha_composite(gg, (540 - 350, 900 - 350)); d = ImageDraw.Draw(img)
    bx0, by0, bx1, by1 = 230, 800, 850, 1110
    d.rounded_rectangle([bx0, by0, bx1, by1], 30, fill=(240, 240, 236), outline=(170, 176, 184), width=6)
    d.rounded_rectangle([bx0 - 14, by0 - 30, bx1 + 14, by0 + 20], 20, fill=(90, 150, 200))
    for r in range(3):
        for c in range(7):
            cx, cy = bx0 + 70 + c * 80, by0 + 90 + r * 70
            d.rounded_rectangle([cx - 34, cy - 20, cx + 34, cy + 20], 18, fill=(110, 140, 70), outline=(80, 108, 50), width=3)
    if tt >= T_MAMA:                                                # masking-tape label in mama's handwriting
        k = (tt - T_MAMA) / .3
        L = Image.new("RGBA", (480, 130), (0, 0, 0, 0)); ld = ImageDraw.Draw(L)
        ld.rectangle([0, 0, 479, 129], fill=(240, 222, 170, 255))
        T(ld, (270, 30), "ليكي يا حبيبتي", font(52, b"Bold"), (60, 50, 60), anchor="ma")
        ld.polygon(heart_poly(60, 66, 1.4), fill=(200, 60, 80, 255))
        paste_scaled(img, L, 540, by0 - 20, back(k) if k < 1 else 1, clamp(k * 3), rot=-4)
    if tt >= T_HOME:
        k = (tt - T_HOME) / .3
        paste_scaled(img, pill("ريحة البيت", YELLOW), 760, 1260, back(k) if k < 1 else 1, clamp(k * 3), rot=4)
    return img

def seen_card(img, tt):
    if tt < T_CARD: return
    a = clamp((tt - T_CARD) / .3) * (1 - clamp((tt - GROUP_END) / .3))
    if a <= 0: return
    L = Image.new("RGBA", (880, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([0, 0, 879, 169], 46, fill=(30, 36, 66, 245), outline=(90, 100, 150, 255), width=3)
    d.ellipse([770, 45, 850, 125], fill=(220, 150, 110), outline=WHITE, width=3); T(d, (810, 85), "س", F_CARD, WHITE, anchor="mm")
    T(d, (745, 28), "أختي", F_CARD, WHITE, anchor="ra")
    seen = tt >= T_SEEN
    T(d, (745, 96), "اتشاف" if seen else "بعتّلها ريل", F_CS, (120, 220, 150) if seen else (220, 222, 235), anchor="ra")
    if seen:
        k = clamp((tt - T_SEEN - .1) / .3)
        if k > 0: d.polygon(heart_poly(90, 85, 2 * (.6 + .4 * k)), fill=YELLOW + (int(255 * k),))
    k = (tt - T_CARD) / .35
    paste_scaled(img, L, W / 2, 640 - 60 * (1 - ease(k)), 1, a)

def beat_dots(img, tt):
    beat = 0 if (tt < 4.6 or tt > GROUP_END) else 1 if tt < 7.6 else 2 if tt < 10.6 else 3
    d = ImageDraw.Draw(img)
    for j in range(4):
        cx, cy = 1000 - j * 58, 120
        on = j <= beat
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(YELLOW + (255,)) if on else (40, 46, 78, 255), outline=(90, 100, 150, 255), width=2)
        T(d, (cx, cy + 1), "١٢٣٤"[j], F_BEAT, (18, 20, 36) if on else MUTED, anchor="mm")

_sc = np.zeros((560, W, 4), np.uint8); _sc[:, :, :3] = (8, 10, 22)
_sc[:, :, 3] = (235 * np.clip(1.15 - np.linspace(0, 1, 560), 0, 1) ** 1.4).astype(np.uint8)[:, None]
SCRIM = Image.fromarray(_sc, "RGBA")
WORDS = [("أختك…",.08),("من",1.04),("ساعة",1.2),("ما",1.48),("*اتجوزت،",1.56),
         ("كل",2.6),("ما",2.76),("تيجي",2.88),("*تبات",3.08),("عندكم،",3.32),
         ("تصحى",4.16),("الساعة",4.427),("*تلاتة",4.8),("الفجر…",5.04),
         ("وتقف",5.88),("قدام",6.24),("*التلاجة.",6.52),
         ("فاكرها",7.52),("*جعانة؟",7.84),
         ("فاكرها",8.64),("مش",8.96),("*مرتاحة",9.12),("هناك؟",9.48),
         ("*لأ.",10.28),
         ("هي",11.12),("بتدور",11.28),("على",11.68),("*البيت…",11.8),
         ("في",12.6),("علبة",12.72),("*المحشي",13.0),("بتاعة",13.36),("ماما.",13.72),
         ("ابعتها",14.56),("*لأختك…",14.88),
         ("وقولها:",15.56),("البيت",16.4),("لسه",16.76),("*مستنيكي.",16.96)]
GROUPS = [(0,5),(5,10),(10,14),(14,17),(17,19),(19,23),(23,24),(24,28),(28,33),(33,35),(35,39)]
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
    if tt < 7.45:
        z = 1.0 + .012 * tt
        img = cam(sister(tt), z, W / 2, H / 2 + 60).convert("RGBA"); kitchen_ui(img, tt)
    elif tt < 7.75:
        k = ease((tt - 7.45) / .3)
        img = cam(sister(tt), lerp(1.09, 1.6, k), lerp(W / 2, 760, k), lerp(H / 2 + 60, 1050, k)).convert("RGBA")
    elif tt < 10.65:
        img = cam(sister(tt), 1.6 + .02 * (tt - 7.75), 760, 1050).convert("RGBA")
        for s, t0, x, y, rot in PILLS:
            if tt >= t0:
                k = (tt - t0) / .3
                paste_scaled(img, pill(s, (60, 70, 120), WHITE), x, y, back(k) if k < 1 else 1, clamp(k * 3), rot=rot)
        if tt >= T_NO:
            k = clamp((tt - T_NO) / .15); d = ImageDraw.Draw(img)
            for s, t0, x, y, rot in PILLS:
                d.line([x - 200 * k, y + 14, x + 200 * k, y - 14], fill=(235, 80, 70), width=12)
    elif tt < 11.0:
        k = ease((tt - 10.65) / .35)
        a = cam(sister(tt), lerp(1.66, 3.0, k), 800, 1000, blur=8 * k)
        b = cam(fridge_in(tt), lerp(1.6, 1.0, k), W / 2, H / 2 + 60, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 14.45:
        img = cam(fridge_in(tt), 1.0 + .015 * (tt - 11.0), W / 2, H / 2 + 60).convert("RGBA")
    elif tt < 14.8:
        k = ease((tt - 14.45) / .35)
        a = cam(fridge_in(tt), lerp(1.05, 1.8, k), W / 2, H / 2 + 60, blur=8 * k)
        b = cam(sister(tt), lerp(1.5, 1.0, k), W / 2, H / 2 + 60, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    else:
        img = cam(sister(tt), 1.0, W / 2, H / 2 + 60).convert("RGBA")
        if T_PLANE + .2 <= tt < T_PLANE + 1.1:
            k = ease((tt - T_PLANE - .2) / .9)
            px, py = lerp(160, 900, k), lerp(1800, 640, k) - 220 * math.sin(math.pi * k)
            ImageDraw.Draw(img).polygon([(px - 56, py - 16), (px + 42, py - 42), (px + 22, py - 6), (px + 36, py + 36)], fill=YELLOW)
        if tt >= T_SEEN + .3 and tt < GROUP_END + .3:
            k = clamp((tt - T_SEEN - .3) / .35); a = 1 - clamp((tt - GROUP_END) / .3)
            if a > 0: ImageDraw.Draw(img).polygon(heart_poly(800, 860, 3.0 * back(k) * a), fill=YELLOW)
        seen_card(img, tt)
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

# kitchen 3am: fridge hum, clock tick, pops, swooshes, thuds, warm chord at the box, plane, seen ding
hum = np.sin(2 * np.pi * 60 * ta) * .5 + np.sin(2 * np.pi * 120 * ta) * .2; mix += hum * .03
tq = np.arange(int(.03 * SR)) / SR; tick = np.random.default_rng(5).standard_normal(len(tq)) * np.exp(-tq * 120)
for k in range(int(DUR)): add(tick, .5 + k, .04)
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
def ding(tp, g=.2):
    for j, m in enumerate([88, 95]): add(piano(m, 1.0, 1.0), tp + j * .08, g)
for w_, ts in WORDS:
    if w_.startswith("*"): pop(ts + VD, .1)
add(WH, 7.4, .4); add(WH, 10.6, .55); add(WH[::-1].copy(), 14.4, .45)
tq = np.arange(int(.3 * SR)) / SR; add(np.sin(2 * np.pi * 70 * tq) * np.exp(-tq * 14), T_NO, .45)
for j, m in enumerate([72, 76, 79, 84]): add(piano(m, 2.4, 1.0), T_BOX + j * .1, .1)
add(WH[::-1].copy(), T_PLANE + .2, .65)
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
