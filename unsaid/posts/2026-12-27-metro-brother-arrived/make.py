# [STORY v2] Reel: "أخوك… كل ما تركب المترو بالليل، يبعتلك: وصلت؟" (setting: metro car at night) — 1080x1920, 30fps, 21.6s
# head fake: is he watching you / still sees you as small? -> no: since dad travelled, he waits for your آه to sleep. CTA: send it to your brother and tell him: وصلت. Hook full on frame 0.
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 21.6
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


# ---------- world: metro car at night, window, the other train passing (loop-safe) ----------
TAU = 2 * math.pi
def lf(n): return TAU * n / DUR
F_CARD = font(46, b"Bold"); F_CS = font(38, b"SemiBold"); F_ROW = font(44, b"Bold"); F_ROWS = font(36, b"SemiBold")
F_LED = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 34); F_PIN = font(40, b"Black")
F_LEDA = font(40, b"Bold")
WX0, WY0, WX1, WY1 = 70, 560, 1010, 1130
rng2 = np.random.default_rng(20)
STREAKS = [(rng2.uniform(0, 3000), rng2.uniform(WY0 + 20, WY1 - 20), rng2.uniform(80, 340), rng2.uniform(2, 7),
            [(245, 185, 66), (255, 240, 210), (150, 190, 255), (235, 120, 90)][rng2.integers(0, 4)], int(rng2.integers(4, 10))) for _ in range(46)]
BLDG = [(rng2.uniform(0, 2400), rng2.uniform(120, 420), rng2.uniform(90, 220)) for _ in range(16)]
T_REFL = 99; T_TRAIN0, T_TRAIN1 = 99, 99
T_MSG = 99; T_PLANE = 18.0 + VD

def sway(tt): return 6 * math.sin(lf(5) * tt) + 2 * math.sin(lf(15) * tt)

def other_train(img, tt):
    if not (T_TRAIN0 <= tt < T_TRAIN1): return None
    kin = ease((tt - T_TRAIN0) / 1.0); kout = ease((tt - (T_TRAIN1 - 1.0)) / 1.0)
    x = lerp(W + 100, 0, kin) + lerp(0, -1200, kout)          # left edge of the other car
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rectangle([x, WY0 + 30, x + 1300, WY1 - 10], fill=(38, 44, 74, 255))
    for k in range(3):                                            # its windows, warm inside
        wx = x + 80 + k * 420
        d.rounded_rectangle([wx, WY0 + 90, wx + 330, WY1 - 120], 24, fill=(70, 62, 52, 255), outline=(90, 98, 130, 255), width=6)
    # the someone, standing in the middle window, holding the strap, on the way home
    fx, fy = x + 80 + 420 + 165, WY0 + 210
    col = (225, 205, 170, 255)
    d.ellipse([fx - 40, fy - 40, fx + 40, fy + 40], fill=(30, 28, 34, 255), outline=col, width=6)
    d.line([fx, fy + 40, fx, fy + 230], fill=col, width=7); d.line([fx, fy + 70, fx + 30, fy - 90], fill=col, width=7)
    d.line([fx, fy + 70, fx - 50, fy + 150], fill=col, width=7)
    lit = clamp((tt - T_MSG) / .3)
    if lit > 0:
        g = glow_img(160, 160, (150, 190, 255, int(120 * lit)), 24); L.alpha_composite(g, (int(fx - 50 - 80), int(fy + 150 - 80))); d = ImageDraw.Draw(L)
    d.rounded_rectangle([fx - 64, fy + 128, fx - 36, fy + 172], 5, fill=tuple(int(lerp(40, v, lit)) for v in (215, 232, 255)) + (255,))
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rectangle([WX0, WY0, WX1, WY1], fill=255)
    L.putalpha(Image.fromarray(np.minimum(np.asarray(L.getchannel("A")), np.asarray(m))))
    img.alpha_composite(L)
    return (fx, fy)

def window_outside(img, tt):
    d = ImageDraw.Draw(img)
    d.rectangle([WX0, WY0, WX1, WY1], fill=(12, 17, 38))
    for (bx, bh, bw) in BLDG:
        x = WX1 - ((bx + tt / DUR * 2 * 2400) % 2400) + 300
        d.rectangle([x, WY1 - bh, x + bw, WY1], fill=(20, 26, 52))
        for wy in range(int(WY1 - bh + 20), WY1 - 20, 46):
            for wx in range(int(x + 16), int(x + bw - 16), 40):
                if (int(wx * 7 + wy * 3 + bx)) % 5 == 0: d.rectangle([wx, wy, wx + 14, wy + 18], fill=(170, 140, 70))
    st = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
    for (sx, sy, ln, th, col, nn) in STREAKS:
        x = WX1 + 200 - ((sx + tt / DUR * nn * 3000) % 3000)
        sd.line([x, sy, x + ln, sy], fill=col + (230,), width=int(th))
    img.alpha_composite(st.filter(ImageFilter.GaussianBlur(3))); img.alpha_composite(st)
    d = ImageDraw.Draw(img)
    for k in range(3):
        x = WX1 + 100 - ((k * 700 + tt / DUR * 14 * 2100) % 2100)
        d.rectangle([x, WY0, x + 46, WY1], fill=(8, 10, 22))

def stick(d, x, y, col, r=66):
    d.ellipse([x - r, y - r, x + r, y + r], fill=(18, 22, 44), outline=col, width=9)
    for ox in (-22, 22): d.ellipse([x + ox - 8, y - 8 + 14 - 9, x + ox + 8, y - 8 + 14 + 9], fill=col)
    neck = y + r
    d.line([x, neck, x, neck + 250], fill=col, width=10)
    d.line([x, neck + 60, x - 70, neck + 190], fill=col, width=10); d.line([x - 70, neck + 190, x - 10, neck + 215], fill=col, width=10)
    d.line([x, neck + 60, x + 70, neck + 190], fill=col, width=10); d.line([x + 70, neck + 190, x + 10, neck + 215], fill=col, width=10)
    d.line([x, neck + 250, x - 60, neck + 300], fill=col, width=10); d.line([x - 60, neck + 300, x - 70, neck + 470], fill=col, width=10)
    d.line([x, neck + 250, x + 60, neck + 300], fill=col, width=10); d.line([x + 60, neck + 300, x + 70, neck + 470], fill=col, width=10)

STATIONS = "المحطة الجاية: حلوان … آخر الخط …   "
def led(img, tt):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([170, 455, 910, 520], 16, fill=(8, 6, 10), outline=(60, 60, 80), width=4)
    L = LED_STRIP
    off = (tt / DUR) * L.width                                  # one full scroll per loop
    m = Image.new("RGBA", (720, 56), (0, 0, 0, 0))
    m.alpha_composite(L, (int(off - L.width), 0)); m.alpha_composite(L, (int(off), 0))
    img.alpha_composite(m, (180, 460))
def _led():
    t = text_layer(STATIONS, F_LEDA, (255, 150, 60, 255), False)
    t = t.crop((0, max(0, t.height // 2 - 28), t.width, t.height // 2 + 28))
    return t
LED_STRIP = _led()

def metro(tt, refl=0.0):
    sw = sway(tt)
    img = Image.new("RGBA", (W, H), (14, 17, 34, 255))
    window_outside(img, tt)
    spot = other_train(img, tt)
    d = ImageDraw.Draw(img)
    rf = Image.new("RGBA", (W, H), (0, 0, 0, 0)); rd = ImageDraw.Draw(rf)
    rx, ry = 600 + sw * .6, 860
    a = int(60 + 120 * refl)
    rd.ellipse([rx - 60, ry - 60, rx + 60, ry + 60], outline=(200, 210, 240, a), width=7)
    rd.line([rx, ry + 60, rx, ry + 260], fill=(200, 210, 240, int(a * .75)), width=8)
    img.alpha_composite(rf.filter(ImageFilter.GaussianBlur(2)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([WX0 - 18, WY0 - 18, WX1 + 18, WY1 + 18], 34, outline=(46, 54, 86), width=22)
    d.line([(WX0 + WX1) // 2, WY0, (WX0 + WX1) // 2, WY1], fill=(46, 54, 86), width=14)
    d.rectangle([0, 0, W, 150], fill=(10, 12, 26))
    d.line([0, 420, W, 420], fill=(70, 78, 110), width=10)
    led(img, tt); d = ImageDraw.Draw(img)
    d.rectangle([0, 1520, W, 1600], fill=(40, 48, 84)); d.rectangle([0, 1600, W, 1700], fill=(24, 28, 50)); d.rectangle([0, 1700, W, H], fill=(10, 11, 22))
    d.line([140, 420, 140, 1700], fill=(80, 88, 120), width=12)   # pole
    x, y = 610 + sw, 1150
    stick(d, x, y, WHITE)
    px, py = x, y + 66 + 220
    on = .7 + .3 * clamp((tt - T_PLANE + .2) / .2) * (1 - clamp((tt - T_PLANE - 1.2) / .3))
    gl = PHONE_GLOW.copy(); gl.putalpha(gl.getchannel("A").point(lambda v: int(v * on)))
    img.alpha_composite(gl, (int(px - gl.width / 2), int(py - gl.height / 2))); d = ImageDraw.Draw(img)
    d.rounded_rectangle([px - 40, py - 62, px + 40, py + 62], 12, fill=(20, 24, 40), outline=(200, 210, 240), width=4)
    d.rectangle([px - 30, py - 50, px + 30, py + 50], fill=(70, 100, 190))
    if T_REFL <= tt < 4.3:                                      # ring around your reflection
        k = (tt - T_REFL) / .4; aa = 1 - clamp((tt - 4.0) / .3); rr = 110 * (back(k) if k < 1 else 1)
        d.ellipse([rx - rr, ry + 60 - rr, rx + rr, ry + 60 + rr], outline=YELLOW + (int(255 * aa),), width=7)
    return img, spot, (px, py)

PZ = (610, 1436)
F_BEAT = font(30, b"Black"); F_CHAT = font(52, b"SemiBold"); F_DAY = font(34, b"SemiBold")
T_ASK = 3.973 + VD; T_AH = 7.04 + VD; T_WATCH = 9.0 + VD; T_SMALL = 10.72 + VD; T_NO = 11.6 + VD
T_DAD = 13.68 + VD; T_WAIT = 15.2 + VD; T_MSGIN = 15.56 + VD; T_SLEEP = 17.12 + VD
T_CARD = 19.0 + VD; T_SEEN = 20.2 + VD; GROUP_END = 21.1
def heart_poly(cx, cy, s):
    return [(cx + s * 16 * math.sin(t) ** 3, cy - s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in np.linspace(0, TAU, 60)]
def pill(s, fill, txt=(18, 20, 36)):
    L = text_layer(s, F_PIN, txt + (255,), False)
    bb = Image.new("RGBA", (L.width + 44, L.height + 12), (0, 0, 0, 0))
    ImageDraw.Draw(bb).rounded_rectangle([0, 0, bb.width - 1, bb.height - 1], 34, fill=fill + (255,)); bb.alpha_composite(L, (22, 6))
    return bb
def bub(s, mine=False):
    L = text_layer(s, F_CHAT, ((18, 20, 36) if mine else WHITE) + (255,), False)
    bb = Image.new("RGBA", (L.width + 56, L.height + 20), (0, 0, 0, 0))
    ImageDraw.Draw(bb).rounded_rectangle([0, 0, bb.width - 1, bb.height - 1], 42, fill=(YELLOW if mine else (40, 48, 90)) + (255,))
    bb.alpha_composite(L, (28, 10)); return bb
def card(name, sub, subcol, heart=0.0):
    L = Image.new("RGBA", (880, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([0, 0, 879, 169], 46, fill=(30, 36, 66, 245), outline=(90, 100, 150, 255), width=3)
    d.ellipse([770, 45, 850, 125], fill=(110, 150, 220), outline=WHITE, width=3); T(d, (810, 85), "ك", F_CARD, WHITE, anchor="mm")
    T(d, (745, 28), name, F_CARD, WHITE, anchor="ra"); T(d, (745, 96), sub, F_CS, subcol, anchor="ra")
    if heart > 0: d.polygon(heart_poly(90, 85, 2 * (.6 + .4 * heart)), fill=YELLOW + (int(255 * heart),))
    return L
B_ASK = bub("وصلت؟"); B_AH = bub("آه", True)

PX, PY, PW, PH = 150, 470, 780, 1330
DAYS = [("الخميس", 5.0), ("امبارح", 5.45), ("النهارده", 5.9)]
def phone(tt):
    m, _, _ = metro(tt)
    img = m.filter(ImageFilter.BoxBlur(14)); img.alpha_composite(Image.new("RGBA", (W, H), (6, 8, 18, 150))); d = ImageDraw.Draw(img)
    d.rounded_rectangle([PX - 8, PY - 8, PX + PW + 8, PY + PH + 8], 92, fill=(60, 80, 160, 90))
    d.rounded_rectangle([PX, PY, PX + PW, PY + PH], 84, fill=(12, 15, 30), outline=(90, 100, 150), width=6)
    sx, sy, sw = PX + 22, PY + 22, PW - 44
    d.rounded_rectangle([sx, sy, sx + sw, sy + 170], 60, fill=(22, 27, 52))
    d.ellipse([sx + sw - 130, sy + 40, sx + sw - 40, sy + 130], fill=(110, 150, 220)); T(d, (sx + sw - 85, sy + 85), "ك", F_ROW, WHITE, anchor="mm")
    T(d, (sx + sw - 155, sy + 50), "أخويا", F_ROW, WHITE, anchor="ra")
    for j, (day, t0) in enumerate(DAYS):
        if tt < t0: break
        y = sy + 260 + j * 330
        k = (tt - t0) / .25
        T(ImageDraw.Draw(img), (sx + sw / 2, y - 50), day + " • ١١:٤٠ م", F_DAY, MUTED, anchor="ma")
        paste_scaled(img, B_ASK, sx + 40 + B_ASK.width / 2, y + 40, back(k) if k < 1 else 1, clamp(k * 3))
        ta_ = t0 + .22 if j < 2 else T_AH
        if tt >= ta_:
            k2 = (tt - ta_) / .25
            paste_scaled(img, B_AH, sx + sw - 40 - B_AH.width / 2, y + 160, back(k2) if k2 < 1 else 1, clamp(k2 * 3))
    if tt >= T_AH + .5:                                            # "just آه" stamp
        k = clamp((tt - T_AH - .5) / .3)
        P = Image.new("RGBA", (440, 120), (0, 0, 0, 0)); pd = ImageDraw.Draw(P)
        pd.rounded_rectangle([0, 0, 439, 119], 30, outline=(235, 80, 70, 255), width=8)
        T(pd, (220, 22), "٣ مرات: آه", font(54, b"Black"), (235, 80, 70), anchor="ma")
        paste_scaled(img, P, sx + sw / 2 - 100, sy + 1200, (1.5 - .5 * ease(k)) if k < 1 else 1, clamp(k * 2.5), rot=-6)
    return img

# brother's side: the building across town, one window still lit
rng3 = np.random.default_rng(27)
WINS = [(c, r, rng3.uniform(0, 1) < .22) for r in range(7) for c in range(4)]
BWX, BWY, BWW, BWH = 300, 880, 480, 460
def bro(tt):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt)
    d.rectangle([90, 520, 990, H], fill=(20, 26, 52))
    for (c, r, on) in WINS:
        x = 140 + c * 215; y = 580 + r * 200
        if BWX - 30 < x + 150 and x < BWX + BWW + 30 and BWY - 30 < y + 140 and y < BWY + BWH + 30: continue
        d.rectangle([x, y, x + 150, y + 140], fill=(120, 98, 56) if on else (14, 18, 36))
    sl = 1 - ease((tt - T_SLEEP) / .5)                             # his light goes off when your آه lands
    room = tuple(int(lerp(14, v, sl)) for v in (52, 60, 92))
    d.rectangle([BWX, BWY, BWX + BWW, BWY + BWH], fill=room, outline=(46, 54, 86), width=14)
    hx, hy = BWX + 180, BWY + 150 + 3 * math.sin(lf(6) * tt)
    col = tuple(int(lerp(70, 235, sl)) for _ in range(3))
    d.line([BWX + 14, BWY + 330, BWX + BWW - 14, BWY + 330], fill=tuple(int(v * .7) for v in room), width=30)    # couch
    d.ellipse([hx - 52, hy - 52, hx + 52, hy + 52], fill=(18, 22, 44), outline=col, width=8)
    d.line([hx, hy + 52, hx + 10, BWY + 315], fill=col, width=9)
    d.line([hx + 10, BWY + 315, hx + 120, BWY + 320, hx + 130, BWY + BWH - 20], fill=col, width=9, joint="curve")
    ph = (hx + 100, hy + 120)
    d.line([hx + 4, hy + 100, ph[0] - 10, ph[1] + 20], fill=col, width=9)
    if sl > 0:
        g = PHONE_GLOW.copy().resize((260, 260)); g.putalpha(g.getchannel("A").point(lambda v: int(v * sl)))
        img.alpha_composite(g, (int(ph[0] - 130), int(ph[1] - 130))); d = ImageDraw.Draw(img)
    d.rounded_rectangle([ph[0] - 18, ph[1] - 30, ph[0] + 18, ph[1] + 30], 6, fill=tuple(int(lerp(30, v, sl)) for v in (215, 232, 255)))
    return img, ph

def bro_ui(img, tt, ph):
    if tt < T_SLEEP + .2:
        a = 1 - clamp((tt - T_SLEEP) / .3)
        paste_scaled(img, pill("١٢:٤٠ ص", (60, 70, 120), WHITE), BWX + BWW / 2, BWY - 70, 1, a)
    if T_DAD <= tt:                                                # polaroid: dad, airport
        k = (tt - T_DAD) / .35
        L = Image.new("RGBA", (300, 340), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
        d.rectangle([0, 0, 299, 339], fill=(236, 232, 220, 255)); d.rectangle([20, 20, 279, 250], fill=(60, 80, 130, 255))
        for (x, r) in ((105, 34), (190, 26)):
            d.ellipse([x - r, 120 - r, x + r, 120 + r], outline=(236, 232, 220, 255), width=6)
            d.line([x, 120 + r, x, 240], fill=(236, 232, 220, 255), width=7)
        d.polygon([(150, 50), (240, 70), (150, 78)], fill=(236, 232, 220, 255))
        T(d, (150, 268), "بابا • المطار", F_CS, (40, 40, 50), anchor="ma")
        paste_scaled(img, L, 250, 640, back(k) if k < 1 else 1, clamp(k * 3), rot=8)
    if T_WAIT <= tt:
        k = (tt - T_WAIT) / .3
        paste_scaled(img, pill("مستني رسالتك", YELLOW), 760, 690, back(k) if k < 1 else 1, clamp(k * 3), rot=-5)
    if T_MSGIN <= tt:
        k = (tt - T_MSGIN) / .3
        paste_scaled(img, B_AH, ph[0] + 150, ph[1] - 130, back(k) if k < 1 else 1, clamp(k * 3))
    if tt >= T_SLEEP + .3:
        k = clamp((tt - T_SLEEP - .3) / .35)
        ImageDraw.Draw(img).polygon(heart_poly(BWX + BWW / 2, BWY + BWH / 2 - 40, 3.4 * back(k)), fill=YELLOW)

def beat_dots(img, tt):
    beat = 0 if (tt < 4.6 or tt > GROUP_END) else 1 if tt < 8.6 else 2 if tt < 12.0 else 3
    d = ImageDraw.Draw(img)
    for j in range(4):
        cx, cy = 1000 - j * 58, 120
        on = j <= beat
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(YELLOW + (255,)) if on else (40, 46, 78, 255), outline=(90, 100, 150, 255), width=2)
        T(d, (cx, cy + 1), "١٢٣٤"[j], F_BEAT, (18, 20, 36) if on else MUTED, anchor="mm")

PILLS = [("بيراقبك؟", T_WATCH, 300, 760, 6), ("شايفك صغير؟", T_SMALL, 720, 900, -5)]
_sc = np.zeros((560, W, 4), np.uint8); _sc[:, :, :3] = (8, 10, 22)
_sc[:, :, 3] = (235 * np.clip(1.15 - np.linspace(0, 1, 560), 0, 1) ** 1.4).astype(np.uint8)[:, None]
SCRIM = Image.fromarray(_sc, "RGBA")
WORDS = [("أخوك…",.08),("كل",1.12),("ما",1.36),("تركب",1.56),("المترو",1.84),("بالليل،",2.2),
         ("يبعتلك:",2.96),("*«وصلت؟».",3.973),("كل",4.96),("مرة.",5.2),
         ("وإنت",6.04),("بترد",6.28),("*«آه»",7.04),("وخلاص.",7.52),
         ("فاكره",8.64),("*بيراقبك؟",9.0),
         ("فاكره",9.88),("لسه",10.24),("شايفك",10.427),("*صغير؟",10.72),
         ("*لأ.",11.6),
         ("أخوك…",12.4),("من",13.28),("يوم",13.44),("ما",13.56),("بابا",13.68),("*سافر،",13.92),
         ("هو",14.76),("اللي",14.92),("بقى",15.04),("*مستني",15.2),("الرسالة",15.56),("دي…",16.08),
         ("عشان",16.56),("يعرف",16.76),("*ينام.",17.12),
         ("ابعتها",18.0),("*لأخوك…",18.293),
         ("وقوله:",19.28),("*وصلت.",20.2)]
GROUPS = [(0,6),(6,10),(10,14),(14,16),(16,20),(20,21),(21,27),(27,33),(33,36),(36,38),(38,40)]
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
    if tt < 4.3:
        m, _, ph = metro(tt)
        img = cam(m, 1.0 + .02 * tt, W / 2, H / 2 + 40).convert("RGBA")
        if tt >= T_ASK - .25:
            k = (tt - T_ASK + .25) / .3
            paste_scaled(img, card("أخويا", "وصلت؟", (220, 222, 235)), W / 2, 640, back(k) if k < 1 else 1, clamp(k * 3))
    elif tt < 4.6:
        k = ease((tt - 4.3) / .3)
        m, _, _ = metro(tt)
        a = cam(m, lerp(1.09, 3.0, k), PZ[0], PZ[1] - 100 * (1 - k), blur=8 * k)
        b = cam(phone(tt), lerp(1.8, 1.0, k), W / 2, H / 2 + 60, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 8.45:
        img = cam(phone(tt), 1.0 + .012 * (tt - 4.6), W / 2, H / 2 + 60).convert("RGBA")
    elif tt < 8.75:
        k = ease((tt - 8.45) / .3)
        m, _, _ = metro(tt)
        a = cam(phone(tt), lerp(1.05, 1.8, k), W / 2, H / 2 + 60, blur=8 * k)
        b = cam(m, lerp(1.6, 1.15, k), PZ[0], 1200, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 11.75:
        m, _, _ = metro(tt)
        img = cam(m, 1.15 + .02 * (tt - 8.75), PZ[0], 1200).convert("RGBA")
        for s, t0, x, y, rot in PILLS:
            if tt >= t0:
                k = (tt - t0) / .3
                paste_scaled(img, pill(s, (60, 70, 120), WHITE), x, y, back(k) if k < 1 else 1, clamp(k * 3), rot=rot)
        if tt >= T_NO:                                             # "لأ": strike both
            k = clamp((tt - T_NO) / .15); d = ImageDraw.Draw(img)
            for s, t0, x, y, rot in PILLS:
                d.line([x - 170 * k, y + 14, x + 170 * k, y - 14], fill=(235, 80, 70), width=12)
    elif tt < 12.1:
        k = ease((tt - 11.75) / .35)
        m, _, _ = metro(tt); bimg, ph = bro(tt)
        a = cam(m, lerp(1.21, 2.2, k), PZ[0], 1200, blur=8 * k)
        b = cam(bimg, lerp(1.6, 1.0, k), BWX + BWW / 2, BWY + 120, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 17.95:
        bimg, ph = bro(tt)
        img = cam(bimg, 1.0 + .012 * (tt - 12.1), BWX + BWW / 2, BWY + 120).convert("RGBA")
        z = 1.0 + .012 * (tt - 12.1)
        cy0 = clamp(BWY + 120 - H / z / 2, 0, H - H / z); cx0 = clamp(BWX + BWW / 2 - W / z / 2, 0, W - W / z)
        ph2 = ((ph[0] - cx0) * z, (ph[1] - cy0) * z)
        bro_ui(img, tt, ph2)
    elif tt < 18.3:
        k = ease((tt - 17.95) / .35)
        bimg, ph = bro(tt); m, _, _ = metro(tt)
        a = cam(bimg, lerp(1.07, 1.8, k), BWX + BWW / 2, BWY + 120, blur=8 * k)
        b = cam(m, lerp(1.5, 1.0, k), W / 2, H / 2 + 40, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    else:
        m, _, ph = metro(tt)
        z = 1.0 + .02 * (DUR - tt) * (4.3 / (DUR - 18.3)) * 0
        img = cam(m, 1.0, W / 2, H / 2 + 40).convert("RGBA")
        if T_PLANE <= tt < T_PLANE + .9:
            k = ease((tt - T_PLANE) / .9)
            px, py = lerp(ph[0], 900, k), lerp(ph[1] - 60, 700, k) - 220 * math.sin(math.pi * k)
            ImageDraw.Draw(img).polygon([(px - 56, py - 16), (px + 42, py - 42), (px + 22, py - 6), (px + 36, py + 36)], fill=YELLOW)
        if tt >= T_CARD:
            a = clamp((tt - T_CARD) / .3) * (1 - clamp((tt - GROUP_END) / .3))
            seen = tt >= T_SEEN
            c = card("أخويا", "اتشاف" if seen else "وصلت", (120, 220, 150) if seen else (220, 222, 235), clamp((tt - T_SEEN - .1) / .3) if seen else 0)
            paste_scaled(img, c, W / 2, 640 - 60 * (1 - ease((tt - T_CARD) / .35)), 1, a)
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

# metro: rumble, rail clicks, pops, swooshes, stamp thud, dings, warm chord at the reveal, plane
rum = np.convolve(np.random.default_rng(56).standard_normal(n), np.ones(900) / 900, mode="same"); mix += rum * (8 + 2 * np.sin(2 * np.pi * 5 / DUR * ta))
tq = np.arange(int(.05 * SR)) / SR; clk = np.random.default_rng(4).standard_normal(len(tq)) * np.exp(-tq * 90)
for k in range(int(DUR / 1.35)):
    add(clk, .3 + k * 1.35, .06); add(clk, .45 + k * 1.35, .05)
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
def ding(tp, g=.2):
    for j, m in enumerate([88, 95]): add(piano(m, 1.0, 1.0), tp + j * .08, g)
for w_, ts in WORDS:
    if w_.startswith("*"): pop(ts + VD, .1)
ding(T_ASK - .25, .12)
for _, t0 in DAYS: pop(t0, .08)
add(WH, 4.25, .5); add(WH[::-1].copy(), 8.4, .4); add(WH, 11.7, .55); add(WH[::-1].copy(), 17.9, .45)
tq = np.arange(int(.3 * SR)) / SR; add(np.sin(2 * np.pi * 70 * tq) * np.exp(-tq * 14), T_AH + .6, .45)
add(np.sin(2 * np.pi * 70 * tq) * np.exp(-tq * 14), T_NO, .4)
ding(T_MSGIN, .1)
for j, m in enumerate([72, 76, 79, 84]): add(piano(m, 2.4, 1.0), T_SLEEP + j * .1, .1)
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
