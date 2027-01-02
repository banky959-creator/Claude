# [STORY v2] Reel: "مامتك بتتصل بيك وإنت في المترو…" (setting: metro car at night; reset to mama on the sofa at home) — 1080x1920, 30fps, 21.2s
# head fake: upset? forgot too? -> no: she sits by the phone waiting for that "later"; she only wanted your voice. CTA: send it to your mom: بعدين بقت دلوقتي. Ends on her calling back = frame 0. Hook full on frame 0.
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 21.2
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
# ---------- mama version: she calls while you're on the metro; "later" ----------
T_REPLY = 3.76 + VD; T_FORGET = 5.72 + VD; T_Q1 = 6.96 + VD; T_Q2 = 8.2 + VD; T_NO = 9.4 + VD
T_SITS = 10.44 + VD; T_LATER = 12.04 + VD; T_NOTHING = 13.28 + VD; T_VOICE = 15.32 + VD
T_PLANE = 16.24 + VD; T_CARD = 16.9 + VD; T_CALL = 18.4 + VD; T_NOW = 19.52 + VD; GROUP_END = 20.75
def heart_poly(cx, cy, s):
    return [(cx + s * 16 * math.sin(t) ** 3, cy - s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in np.linspace(0, TAU, 60)]
def pill(s, fill, txt=(18, 20, 36)):
    L = text_layer(s, F_PIN, txt + (255,), False)
    bb = Image.new("RGBA", (L.width + 44, L.height + 12), (0, 0, 0, 0))
    ImageDraw.Draw(bb).rounded_rectangle([0, 0, bb.width - 1, bb.height - 1], 34, fill=fill + (255,)); bb.alpha_composite(L, (22, 6))
    return bb
def call_card(state, tt):
    # state: "ring" (incoming), "ended", "sent", "seen"
    L = Image.new("RGBA", (880, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([0, 0, 879, 169], 46, fill=(30, 36, 66, 245), outline=(90, 100, 150, 255), width=3)
    d.ellipse([770, 45, 850, 125], fill=(220, 130, 150), outline=WHITE, width=3); T(d, (810, 85), "م", F_CARD, WHITE, anchor="mm")
    T(d, (745, 28), "ماما", F_CARD, WHITE, anchor="ra")
    if state == "ring":
        T(d, (745, 96), "بتتصل…", F_CS, (140, 225, 150), anchor="ra")
        pul = .5 + .5 * math.sin(lf(12) * tt) ** 2
        d.ellipse([40, 40, 130, 130], fill=(70, 190, 110, int(150 + 105 * pul))); d.ellipse([160, 40, 250, 130], fill=(220, 80, 80, 255))
        d.line([68, 100, 102, 66], fill=WHITE, width=12); d.line([182, 85, 228, 85], fill=WHITE, width=12)
    elif state == "ended":
        T(d, (745, 96), "مكالمة انتهت • ٠:٠٤", F_CS, (170, 176, 200), anchor="ra")
    elif state == "sent":
        T(d, (745, 96), "بعتّلها ريل", F_CS, (220, 222, 235), anchor="ra")
    return L
CARD_Y = 700
def metro_ui(img, tt):
    if tt < 6.35:
        st = "ring" if tt < T_REPLY else "ended" if tt >= T_FORGET else "ring"
        a = 1 - clamp((tt - 6.1) / .25)
        L = call_card("ended" if tt >= T_FORGET else "ring", tt)
        if tt >= T_FORGET: L.putalpha(L.getchannel("A").point(lambda v: int(v * .7)))
        paste_scaled(img, L, W / 2, CARD_Y, 1, a)
    if T_REPLY - .2 <= tt < 6.35:
        k = (tt - T_REPLY + .2) / .3; a = 1 - clamp((tt - 6.1) / .25)
        paste_scaled(img, bub("مش سامعك، هكلمك بعدين", True), 620, 920, back(k) if k < 1 else 1, a * clamp(k * 3))
    for s, t0, x, y, rot in (("زعلت؟", T_Q1, 360, 800, -5), ("نسيت؟", T_Q2, 720, 940, 5)):
        if t0 <= tt < 9.85:
            k = (tt - t0) / .3; a = 1 - clamp((tt - 9.6) / .25)
            paste_scaled(img, pill(s, (60, 70, 120), WHITE), x, y, back(k) if k < 1 else 1, a * clamp(k * 3), rot=rot)
            if tt >= T_NO:
                kk = clamp((tt - T_NO) / .15)
                ImageDraw.Draw(img).line([x - 120 * kk, y + 14, x + 120 * kk, y - 14], fill=(235, 80, 70, int(255 * a)), width=12)
def metro_end(img, tt):
    if T_CARD <= tt < T_CALL:
        k = (tt - T_CARD) / .35
        paste_scaled(img, call_card("sent", tt), W / 2, CARD_Y - 60 * (1 - ease(k)), 1, clamp(k * 3))
    if tt >= T_CALL:                                               # she calls right back: same card as frame 0
        k = clamp((tt - T_CALL) / .25)
        paste_scaled(img, call_card("ring", tt), W / 2, CARD_Y, (1.12 - .12 * ease(k)) if tt < GROUP_END else 1, 1)
    if T_NOW <= tt < GROUP_END + .3:
        k = (tt - T_NOW) / .3; a = 1 - clamp((tt - GROUP_END) / .3)
        paste_scaled(img, pill("بعدين بقت دلوقتي", YELLOW), W / 2, 900, back(k) if k < 1 else 1, a * clamp(k * 3))
        ImageDraw.Draw(img).polygon(heart_poly(W / 2, 1010, 2.2 * (back(clamp(k)) if k < 1 else 1) * a), fill=YELLOW)

# mama at home: sofa, lamp, the phone face-up on the table, the wall clock running
LAMP = glow_img(700, 700, (255, 190, 110, 80), 110)
def home(tt):
    img = Image.new("RGBA", (W, H), (30, 24, 34, 255)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 1380], fill=(36, 28, 40)); d.rectangle([0, 1380, W, H], fill=(22, 18, 26))
    img.alpha_composite(LAMP, (120 - 350, 900 - 350)); d = ImageDraw.Draw(img)
    d.line([120, 1380, 120, 960], fill=(90, 80, 90), width=8); d.polygon([(60, 960), (180, 960), (150, 880), (90, 880)], fill=(240, 200, 140))
    # wall clock: hands sweep from 7 to 11 during the scene
    cx, cy = 760, 620; d.ellipse([cx - 110, cy - 110, cx + 110, cy + 110], fill=(236, 228, 214), outline=(90, 80, 90), width=8)
    prog = clamp((tt - 9.9) / 6.2); hh = 7 + 4 * prog; mm = (hh % 1) * 60 + prog * 240 * 60 / 60
    ha = TAU * (hh / 12) - math.pi / 2; ma = TAU * ((prog * 4) % 1) - math.pi / 2
    d.line([cx, cy, cx + 55 * math.cos(ha), cy + 55 * math.sin(ha)], fill=(40, 30, 40), width=10)
    d.line([cx, cy, cx + 85 * math.cos(ma), cy + 85 * math.sin(ma)], fill=(40, 30, 40), width=6)
    # sofa
    d.rounded_rectangle([200, 1120, 1000, 1420], 50, fill=(90, 60, 70)); d.rounded_rectangle([180, 1260, 1020, 1480], 40, fill=(110, 74, 84))
    # mama seated, headscarf, looking down at the table
    mx, my = 640, 1080 + 3 * math.sin(lf(4) * tt)
    scarf = (150, 110, 130)
    d.line([mx, my + 110, mx - 10, 1300], fill=WHITE, width=10)
    d.line([mx - 10, 1300, mx - 160, 1320, mx - 170, 1560], fill=WHITE, width=10, joint="curve")
    d.line([mx, my + 170, mx - 120, 1250], fill=WHITE, width=10)
    d.polygon([(mx - 66, my), (mx + 66, my), (mx + 92, my + 140), (mx - 92, my + 140)], fill=scarf)
    d.ellipse([mx - 64, my - 64, mx + 64, my + 58], fill=scarf, outline=WHITE, width=8)
    d.ellipse([mx - 44 - 7, my + 8, mx - 44 + 7, my + 24], fill=(18, 22, 44))
    # coffee table + phone face-up, lit
    d.rectangle([150, 1500, 650, 1530], fill=(120, 84, 60)); d.rectangle([180, 1530, 200, 1650], fill=(90, 64, 50)); d.rectangle([600, 1530, 620, 1650], fill=(90, 64, 50))
    g = PHONE_GLOW.copy().resize((300, 300)); img.alpha_composite(g, (400 - 150, 1480 - 150)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([340, 1470, 460, 1500], 8, fill=(215, 232, 255), outline=(150, 160, 190), width=3)
    d.rectangle([700, 1440, 790, 1500], fill=(200, 120, 70)); d.rectangle([700, 1440, 790, 1452], fill=(235, 230, 225))   # her tea, gone cold (no steam)
    return img
def home_ui(img, tt):
    if tt >= T_SITS:                                               # her phone screen, zoomed: last call
        k = (tt - T_SITS) / .35
        L = Image.new("RGBA", (600, 250), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
        d.rounded_rectangle([0, 0, 599, 249], 40, fill=(22, 27, 52, 245), outline=(90, 100, 150, 255), width=3)
        d.ellipse([500, 30, 570, 100], fill=(110, 150, 220)); T(d, (535, 65), "ح", F_CARD, WHITE, anchor="mm")
        T(d, (480, 30), "حبيبي", F_CARD, WHITE, anchor="ra")
        T(d, (480, 96), "آخر مكالمة • ٠:٠٤", F_CS, (200, 204, 225), anchor="ra")
        T(d, (480, 160), "«هكلمك بعدين»", F_CS, YELLOW, anchor="ra")
        paste_scaled(img, L, 560, 1760, back(k) if k < 1 else 1, clamp(k * 3), rot=-3)
        # ring linking the card to the phone on the table
    if tt >= T_LATER:
        k = (tt - T_LATER) / .3
        paste_scaled(img, pill("مستنية", YELLOW), 830, 840, back(k) if k < 1 else 1, clamp(k * 3), rot=5)
    if tt >= T_NOTHING:
        k = (tt - T_NOTHING) / .3
        paste_scaled(img, pill("مش عايزة حاجة", (60, 50, 80), WHITE), 300, 800, back(k) if k < 1 else 1, clamp(k * 3), rot=-4)
    if tt >= T_VOICE:                                              # a voice waveform: just your voice
        k = clamp((tt - T_VOICE) / .4); d = ImageDraw.Draw(img)
        for j in range(15):
            hgt = (20 + 70 * abs(math.sin(j * 1.3 + tt * 7))) * k
            x = 190 + j * 24; d.rounded_rectangle([x, 930 - hgt / 2, x + 12, 930 + hgt / 2], 6, fill=YELLOW)
        paste_scaled(img, pill("صوتك", YELLOW), 650, 930, back(k) if k < 1 else 1, k)
def beat_dots(img, tt):
    beat = 0 if (tt < 6.3 or tt > GROUP_END) else 1 if tt < 9.85 else 2 if tt < 16.1 else 3
    d = ImageDraw.Draw(img)
    for j in range(4):
        cx, cy = 1000 - j * 58, 120
        on = j <= beat
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(YELLOW + (255,)) if on else (40, 46, 78, 255), outline=(90, 100, 150, 255), width=2)
        T(d, (cx, cy + 1), "١٢٣٤"[j], F_BEAT, (18, 20, 36) if on else MUTED, anchor="mm")
_sc = np.zeros((560, W, 4), np.uint8); _sc[:, :, :3] = (8, 10, 22)
_sc[:, :, 3] = (235 * np.clip(1.15 - np.linspace(0, 1, 560), 0, 1) ** 1.4).astype(np.uint8)[:, None]
SCRIM = Image.fromarray(_sc, "RGBA")
WORDS = [("مامتك",.08),("*بتتصل",.52),("بيك",.96),("وإنت",1.173),("في",1.44),("المترو…",1.64),
         ("ترد",2.48),("وتقولها:",2.88),("«مش",3.76),("سامعك،",4.04),("هكلمك",4.52),("*بعدين».",4.96),("وتنسى.",5.72),
         ("فاكرها",6.56),("*زعلت؟",6.96),("فاكرها",7.84),("*نسيت",8.2),("هي",8.48),("كمان؟",8.64),
         ("*لأ.",9.4),
         ("هي",10.16),("قاعدة",10.44),("جنب",10.6),("*الموبايل…",10.84),("*مستنية",11.64),("«بعدين»",12.04),("دي.",12.56),
         ("مش",13.12),("*عايزة",13.28),("حاجة.",13.52),("كانت",14.16),("بس",14.48),("عايزة",14.76),("تسمع",15.0),("*صوتك.",15.32),
         ("ابعتها",16.24),("*لمامتك…",16.64),
         ("وقولها:",17.44),("بعدين",18.4),("بقت",19.2),("*دلوقتي.",19.52)]
GROUPS = [(0,3),(3,6),(6,13),(13,19),(19,20),(20,24),(24,27),(27,30),(30,35),(35,37),(37,41)]
def bub(s, mine=False):
    L = text_layer(s, F_CHAT, ((18, 20, 36) if mine else WHITE) + (255,), False)
    bb = Image.new("RGBA", (L.width + 56, L.height + 20), (0, 0, 0, 0))
    ImageDraw.Draw(bb).rounded_rectangle([0, 0, bb.width - 1, bb.height - 1], 42, fill=(YELLOW if mine else (40, 48, 90)) + (255,))
    bb.alpha_composite(L, (28, 10)); return bb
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
    if tt < 9.85:
        m, _, _ = metro(tt); img = cam(m, 1.0 + .01 * tt, W / 2, H / 2).convert("RGBA"); metro_ui(img, tt)
    elif tt < 10.2:
        k = ease((tt - 9.85) / .35); m, _, _ = metro(tt)
        a = cam(m, lerp(1.1, 2.0, k), 610, 1436, blur=8 * k)
        b = cam(home(tt), lerp(1.5, 1.0, k), W / 2, H / 2, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 16.1:
        img = cam(home(tt), 1.0 + .01 * (tt - 10.2), W / 2, H / 2).convert("RGBA"); home_ui(img, tt)
    elif tt < 16.45:
        k = ease((tt - 16.1) / .35); m, _, _ = metro(tt)
        h_ = home(tt); home_ui(h_, tt)
        a = cam(h_, lerp(1.06, 1.8, k), W / 2, H / 2, blur=8 * k)
        b = cam(m, lerp(1.5, 1.0, k), W / 2, H / 2, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    else:
        m, _, (px, py) = metro(tt); img = m.convert("RGBA")
        if T_PLANE <= tt < T_PLANE + .8:
            k = ease((tt - T_PLANE) / .8)
            qx, qy = lerp(px, 900, k), lerp(py, CARD_Y + 40, k) - 200 * math.sin(math.pi * k)
            ImageDraw.Draw(img).polygon([(qx - 56, qy - 16), (qx + 42, qy - 42), (qx + 22, qy - 6), (qx + 36, qy + 36)], fill=YELLOW)
        metro_end(img, tt)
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

# metro: rail rumble + clacks, ringtone at the start and at the callback, pops, swooshes, thud, warm chord, plane
rum = np.convolve(np.random.default_rng(81).standard_normal(n), np.ones(900) / 900, mode="same"); mix += rum * 9
tq = np.arange(int(.08 * SR)) / SR; clack = np.random.default_rng(3).standard_normal(len(tq)) * np.exp(-tq * 60)
for k in range(int(DUR / .9)):
    if not (9.85 < k * .9 < 16.1): add(clack, k * .9, .05); add(clack, k * .9 + .12, .04)
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
def ring(tp, g=.06):
    for j, m in enumerate([84, 88, 91, 88]): add(piano(m, .5, 1.0), tp + j * .14, g)
for t0 in (0.05, 1.3, T_CALL, T_CALL + 1.25):
    if t0 < GROUP_END: ring(t0)
for w_, ts in WORDS:
    if w_.startswith("*"): pop(ts + VD, .1)
add(WH, 9.8, .55); add(WH[::-1].copy(), 16.05, .45)
tq = np.arange(int(.3 * SR)) / SR; add(np.sin(2 * np.pi * 70 * tq) * np.exp(-tq * 14), T_NO, .45)
for j, m in enumerate([72, 76, 79, 84]): add(piano(m, 2.2, 1.0), T_VOICE + j * .1, .1)
add(WH[::-1].copy(), T_PLANE, .65)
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
