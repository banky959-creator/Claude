# [SHORT v2] Reel: "قاعد في العربية تحت البيت… ومش قادر تطلع." (setting: car parked under the house, rain, engine off) — 1080x1920, 30fps, 12.4s
# share mechanic: sending the reel IS the message («خد وقتك»). Close-up: "ليه لسه تحت؟" note — not because something happened, just needs a minute.
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 12.4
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


# ---------- world: car parked under the house at night, rain, engine off ----------
TAU = 2 * math.pi
def lf(n): return TAU * n / DUR            # loop-safe angular speed: n full cycles per loop
CYAN = (90, 210, 230); WARM = (255, 196, 120)
F_CARD = font(46, b"Bold"); F_CS = font(38, b"SemiBold"); F_LIST = font(64, b"Black"); F_LH = font(52, b"Black")
F_PIN = font(40, b"Black")
rngr = np.random.default_rng(18)
DROPS = [(rngr.uniform(90, 990), rngr.uniform(530, 1130), rngr.uniform(5, 13)) for _ in range(150)]
STREAKS = [(rngr.uniform(110, 970), rngr.uniform(0, 1), rngr.uniform(60, 150), int(rngr.integers(1, 3))) for _ in range(34)]
RAIN = [(rngr.uniform(0, W), rngr.uniform(0, 1), int(rngr.integers(3, 6))) for _ in range(90)]
WIN_X, WIN_Y = 560, 700                      # the lit window = home
def windshield_mask():
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon([(70, 1150), (1010, 1150), (930, 520), (150, 520)], fill=255)
    return m
WS_MASK = windshield_mask()
T_PIN = 1.2 + VD                             # 'البيت' -> pin on the lit window
T_FRIEND = 7.4 + VD                          # 'حد' -> friend's message card
T_PLANE = 8.96 + VD                          # 'ابعتهوله' -> reel flies to him
T_TAKE = 10.68 + VD                          # 'خد وقتك' -> yellow bubble
UI_OUT = 11.45

def outside(tt):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, .25)
    # the building: dark facade, window grid, one warm window
    d.rectangle([250, 380, 900, 1000], fill=(20, 24, 46))
    d.rectangle([250, 380, 900, 395], fill=(30, 36, 64))
    for r in range(5):
        for c in range(4):
            x, y = 300 + c * 150, 440 + r * 115
            d.rectangle([x, y, x + 80, y + 70], fill=(14, 17, 34), outline=(34, 40, 70), width=3)
    wx, wy = WIN_X, WIN_Y
    g = glow_img(170, 150, WARM + (80,), 26); img.alpha_composite(g, (wx + 40 - 85, wy + 35 - 75)); d = ImageDraw.Draw(img)
    d.rectangle([wx, wy, wx + 80, wy + 70], fill=(250, 200, 130), outline=(120, 90, 60), width=3)
    d.line([wx + 40, wy, wx + 40, wy + 70], fill=(150, 110, 70), width=3)
    # entrance door + steps
    d.rectangle([520, 860, 640, 1000], fill=(30, 26, 30), outline=(60, 56, 70), width=3)
    d.ellipse([615, 925, 627, 937], fill=(200, 170, 110))
    # street lamp (left), flickers twice per loop
    d.line([170, 1150, 170, 600], fill=(50, 56, 86), width=12); d.line([170, 600, 240, 600], fill=(50, 56, 86), width=10)
    fl = .85 + .15 * math.sin(lf(3) * tt) ** 8
    g = glow_img(180, 180, (255, 200, 140, int(90 * fl)), 30); img.alpha_composite(g, (240 - 90, 615 - 90)); d = ImageDraw.Draw(img)
    d.ellipse([222, 600, 258, 630], fill=(255, 220, 170))
    d.rectangle([0, 1000, W, 1150], fill=(16, 18, 34))           # wet road
    d.rectangle([wx + 10, 1010, wx + 70, 1060], fill=(70, 58, 50))  # window reflection in a puddle
    for (x, ph, sp) in RAIN:                                       # loop-safe rain
        y = 470 + ((ph + tt / DUR * sp * 4) % 1) * 700
        d.line([x, y, x - 6, y + 28], fill=(110, 130, 170), width=2)
    return img

def car(tt, phone_on=.55):
    view = outside(tt)
    glass = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(glass)
    for (x, y, r) in DROPS:
        g.ellipse([x - r, y - r * 1.2, x + r, y + r * 1.2], fill=(170, 190, 230, 70), outline=(210, 225, 255, 110))
    for (x, ph, ln, sp) in STREAKS:
        y = 520 + ((ph + tt / DUR * sp) % 1) * 640
        g.line([x, y, x + 2, y + ln], fill=(190, 210, 245, 90), width=3)
    view.alpha_composite(glass)
    cabin = Image.new("RGBA", (W, H), (8, 10, 20, 255)); cabin.paste(view, (0, 0), WS_MASK)
    d = ImageDraw.Draw(cabin)
    d.polygon([(70, 1150), (1010, 1150), (930, 520), (150, 520)], outline=(40, 46, 70), width=14)
    d.line([540, 520, 540, 560], fill=(40, 46, 70), width=10); d.rounded_rectangle([470, 555, 610, 600], 12, fill=(30, 34, 52))  # mirror
    d.rectangle([0, 1150, W, H], fill=(14, 16, 28)); d.rounded_rectangle([40, 1130, 1040, 1220], 30, fill=(22, 26, 44))
    d.text((780, 1176), "01:12", font=F_CLOCK, fill=CYAN, anchor="mm")
    d.ellipse([250, 1160, 280, 1190], fill=(60, 50, 40))           # engine light off
    # driver from behind, head a little low, still
    sway = 3 * math.sin(lf(2) * tt)
    d.arc([180, 1250, 660, 1730], 200, 340, fill=(50, 56, 84), width=24)   # wheel
    hx, hy = 420 + sway, 1470 + 4 * math.sin(lf(3) * tt)
    d.arc([hx - 190, hy + 30, hx + 190, hy + 330], 200, 340, fill=WHITE, width=8)
    d.ellipse([hx - 66, hy - 66, hx + 66, hy + 66], fill=(18, 22, 44), outline=WHITE, width=9)
    d.arc([hx - 66, hy - 66, hx + 66, hy + 66], 200, 340, fill=(60, 66, 100), width=14)
    # phone in his hand
    on = phone_on
    gl = PHONE_GLOW.copy(); gl.putalpha(gl.getchannel("A").point(lambda v: int(v * on)))
    cabin.alpha_composite(gl, (700 - gl.width // 2, 1510 - gl.height // 2)); d = ImageDraw.Draw(cabin)
    d.rounded_rectangle([650, 1420, 750, 1600], 16, fill=tuple(int(40 + (v - 40) * on) for v in (215, 232, 255)), outline=WHITE, width=3)
    return cabin

def pin_layer():
    L = Image.new("RGBA", (220, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([0, 0, 219, 90], 40, fill=YELLOW + (255,))
    d.polygon([(90, 88), (130, 88), (110, 130)], fill=YELLOW + (255,))
    T(d, (110, 44), "البيت", F_PIN, (18, 20, 36), anchor="mm")
    return L
PIN = pin_layer()
def pin(img, tt):
    if not (T_PIN <= tt < 3.4): return
    k = (tt - T_PIN) / .3
    paste_scaled(img, PIN, WIN_X + 40, WIN_Y - 75 + 4 * math.sin(tt * 5), back(k) if k < 1 else 1, clamp(k * 3))

# ---------- friend's message + your reply (UI that builds in the wide shot) ----------
def friend(img, tt):
    if tt < T_FRIEND: return
    a = clamp((tt - T_FRIEND) / .25) * (1 - clamp((tt - UI_OUT) / .3))
    if a <= 0: return
    L = Image.new("RGBA", (880, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([0, 0, 879, 169], 46, fill=(30, 36, 66, 245), outline=(90, 100, 150, 255), width=3)
    d.ellipse([770, 45, 850, 125], fill=(70, 86, 160), outline=WHITE, width=3)
    T(d, (810, 85), "؟", F_CARD, WHITE, anchor="mm")
    T(d, (745, 30), "حد في بالك", F_CARD, WHITE, anchor="ra")
    T(d, (745, 96), "«أنا تحت البيت… هطلع كمان شوية»", F_CS, (220, 222, 235), anchor="ra")
    k = (tt - T_FRIEND) / .35
    paste_scaled(img, L, W / 2, 690 - 70 * (1 - ease(k)), 1, a)
    # reel thumbnail lands as your message (right after the plane)
    tr = T_PLANE + 1.0
    if tt >= tr:
        kr = (tt - tr) / .3
        R = Image.new("RGBA", (300, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(R)
        d.rounded_rectangle([0, 0, 299, 199], 30, fill=(40, 48, 90, 255), outline=(120, 130, 190, 255), width=3)
        d.ellipse([110, 50, 190, 130], fill=(255, 255, 255, 60), outline=WHITE, width=4)
        d.polygon([(140, 70), (140, 110), (172, 90)], fill=WHITE)
        T(d, (150, 150), "the.unsaid.eg", F_CS, MUTED, anchor="ma")
        paste_scaled(img, R, 250, 855, back(kr) if kr < 1 else 1, a * clamp(kr * 3))
    if tt >= T_TAKE:
        kt = (tt - T_TAKE) / .3
        B = text_layer("خد وقتك", F_LH, (18, 20, 36, 255), False)
        bb = Image.new("RGBA", (B.width + 70, B.height + 40), (0, 0, 0, 0))
        ImageDraw.Draw(bb).rounded_rectangle([0, 0, bb.width - 1, bb.height - 1], 40, fill=YELLOW + (255,))
        bb.alpha_composite(B, (35, 20))
        gl = YEL_GLOW.resize((520, 360))
        gl.putalpha(gl.getchannel("A").point(lambda v: int(v * a * clamp(kt) * math.sin(math.pi * clamp(kt / 2.2)))))
        img.alpha_composite(gl, (int(310 - 260), int(1045 - 180)))
        paste_scaled(img, bb, 310, 1045, back(kt) if kt < 1 else 1, a * clamp(kt * 3))

# ---------- phone close-up: "ليه لسه تحت؟" ----------
PX, PY, PW, PH = 150, 520, 780, 1260
LIST = [("حصل حاجة", 4.04, "x"), ("حد زعّلني", 4.4, "x"), ("محتاج دقيقة لوحدي", 5.88, "ok")]
def phone(tt):
    img = outside(tt).filter(ImageFilter.BoxBlur(14)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, H], fill=(6, 8, 18, 0))
    dim = Image.new("RGBA", (W, H), (6, 8, 18, 150)); img.alpha_composite(dim); d = ImageDraw.Draw(img)
    d.rounded_rectangle([PX - 8, PY - 8, PX + PW + 8, PY + PH + 8], 92, fill=(60, 80, 160, 90))
    d.rounded_rectangle([PX, PY, PX + PW, PY + PH], 84, fill=(12, 15, 30), outline=(90, 100, 150), width=6)
    sx, sy, sw = PX + 22, PY + 22, PW - 44
    d.text((sx + 70, sy + 40), "01:12", font=F_CLOCK, fill=WHITE, anchor="lm")
    T(d, (sx + sw - 50, sy + 18), "ملاحظات", F_CS, YELLOW, anchor="ra")
    T(d, (sx + sw - 50, sy + 110), "ليه لسه تحت؟", font(78, b"Black"), WHITE, anchor="ra")
    d.line([sx + 50, sy + 230, sx + sw - 50, sy + 230], fill=(40, 46, 80), width=3)
    y = sy + 290
    for s, t0, kind in LIST:
        ts = t0 + VD
        if tt < ts - .3: break
        k = clamp((tt - (ts - .3)) / .25)
        col = WHITE
        L = text_layer(s, F_LIST, col + (255,), False)
        x1 = sx + sw - 140; cx = x1 - L.width / 2
        if kind == "ok" and tt >= ts:
            kh = clamp((tt - ts) / .25)
            d.rounded_rectangle([x1 - L.width * kh - 24, y - 12, x1 + 24, y + 98], 26, fill=YELLOW)
            L = text_layer(s, F_LIST, (18, 20, 36, 255), False) if kh > .5 else L
        paste_scaled(img, L, cx, y + 44, back(k) if k < 1 else 1, clamp(k * 3)); d = ImageDraw.Draw(img)
        bx = sx + sw - 70                                   # checkbox
        d.rounded_rectangle([bx - 28, y + 16, bx + 28, y + 72], 12, outline=MUTED, width=4)
        ks = clamp((tt - ts - .15) / .3)
        if kind == "x" and ks > 0:
            x0 = x1 - L.width * ks
            d.line([x1 + 8, y + 50, x0 - 8, y + 50], fill=RED, width=9)
            d.line([bx - 16, y + 28, bx + 16, y + 60], fill=RED, width=6); d.line([bx + 16, y + 28, bx - 16, y + 60], fill=RED, width=6)
        if kind == "ok" and tt >= ts:
            d.line([(bx - 16, y + 44), (bx - 4, y + 58), (bx + 18, y + 26)], fill=YELLOW, width=7)
        y += 150
    return img

_sc = np.zeros((560, W, 4), np.uint8); _sc[:, :, :3] = (8, 10, 22)
_sc[:, :, 3] = (235 * np.clip(1.15 - np.linspace(0, 1, 560), 0, 1) ** 1.4).astype(np.uint8)[:, None]
SCRIM = Image.fromarray(_sc, "RGBA")
WORDS = [("قاعد",.08),("في",.36),("العربية",.44),("تحت",.96),("*البيت…",1.2),
         ("ومش",2.16),("قادر",2.44),("*تطلع.",2.72),
         ("مش",3.6),("عشان",3.8),("حاجة",4.04),("*حصلت…",4.4),
         ("بس",5.32),("محتاج",5.48),("*دقيقة",5.88),("لوحدك.",6.16),
         ("لو",7.12),("حد",7.4),("في",7.56),("*بالك",7.72),("بيعمل",8.0),("كده…",8.32),
         ("*ابعتهوله،",8.96),
         ("وقوله:",9.92),("خد",10.68),("*وقتك.",10.88)]
GROUPS = [(0,5),(5,8),(8,12),(12,16),(16,22),(22,23),(23,26)]
GROUP_END = 11.95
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


PZ = (700, 1500)
def frame(i):
    tt = i / FPS
    plane_on = .55 + .45 * clamp((tt - T_PLANE + .2) / .2) * (1 - clamp((tt - T_PLANE - 1.2) / .4))
    if tt < 3.4:
        k = ease((tt - 2.5) / .9)
        img = cam(car(tt), lerp(1.0, 1.35, k), lerp(W / 2, PZ[0], k), lerp(H / 2, PZ[1] - 100, k)).convert("RGBA")
        pin(img, tt)
    elif tt < 3.75:
        k = ease((tt - 3.4) / .35)
        a = cam(car(tt), lerp(1.35, 3.2, k), PZ[0], PZ[1] - 100 * (1 - k), blur=8 * k)
        b = cam(phone(tt), lerp(1.8, 1.0, k), W / 2, H / 2 + 60, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 6.95:
        img = cam(phone(tt), 1.0 + .015 * (tt - 3.75), W / 2, H / 2 + 60).convert("RGBA")
    elif tt < 7.3:
        k = ease((tt - 6.95) / .35)
        a = cam(phone(tt), lerp(1.05, 1.8, k), W / 2, H / 2 + 60, blur=8 * k)
        b = cam(car(tt), lerp(2.2, 1.0, k), lerp(PZ[0], W / 2, k), lerp(PZ[1], H / 2, k), blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    else:
        img = car(tt, plane_on)
        friend(img, tt)
        if T_PLANE <= tt < T_PLANE + 1.0:         # reel flies from his phone up to the friend's chat
            k = ease((tt - T_PLANE) / 1.0)
            px, py = lerp(700, 250, k), lerp(1440, 855, k) - 180 * math.sin(math.pi * k)
            d = ImageDraw.Draw(img)
            d.polygon([(px - 56, py - 16), (px + 42, py - 42), (px + 22, py - 6), (px + 36, py + 36)], fill=YELLOW)
    if tt >= 11.8:
        k = math.sin(math.pi * clamp((tt - 11.8) / (DUR - 11.8)))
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

# car in the rain: rain on the roof bed, pin pop, strikes, message ding, plane swoosh, "خد وقتك" chime
rain = np.convolve(np.random.default_rng(61).standard_normal(n), np.ones(40) / 40, mode="same")
rain = np.diff(rain, prepend=0)
mix += rain * 9
taps = np.zeros(n); idx = np.random.default_rng(62).integers(0, n, int(DUR * 14)); taps[idx] = np.random.default_rng(63).uniform(.2, .6, len(idx))
mix += np.convolve(taps, np.exp(-np.arange(200) / 30) * np.sin(np.arange(200) * .9), mode="same") * .25
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
def ding(tp, g=.2):
    for j, m in enumerate([88, 95]): add(piano(m, 1.0, 1.0), tp + j * .08, g)
def scratch(tp, g=.12):
    s = noise(.25, 12); add(s, tp, g)
for w_, ts in WORDS:
    if w_.startswith("*"): pop(ts + VD, .12)
pop(T_PIN, .2)
add(WH, 3.35, .55); add(WH, 6.9, .45)
for _, t0, kind in LIST:
    if kind == "x": scratch(t0 + VD + .15, .18)
    else: ding(t0 + VD, .1)
ding(T_FRIEND, .14)
add(WH[::-1].copy(), T_PLANE, .7)
for j, m in enumerate([79, 84, 88]): add(piano(m, 1.6, 1.0), T_TAKE + j * .08, .12)
add(WH[::-1].copy(), 11.75, .5)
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
