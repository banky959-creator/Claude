# [STORY v2] Reel: "الساعة تلاتة الفجر… وإنت واقف قدام التلاجة، ومش جعان." (setting: kitchen at 3am, only the fridge light on) — 1080x1920, 30fps, 23.7s
# head fake: everyone is asleep… no — mama has been online for an hour, worried about you. Send mechanic: sending the reel tells someone awake they are not alone.
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 23.7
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
    d.text((140, 945), "03:02" if tt < 9 else "03:04", font=F_CLOCK2, fill=CYAN, anchor="mm")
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

def chip(img, tt):
    if not (T_NOTHUNGRY <= tt < 6.75): return
    k = (tt - T_NOTHUNGRY) / .3; a = 1 - clamp((tt - 6.5) / .25)
    L = text_layer("مش جعان", F_PIN, (18, 20, 36, 255), False)
    bb = Image.new("RGBA", (L.width + 40, L.height + 10), (0, 0, 0, 0))
    ImageDraw.Draw(bb).rounded_rectangle([0, 0, bb.width - 1, bb.height - 1], 30, fill=YELLOW + (255,)); bb.alpha_composite(L, (20, 5))
    paste_scaled(img, bb, 800, 840 + 4 * math.sin(tt * 5), back(k) if k < 1 else 1, a * clamp(k * 3))

# ---------- hallway: everybody's asleep… right? ----------
DOORS = [(210, "بابا"), (540, "أخوك"), (870, "ماما")]
def hallway(tt):
    img = BASE.copy(); d = ImageDraw.Draw(img)
    d.rectangle([0, 560, W, FLOOR], fill=(16, 20, 38)); d.rectangle([0, FLOOR, W, H], fill=(12, 14, 28))
    d.line([0, FLOOR, W, FLOOR], fill=(40, 46, 78), width=4)
    spill = glow_img(500, 1200, FRIDGE + (40,), 80); img.alpha_composite(spill, (-260, 700)); d = ImageDraw.Draw(img)
    for j, (x, who) in enumerate(DOORS):
        lit = j == 2 and tt >= T_NO
        d.rectangle([x - 115, 840, x + 115, FLOOR], fill=(26, 24, 34), outline=(52, 56, 84), width=6)
        d.ellipse([x + 70, 1120, x + 88, 1138], fill=(150, 140, 110))
        if lit:
            k = clamp((tt - T_NO) / .3)
            g = glow_img(320, 90, WARM + (int(150 * k),), 18); img.alpha_composite(g, (x - 160, FLOOR - 50)); d = ImageDraw.Draw(img)
            d.rectangle([x - 110, FLOOR - 10, x + 110, FLOOR - 2], fill=tuple(int(lerp(26, v, k)) for v in WARM))
        T(d, (x, 1420), who, F_CS, MUTED, anchor="ma")
        za = 1.0 if not lit else 1 - clamp((tt - T_NO) / .25)
        for q in range(3):
            ph = (tt * .45 + q / 3 + j * .2) % 1
            col = WHITE + (int(200 * za * math.sin(math.pi * ph)),)
            d.text((x - 20 + q * 22 + 20 * ph, 800 - ph * 150), "z", font=F_Z, fill=col, anchor="mm")
    if tt >= T_NO:                                               # pin over mama's door
        k = (tt - T_NO - .15) / .3
        L = text_layer("صاحية", F_PIN, (18, 20, 36, 255), False)
        bb = Image.new("RGBA", (L.width + 40, L.height + 10), (0, 0, 0, 0))
        ImageDraw.Draw(bb).rounded_rectangle([0, 0, bb.width - 1, bb.height - 1], 30, fill=YELLOW + (255,)); bb.alpha_composite(L, (20, 5))
        paste_scaled(img, bb, 870, 760, back(k) if k < 1 else 1, clamp(k * 3))
    return img

# ---------- phone close-up: chat with ماما ----------
PX, PY, PW, PH = 130, 520, 820, 1300
def bubble(s, mine, glow=False):
    L = text_layer(s, F_CHAT, ((18, 20, 36) if mine else WHITE) + (255,), False)
    bb = Image.new("RGBA", (L.width + 50, L.height + 16), (0, 0, 0, 0))
    ImageDraw.Draw(bb).rounded_rectangle([0, 0, bb.width - 1, bb.height - 1], 40, fill=(YELLOW if mine else (40, 48, 90)) + (255,))
    bb.alpha_composite(L, (25, 8)); return bb
B_MSG = bubble("إنت صاحي؟", False); B_ME = bubble("آه… تعالي نعمل شاي", True)
B_OLD = bubble("تصبح على خير يا حبيبي", False); B_OLD2 = bubble("وإنتي من أهله", True)
def phone(tt):
    img = kitchen(tt).filter(ImageFilter.BoxBlur(14))
    img.alpha_composite(Image.new("RGBA", (W, H), (6, 8, 18, 150))); d = ImageDraw.Draw(img)
    d.rounded_rectangle([PX - 8, PY - 8, PX + PW + 8, PY + PH + 8], 92, fill=(60, 80, 160, 90))
    d.rounded_rectangle([PX, PY, PX + PW, PY + PH], 84, fill=(12, 15, 30), outline=(90, 100, 150), width=6)
    sx, sy, sw = PX + 22, PY + 22, PW - 44
    d.rounded_rectangle([sx, sy, sx + sw, sy + 160], 64, fill=(22, 27, 52))
    ax, ay = sx + sw - 90, sy + 82
    d.ellipse([ax - 46, ay - 46, ax + 46, ay + 46], fill=(200, 120, 140), outline=WHITE, width=4)
    T(d, (ax, ay - 4), "م", F_HEAD, WHITE, anchor="mm")
    T(d, (ax - 70, ay - 62), "ماما", F_HEAD, WHITE, anchor="ra")
    if tt >= T_ONLINE:
        st = "بتكتب…" if T_TYPING <= tt < T_MSG else "أونلاين من ساعة"
        k = clamp((tt - T_ONLINE) / .25)
        L = text_layer(st, F_CS, (120, 220, 150, 255), False)
        paste_scaled(img, L, ax - 70 - L.width / 2 + 20, ay + 42, 1, k)
        d = ImageDraw.Draw(img); d.ellipse([ax + 22, ay + 22, ax + 46, ay + 46], fill=(90, 210, 120), outline=(22, 27, 52), width=4)
    # earlier messages (faded) — the last thing they said was "good night"
    T(d, (sx + sw / 2, sy + 200), "امبارح ١١:٤٠ م", F_CS, MUTED, anchor="ma")
    paste_scaled(img, B_OLD, sx + 40 + B_OLD.width / 2, sy + 320, 1, .6)
    paste_scaled(img, B_OLD2, sx + sw - 40 - B_OLD2.width / 2, sy + 440, 1, .45)
    T(ImageDraw.Draw(img), (sx + sw / 2, sy + 540), "النهارده ٣:٠٤ ص", F_CS, MUTED, anchor="ma")
    y = sy + 660
    if T_TYPING <= tt < T_MSG:                                    # typing dots
        d = ImageDraw.Draw(img); d.rounded_rectangle([sx + 40, y - 50, sx + 220, y + 50], 40, fill=(40, 48, 90))
        for q in range(3):
            v = .5 + .5 * math.sin(tt * 9 - q * 1.2); d.ellipse([sx + 82 + q * 40 - 12, y - 12, sx + 82 + q * 40 + 12, y + 12], fill=tuple(int(120 + 120 * v) for _ in range(3)))
    if tt >= T_MSG:
        k = (tt - T_MSG) / .3
        paste_scaled(img, B_MSG, sx + 40 + B_MSG.width / 2, y, back(k) if k < 1 else 1, clamp(k * 3))
    # input field: you type the answer, then it flies up as a yellow bubble
    d = ImageDraw.Draw(img)
    iy = sy + PH - 44 - 140
    d.rounded_rectangle([sx + 20, iy, sx + sw - 20, iy + 110], 55, fill=(26, 32, 62), outline=(70, 80, 130), width=3)
    full = "آه… تعالي نعمل شاي"
    if T_TYPE0 <= tt < T_SEND:
        nch = int(len(full) * clamp((tt - T_TYPE0) / (T_TYPE1 - T_TYPE0)))
        s = full[:nch] + ("|" if (tt * 3) % 1 < .5 else "")
        if s.strip(): T(d, (sx + sw - 70, iy + 22), s, F_CHAT, WHITE, anchor="ra")
    elif tt < T_TYPE0:
        T(d, (sx + sw - 70, iy + 28), "اكتب رسالة…", F_CS, MUTED, anchor="ra")
    if tt >= T_SEND:
        k = ease((tt - T_SEND) / .35)
        paste_scaled(img, B_ME, sx + sw - 40 - B_ME.width / 2, lerp(iy + 55, y + 150, k), lerp(.8, 1, k), 1)
        if tt < T_SEND + .6:
            gl = YEL_GLOW.copy(); gl.putalpha(gl.getchannel("A").point(lambda v: int(v * .7 * (1 - clamp((tt - T_SEND) / .6)))))
            img.alpha_composite(gl, (int(sx + sw - 40 - B_ME.width / 2 - 350), int(y + 150 - 350)))
    return img

_sc = np.zeros((560, W, 4), np.uint8); _sc[:, :, :3] = (8, 10, 22)
_sc[:, :, 3] = (235 * np.clip(1.15 - np.linspace(0, 1, 560), 0, 1) ** 1.4).astype(np.uint8)[:, None]
SCRIM = Image.fromarray(_sc, "RGBA")
WORDS = [("الساعة",.08),("تلاتة",.56),("*الفجر…",.96),
         ("وإنت",1.84),("واقف",2.2),("قدام",2.4),("*التلاجة،",2.76),
         ("ومش",3.68),("*جعان.",3.96),
         ("فاتحها",4.96),("بس",5.4),("عشان",5.6),("*النور.",5.84),
         ("كل",6.72),("اللي",6.92),("في",7.08),("البيت",7.16),("*نايمين…",7.4),
         ("صح؟",8.24),("*لأ.",8.96),
         ("*ماما",9.68),("أونلاين",9.92),("من",10.32),("ساعة.",10.48),
         ("وهي",11.08),("كمان",11.36),("مش",11.52),("*جعانة…",11.72),
         ("هي",12.48),("*قلقانة",12.68),("عليك.",12.96),
         ("بعتتلك:",13.84),("إنت",14.72),("*صاحي؟",15.0),
         ("اكتب",15.72),("لها:",16.04),
         ("آه…",16.52),("تعالي",17.16),("نعمل",17.4),("*شاي.",17.68),
         ("ولو",18.48),("حد",18.76),("تعرفه",19.04),("صاحي",19.4),("دلوقتي",19.627),("*زيك…",20.08),
         ("*ابعتهوله،",20.64),
         ("عشان",21.44),("يعرف",21.64),("إنه",21.96),("مش",22.16),("*لوحده.",22.36)]
GROUPS = [(0,3),(3,7),(7,9),(9,13),(13,18),(18,20),(20,24),(24,28),(28,31),(31,34),(34,36),(36,40),(40,46),(46,47),(47,52)]
GROUP_END = 23.25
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
    beat = 0 if (tt < 6.9 or tt > 23.2) else 1 if tt < 9.6 else 2 if tt < 18.6 else 3
    d = ImageDraw.Draw(img)
    for j in range(4):
        cx, cy = 1000 - j * 58, 120
        on = j <= beat
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(YELLOW + (255,)) if on else (40, 46, 78, 255), outline=(90, 100, 150, 255), width=2)
        T(d, (cx, cy + 1), "١٢٣٤"[j], F_BEAT, (18, 20, 36) if on else MUTED, anchor="mm")

def frame(i):
    tt = i / FPS
    mama = clamp((tt - T_MAMA) / .5) * (1 - clamp((tt - END_OUT) / .5))
    kettle = clamp((tt - 19.0) / .6) * (1 - clamp((tt - END_OUT) / .5))
    if tt < 6.75:
        img = cam(kitchen(tt), 1.0 + .012 * tt, W / 2, H / 2 + 40 * clamp(tt / 6)).convert("RGBA")
        chip(img, tt)
    elif tt < 7.1:
        k = ease((tt - 6.75) / .35)
        a = cam(kitchen(tt), lerp(1.08, 1.9, k), lerp(W / 2, 500, k), lerp(H / 2 + 40, 1100, k), blur=8 * k)
        b = cam(hallway(tt), lerp(1.5, 1.0, k), W / 2, H / 2, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 9.6:
        img = cam(hallway(tt), 1.0 + .03 * (tt - 7.1) + (.06 * ease((tt - T_NO) / .4) if tt >= T_NO else 0), lerp(W / 2, 870, clamp((tt - T_NO) / .4)), H / 2).convert("RGBA")
    elif tt < 9.95:
        k = ease((tt - 9.6) / .35)
        a = cam(hallway(tt), lerp(1.13, 2.6, k), 870, lerp(H / 2, FLOOR - 40, k), blur=8 * k)
        b = cam(phone(tt), lerp(1.7, 1.0, k), W / 2, H / 2 + 60, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 18.6:
        z = 1.0 + .006 * (tt - 9.95)
        if T_MSG <= tt < T_MSG + .4: z += .04 * math.sin(math.pi * (tt - T_MSG) / .4)
        img = cam(phone(tt), z, W / 2, H / 2 + 60).convert("RGBA")
    elif tt < 18.95:
        k = ease((tt - 18.6) / .35)
        a = cam(phone(tt), lerp(1.05, 1.8, k), W / 2, H / 2 + 60, blur=8 * k)
        b = cam(kitchen(tt, mama, kettle), lerp(2.0, 1.0, k), lerp(800, W / 2, k), lerp(1150, H / 2, k), blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    else:
        img = kitchen(tt, mama, kettle)
        if T_PLANE <= tt < T_PLANE + 1.2:       # the reel leaves your phone, out the window
            k = ease((tt - T_PLANE) / 1.2)
            px, py = lerp(860, 200, k), lerp(1150, 760, k) - 200 * math.sin(math.pi * k)
            d = ImageDraw.Draw(img)
            d.polygon([(px - 56, py - 16), (px + 42, py - 42), (px + 22, py - 6), (px + 36, py + 36)], fill=YELLOW)
    if tt >= 23.1:
        k = math.sin(math.pi * clamp((tt - 23.1) / (DUR - 23.1)))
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

# kitchen 3am: fridge hum, clock tick, door creak, typing, send swoosh, kettle
hum = np.sin(2 * np.pi * 60 * ta) * .5 + np.sin(2 * np.pi * 120 * ta) * .3
mix += hum * .05 * (1 + .1 * np.sin(2 * np.pi * ta / DUR * 4))
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
def ding(tp, g=.2):
    for j, m in enumerate([88, 95]): add(piano(m, 1.0, 1.0), tp + j * .08, g)
def click(tp, g=.06):
    tq = np.arange(int(.025 * SR)) / SR; add(np.sin(2 * np.pi * 3200 * tq) * np.exp(-tq * 200), tp, g)
tk = 0.5
while tk < DUR - .3: click(tk, .03); tk += 1.0
for w_, ts in WORDS:
    if w_.startswith("*"): pop(ts + VD, .12)
pop(T_NOTHUNGRY, .18)
add(WH, 6.7, .5); add(WH, 9.55, .45); add(WH, 18.55, .45)
for j, m in enumerate([76, 83]): add(piano(m, 1.4, 1.0), T_NO + .1 + j * .07, .12)
ding(T_MSG, .16)
for k in range(14): click(T_TYPE0 + k * (T_TYPE1 - T_TYPE0) / 14, .07)
add(WH[::-1].copy(), T_SEND - .2, .6)
kt = noise(DUR, 0, True) * .0
add(np.convolve(np.random.default_rng(71).standard_normal(int(3.5 * SR)), np.ones(30) / 30, mode="same") * np.linspace(0, 1, int(3.5 * SR)) * .5, 19.0, .25)
add(WH[::-1].copy(), T_PLANE, .7)
add(WH[::-1].copy(), 23.0, .5)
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
