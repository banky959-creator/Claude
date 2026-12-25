# [STORY v2] Reel: "أبوك بقاله نص ساعة قاعد في العربية تحت البيت…" (setting: dad in the car under the house in the rain, engine off) — 1080x1920, 30fps, 21.5s
# head fake: tired from work / upset with you -> he is replaying the song you two played every school morning. CTA: send it to your dad and go sit next to him. Hook full on frame 0.
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 21.5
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

F_ROW = font(44, b"Bold"); F_ROWS = font(34, b"SemiBold"); F_CHAT = font(52, b"SemiBold"); F_BIG = font(58, b"Black")
T_HALF = 1.04 + VD; T_CARP = 1.72 + VD; T_OFF = 3.84 + VD; T_RAINP = 5.12 + VD
T_TIRED = 6.4 + VD; T_UPSET = 7.84 + VD; T_DOWN = 9.2 + VD; T_SONG = 10.72 + VD; T_DAILY = 12.0 + VD
T_SCHOOL = 12.96 + VD; T_END = 14.48 + VD; T_NOT = 15.2 + VD; T_SMALL = 17.36 + VD; T_PLANE = 18.24 + VD
T_SEEN = 19.64 + VD; END_OUT = 20.5
CAR_X0, CAR_X1, CAR_Y = 260, 820, 1040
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

def you_amt(tt): return ease((tt - (T_NOT + .2)) / .5) * (1 - ease((tt - END_OUT) / .4))

def street(tt):
    """outside view with dad's car parked under the building"""
    img = outside(tt); d = ImageDraw.Draw(img)
    d.rectangle([0, 1150, W, H], fill=(12, 14, 28)); d.rectangle([0, 1150, W, 1168], fill=(40, 46, 74))     # curb + wet sidewalk
    for (rx, rc, rw) in ((240, (255, 210, 150), 40), (600, (250, 200, 130), 50), (460, (150, 190, 255), 60)):
        R = glow_img(rw * 3, 520, rc + (55,), 30); img.alpha_composite(R, (rx - rw * 3 // 2, 1190))
    d = ImageDraw.Draw(img)
    for (x, ph, sp) in RAIN[:45]:                                   # splashes on the sidewalk (loop-safe)
        q = (ph + tt / DUR * sp * 6) % 1
        yy = 1220 + (x * 7 % 600)
        d.arc([x - 14 * q, yy - 4 * q, x + 14 * q, yy + 4 * q], 180, 360, fill=(110, 130, 170, int(200 * (1 - q))), width=2)
    x0, x1, y = CAR_X0, CAR_X1, CAR_Y
    gl = PHONE_GLOW.copy().resize((260, 200)); gl.putalpha(gl.getchannel("A").point(lambda v: int(v * .45)))
    img.alpha_composite(gl, (430 - 130, 990 - 100)); d = ImageDraw.Draw(img)
    d.polygon([(x0 + 110, y), (x0 + 190, y - 90), (x1 - 190, y - 90), (x1 - 110, y)], fill=(40, 46, 78))       # cabin
    d.polygon([(x0 + 135, y - 6), (x0 + 200, y - 78), (540 - 8, y - 78), (540 - 8, y - 6)], fill=(20, 26, 50))   # driver window
    d.polygon([(540 + 8, y - 6), (540 + 8, y - 78), (x1 - 200, y - 78), (x1 - 135, y - 6)], fill=(20, 26, 50))
    # dad in the driver seat
    d.ellipse([440 - 26, y - 62, 440 + 26, y - 10], outline=WHITE, width=5, fill=(18, 22, 44))
    ya = you_amt(tt)
    if ya > 0:                                                   # you, in the passenger seat
        yc = tuple(int(lerp(a, b, ya)) for a, b in zip((20, 26, 50), (245, 185, 66)))
        d.ellipse([640 - 24, y - 58, 640 + 24, y - 10], outline=yc, width=5, fill=(18, 22, 44))
    d.rounded_rectangle([x0, y - 10, x1, y + 70], 30, fill=(56, 64, 104))                                      # body
    d.line([x0 + 40, y + 24, x1 - 40, y + 24], fill=(70, 80, 124), width=4)
    d.ellipse([x1 - 34, y + 6, x1 - 6, y + 26], fill=(200, 60, 60) if False else (90, 40, 46))               # tail light off
    d.ellipse([x0 + 6, y + 6, x0 + 30, y + 26], fill=(80, 80, 70))                                            # head light off
    for wx in (x0 + 120, x1 - 120):
        d.ellipse([wx - 44, y + 36, wx + 44, y + 124], fill=(14, 16, 28), outline=(70, 76, 110), width=6)
    return img

P_HALF = pill("٣٠ دقيقة", YELLOW); P_DAD = pill("بابا", (50, 58, 96), WHITE)
P_OFF = pill("الموتور طافي", (50, 58, 96), WHITE)
def street_ui(img, tt, z=1.0, cc=(W / 2, H / 2)):
    def sp(x, y): return ((x - cc[0]) * z + W / 2, (y - cc[1]) * z + H / 2)
    for P, t0, (x, y) in ((P_HALF, T_HALF, (700, 860)), (P_DAD, T_CARP, (440, 910)), (P_OFF, T_OFF, (330, 1210))):
        if t0 <= tt < 6.0:
            k = (tt - t0) / .3; a = 1 - clamp((tt - 5.7) / .25)
            qx, qy = sp(x, y); paste_scaled(img, P, qx, qy + 4 * math.sin(lf(9) * tt + x), back(k) if k < 1 else 1, a * clamp(k * 3))
    if T_SMALL <= tt < END_OUT + .3:                               # heart over the car
        k = (tt - T_SMALL) / .4; a = 1 - clamp((tt - END_OUT) / .3)
        L = Image.new("RGBA", (300, 300), (0, 0, 0, 0)); ld = ImageDraw.Draw(L)
        ld.polygon(heart_poly(150, 150, 5.5), fill=YELLOW + (255,))
        gl = YEL_GLOW.resize((420, 420)); gl.putalpha(gl.getchannel("A").point(lambda v: int(v * a * .7)))
        hx, hy = sp(540, 870); img.alpha_composite(gl, (int(hx - 210), int(hy - 210)))
        paste_scaled(img, L, hx, hy, back(k) if k < 1 else 1, a * clamp(k * 3))

PX, PY, PW, PH = 150, 520, 780, 1260
def shell(bg):
    img = bg.filter(ImageFilter.BoxBlur(14)); img.alpha_composite(Image.new("RGBA", (W, H), (6, 8, 18, 150))); d = ImageDraw.Draw(img)
    d.rounded_rectangle([PX - 8, PY - 8, PX + PW + 8, PY + PH + 8], 92, fill=(60, 80, 160, 90))
    d.rounded_rectangle([PX, PY, PX + PW, PY + PH], 84, fill=(12, 15, 30), outline=(90, 100, 150), width=6)
    return img, d, PX + 22, PY + 22, PW - 44

B_ASK = bub("إنت تحت؟", True)
P_TIRED = pill("تعبان؟", (50, 58, 96), WHITE); P_UPSET = pill("زعلان مني؟", (50, 58, 96), WHITE)
def your_phone(tt):
    img, d, sx, sy, sw = shell(street(tt))
    d.rounded_rectangle([sx, sy, sx + sw, sy + 170], 60, fill=(22, 27, 52))
    d.ellipse([sx + sw - 130, sy + 40, sx + sw - 40, sy + 130], fill=(90, 120, 190)); T(d, (sx + sw - 85, sy + 85), "ب", F_ROW, WHITE, anchor="mm")
    T(d, (sx + sw - 155, sy + 50), "بابا", F_ROW, WHITE, anchor="ra")
    T(d, (sx + sw / 2, sy + 230), "النهارده ١١:٢٠", F_ROWS, MUTED, anchor="ma")
    k = (tt - 6.25) / .3
    paste_scaled(img, B_ASK, sx + sw - 40 - B_ASK.width / 2, sy + 360, back(k) if k < 1 else 1, clamp(k * 3))
    d = ImageDraw.Draw(img)
    if tt >= 6.7: T(d, (sx + sw - 40, sy + 420), "اتشاف", F_ROWS, (120, 220, 150), anchor="ra")
    for P, t0, y in ((P_TIRED, T_TIRED, sy + 760), (P_UPSET, T_UPSET, sy + 880)):
        if tt >= t0:
            k = (tt - t0) / .3
            paste_scaled(img, P, sx + sw / 2, y, back(k) if k < 1 else 1, clamp(k * 3))
    return img

def art(w):
    """album art: a kid's crayon drawing of the car, the sun, the school"""
    im = Image.new("RGBA", (w, w), (255, 236, 190, 255)); d = ImageDraw.Draw(im)
    d.ellipse([w * .08, w * .08, w * .3, w * .3], fill=(245, 170, 60))
    for a in range(8):
        an = a * TAU / 8; cx, cy = w * .19, w * .19
        d.line([cx + math.cos(an) * w * .14, cy + math.sin(an) * w * .14, cx + math.cos(an) * w * .19, cy + math.sin(an) * w * .19], fill=(245, 170, 60), width=5)
    d.rectangle([w * .55, w * .25, w * .9, w * .6], fill=(220, 110, 90)); d.polygon([(w * .52, w * .25), (w * .725, w * .1), (w * .93, w * .25)], fill=(150, 80, 70))
    d.rectangle([w * .68, w * .42, w * .78, w * .6], fill=(120, 70, 60))
    d.rectangle([0, w * .72, w, w], fill=(120, 190, 110))
    d.rounded_rectangle([w * .12, w * .6, w * .58, w * .76], 14, fill=(80, 120, 200))
    d.polygon([(w * .2, w * .6), (w * .28, w * .5), (w * .45, w * .5), (w * .52, w * .6)], fill=(80, 120, 200))
    for cx in (w * .22, w * .48): d.ellipse([cx - 18, w * .74 - 18, cx + 18, w * .74 + 18], fill=(40, 40, 50))
    return im
ART = art(360)
def player(tt):
    img, d, sx, sy, sw = shell(car(tt, .15))
    T(d, (sx + sw / 2, sy + 40), "شغال دلوقتي", F_ROWS, MUTED, anchor="ma")
    k = (tt - T_SONG) / .35
    if k > 0:
        paste_scaled(img, ART, sx + sw / 2, sy + 330, back(k) if k < 1 else 1, clamp(k * 3))
        d = ImageDraw.Draw(img)
        T(d, (sx + sw / 2, sy + 540), "أغنية الصبح", F_BIG, WHITE, anchor="ma")
        T(d, (sx + sw / 2, sy + 625), "رايحين المدرسة • ٢٠٠٨", F_ROWS, MUTED, anchor="ma")
        # progress: close to the end; when it ends he plays it again
        p = .78 + .2 * clamp((tt - T_SONG) / (T_END - T_SONG))
        if tt >= T_END + .3: p = .02 + .05 * clamp((tt - T_END - .3) / 1.5)
        bx0, bx1, by = sx + 80, sx + sw - 80, sy + 720
        d.rounded_rectangle([bx0, by - 6, bx1, by + 6], 6, fill=(50, 58, 96))
        fx = bx1 - (bx1 - bx0) * p                                     # RTL progress
        d.rounded_rectangle([fx, by - 6, bx1, by + 6], 6, fill=YELLOW)
        d.ellipse([fx - 14, by - 14, fx + 14, by + 14], fill=WHITE)
        cx, cy = sx + sw / 2, sy + 840                                 # controls
        d.ellipse([cx - 56, cy - 56, cx + 56, cy + 56], fill=YELLOW)
        d.rectangle([cx - 20, cy - 24, cx - 8, cy + 24], fill=(18, 20, 36)); d.rectangle([cx + 8, cy - 24, cx + 20, cy + 24], fill=(18, 20, 36))
        rp = 1.0 if tt >= T_END else 0.0                                # repeat icon lights up
        rcol = YELLOW if rp else MUTED
        d.arc([cx + 140, cy - 30, cx + 200, cy + 30], 30, 330, fill=rcol, width=6)
        d.polygon([(cx + 196, cy - 22), (cx + 210, cy - 2), (cx + 186, cy - 4)], fill=rcol)
    if tt >= T_DAILY:
        k = (tt - T_DAILY) / .3
        P = pill("اتشغلت ١٢ مرة النهارده", YELLOW)
        paste_scaled(img, P, sx + sw / 2, sy + 990, back(k) if k < 1 else 1, clamp(k * 3))
    if tt >= T_SCHOOL:                                                  # the polaroid on the dashboard
        k = (tt - T_SCHOOL) / .35
        Pl = Image.new("RGBA", (260, 300), (0, 0, 0, 0)); pd = ImageDraw.Draw(Pl)
        pd.rectangle([0, 0, 259, 299], fill=(245, 242, 232, 255)); pd.rectangle([16, 16, 243, 230], fill=(150, 190, 230, 255))
        kx, ky = 130, 120
        pd.ellipse([kx - 34, ky - 34, kx + 34, ky + 34], fill=(240, 205, 170), outline=(30, 34, 60), width=4)
        pd.arc([kx - 16, ky, kx + 16, ky + 20], 20, 160, fill=(30, 34, 60), width=4)
        pd.rounded_rectangle([kx - 44, ky + 34, kx + 44, ky + 110], 14, fill=(220, 90, 90))
        pd.rounded_rectangle([kx + 30, ky + 30, kx + 70, ky + 90], 10, fill=(80, 120, 200))     # backpack
        T(pd, (130, 244), "أول يوم", F_ROWS, (40, 44, 70), anchor="ma")
        paste_scaled(img, Pl, sx + 120, sy + 230, back(k) if k < 1 else 1, clamp(k * 3), rot=8)
    return img

def dad_card(img, tt):
    if tt < T_PLANE + .9: return
    a = clamp((tt - T_PLANE - .9) / .3) * (1 - clamp((tt - END_OUT) / .4))
    if a <= 0: return
    L = Image.new("RGBA", (880, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([0, 0, 879, 169], 46, fill=(30, 36, 66, 245), outline=(90, 100, 150, 255), width=3)
    d.ellipse([770, 45, 850, 125], fill=(90, 120, 190), outline=WHITE, width=3); T(d, (810, 85), "ب", F_CARD, WHITE, anchor="mm")
    T(d, (745, 28), "بابا", F_CARD, WHITE, anchor="ra")
    seen = tt >= T_SEEN
    T(d, (745, 96), "اتشاف" if seen else "بعتّله ريل", F_CS, (120, 220, 150) if seen else (220, 222, 235), anchor="ra")
    if seen:
        k = clamp((tt - T_SEEN - .2) / .3)
        if k > 0: d.polygon(heart_poly(90, 85, 2 * (.6 + .4 * k)), fill=YELLOW + (int(255 * k),))
    k = (tt - T_PLANE - .9) / .35
    paste_scaled(img, L, W / 2, 640 - 60 * (1 - ease(k)), 1, a)

_sc = np.zeros((560, W, 4), np.uint8); _sc[:, :, :3] = (8, 10, 22)
_sc[:, :, 3] = (235 * np.clip(1.15 - np.linspace(0, 1, 560), 0, 1) ** 1.4).astype(np.uint8)[:, None]
SCRIM = Image.fromarray(_sc, "RGBA")
WORDS = [("أبوك",.08),("بقاله",.44),("نص",.84),("*ساعة",1.04),
         ("قاعد",1.4),("في",1.64),("*العربية",1.72),("تحت",2.24),("البيت.",2.48),
         ("الموتور",3.36),("*طافي…",3.84),
         ("والمطر",4.68),("*شغال.",5.12),
         ("فاكره",6.08),("*تعبان",6.4),("من",6.72),("الشغل؟",6.84),
         ("أو",7.48),("*زعلان",7.84),("من",8.16),("حاجة؟",8.28),
         ("*نزلتله…",9.2),
         ("لقيته",10.04),("مشغل",10.4),("*الأغنية",10.72),
         ("اللي",11.067),("كنتوا",11.2),("*بتسمعوها",11.467),
         ("كل",12.0),("يوم",12.36),("وإنت",12.52),("رايح",12.76),("*المدرسة.",12.96),
         ("ومستنيها",13.84),("*تخلص.",14.48),
         ("هو",15.2),("مش",15.44),("*تعبان…",15.64),
         ("هو",16.48),("بيفتكرك",16.64),("وإنت",17.12),("*صغير.",17.36),
         ("ابعتها",18.24),("*لأبوك…",18.6),
         ("وانزل",19.44),("اقعد",19.64),("*جنبه",19.88),("شوية.",20.12)]
GROUPS = [(0,4),(4,9),(9,11),(11,13),(13,17),(17,21),(21,22),(22,25),(25,28),(28,33),(33,35),(35,38),(38,42),(42,44),(44,48)]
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

GROUP_END = 20.95
F_BEAT = font(34, b"Bold")
def beat_dots(img, tt):
    beat = 0 if (tt < 5.95 or tt > GROUP_END) else 1 if tt < 9.3 else 2 if tt < 15.3 else 3
    d = ImageDraw.Draw(img)
    for j in range(4):
        cx, cy = 1000 - j * 58, 120
        on = j <= beat
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(YELLOW + (255,)) if on else (40, 46, 78, 255), outline=(90, 100, 150, 255), width=2)
        T(d, (cx, cy + 1), "١٢٣٤"[j], F_BEAT, (18, 20, 36) if on else MUTED, anchor="mm")

CZ = (540, 1000)
BZ, BC = 1.3, (540, 880)
def frame(i):
    tt = i / FPS
    if tt < 5.95:
        img = cam(street(tt), BZ + .012 * tt, BC[0], BC[1]).convert("RGBA"); street_ui(img, tt, BZ + .012 * tt, BC)
    elif tt < 6.3:
        k = ease((tt - 5.95) / .35)
        a = cam(street(tt), lerp(BZ + .07, 2.4, k), lerp(BC[0], CZ[0], k), lerp(BC[1], CZ[1], k), blur=8 * k)
        b = cam(your_phone(tt), lerp(1.8, 1.0, k), W / 2, H / 2 + 60, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 9.3:
        img = cam(your_phone(tt), 1.0 + .01 * (tt - 6.3), W / 2, H / 2 + 60).convert("RGBA")
    elif tt < 9.65:
        k = ease((tt - 9.3) / .35)
        a = cam(your_phone(tt), lerp(1.03, 1.8, k), W / 2, H / 2 + 60, blur=8 * k)
        b = cam(car(tt, .15), lerp(1.6, 1.0, k), W / 2, H / 2, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 10.7:
        k = ease((tt - 10.2) / .5)
        img = cam(car(tt, .15), lerp(1.0, 1.25, k), lerp(W / 2, 780, k), lerp(H / 2, 1180, k)).convert("RGBA")
    elif tt < 11.0:
        k = ease((tt - 10.7) / .3)
        a = cam(car(tt, .15), lerp(1.25, 2.4, k), 780, 1180, blur=8 * k)
        b = cam(player(tt), lerp(1.8, 1.0, k), W / 2, H / 2 + 60, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 15.3:
        z = 1.0 + .006 * (tt - 11.0)
        if T_END <= tt < T_END + .4: z += .04 * math.sin(math.pi * (tt - T_END) / .4)
        img = cam(player(tt), z, W / 2, H / 2 + 60).convert("RGBA")
    elif tt < 15.65:
        k = ease((tt - 15.3) / .35)
        a = cam(player(tt), lerp(1.03, 1.8, k), W / 2, H / 2 + 60, blur=8 * k)
        b = cam(street(tt), lerp(2.2, 1.6, k), CZ[0], CZ[1] - 60, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    else:
        k = ease((tt - 18.0) / 1.2)
        z = lerp(1.6, BZ, k); ccx = lerp(CZ[0], BC[0], k); ccy = lerp(CZ[1] - 60, BC[1], k)
        img = cam(street(tt), z, ccx, ccy).convert("RGBA")
        street_ui(img, tt, z, (ccx, ccy))
        if T_PLANE <= tt < T_PLANE + .9:
            k = ease((tt - T_PLANE) / .9)
            px, py = lerp(540, 470, k), lerp(1900, (CAR_Y - 40 - ccy) * z + H / 2, k) - 200 * math.sin(math.pi * k)
            d = ImageDraw.Draw(img)
            d.polygon([(px - 56, py - 16), (px + 42, py - 42), (px + 22, py - 6), (px + 36, py + 36)], fill=YELLOW)
        dad_card(img, tt)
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

# rain on the roof, pops, swooshes, a soft music-box loop from the car (the song), repeat chime, plane, seen ding
rain = np.random.default_rng(77).standard_normal(n); rain = rain - np.convolve(rain, np.ones(8) / 8, mode="same"); mix += rain * .5
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
def ding(tp, g=.2):
    for j, m in enumerate([88, 95]): add(piano(m, 1.0, 1.0), tp + j * .08, g)
for w_, ts in WORDS:
    if w_.startswith("*"): pop(ts + VD, .12)
for t0 in (T_HALF, T_CARP, T_OFF, T_TIRED, T_UPSET, T_DAILY, T_SCHOOL): pop(t0, .14)
add(WH, 5.9, .5); add(WH[::-1].copy(), 9.25, .4); add(WH, 10.65, .5); add(WH[::-1].copy(), 15.25, .45)
tune = [79, 81, 83, 86, 83, 81, 79, 76]
for j, m in enumerate(tune):                                              # the school song, music-box, from the car speaker
    add(piano(m + 12, .9, .8), T_SONG + .1 + j * .45, .05)
for j, m in enumerate(tune[:4]): add(piano(m + 12, .9, .8), T_END + .35 + j * .45, .05)
for j, m in enumerate([76, 79, 84]): add(piano(m, 1.8, 1.0), T_SMALL + j * .09, .11)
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
