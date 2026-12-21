# [STORY v2] Reel: "أبوك عمره ما قالك: أنا فخور بيك." (setting: Cairo balcony at night, dad alone on his chair, the Tower far off) — 1080x1920, 30fps, 23.7s
# head fake: you think he is upset or does not see you — his wallpaper is your graduation, your one message is pinned, and «أنا فخور بيك» sits unsent in his drafts. Send to a sibling.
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


# ---------- world: Cairo balcony at night, dad alone on his chair, the Tower far off ----------
TAU = 2 * math.pi
def lf(n): return TAU * n / DUR
F_CARD = font(46, b"Bold"); F_CS = font(38, b"SemiBold"); F_ROW = font(44, b"Bold"); F_ROWS = font(36, b"SemiBold")
F_PIN = font(44, b"Black"); F_CHAT = font(52, b"SemiBold"); F_TIME = font(130, b"Bold")
T_EVERY = 4.72 + VD; T_SILENT = 5.68 + VD; T_ANGRY = 6.92 + VD; T_NOTSEE = 8.32 + VD
T_WALL = 10.4 + VD; T_GRAD = 12.12 + VD; T_SWIPE = 13.04 + VD; T_PIN = 15.2 + VD
T_CHAT = 16.36 + VD; T_PROUD = 18.52 + VD; T_PLANE = 20.08 + VD; T_SIB = 21.6 + VD; END_OUT = 22.6
rngb = np.random.default_rng(21)
SKY = [(int(x), int(rngb.uniform(150, 420)), int(rngb.uniform(70, 160))) for x in np.arange(0, W, 90)]
SWIN = [(rngb.uniform(0, W), rngb.uniform(0, 1), rngb.uniform(0, 6.3), int(rngb.integers(1, 3))) for _ in range(70)]

def tower(d, tt, x=800, base=1180, top=560):
    d.polygon([(x - 26, base), (x + 26, base), (x + 14, top + 60), (x - 14, top + 60)], fill=(34, 40, 70))
    for yy in range(int(top + 80), base, 34):
        w = 14 + 12 * (yy - top) / (base - top)
        d.line([x - w, yy, x + w, yy + 20], fill=(44, 52, 88), width=2); d.line([x + w, yy, x - w, yy + 20], fill=(44, 52, 88), width=2)
    d.polygon([(x - 14, top + 60), (x - 40, top + 10), (x - 18, top + 22), (x, top - 10), (x + 18, top + 22), (x + 40, top + 10), (x + 14, top + 60)], fill=(40, 48, 82))
    d.line([x, top - 10, x, top - 70], fill=(60, 66, 100), width=4)
    on = (math.sin(lf(8) * tt) > 0)
    d.ellipse([x - 7, top - 78, x + 7, top - 64], fill=(235, 70, 70) if on else (90, 40, 50))

def person_seated_back(d, x, y, col=WHITE, tt=0.0):
    br = 3 * math.sin(lf(5) * tt)
    d.ellipse([x - 66, y - 66 + br, x + 66, y + 66 + br], fill=(18, 22, 44), outline=col, width=9)    # back of the head
    d.arc([x - 170, y + 70 + br, x + 170, y + 330 + br], 200, 340, fill=col, width=9)                # slumped shoulders
    d.line([x, y + 66, x, y + 300], fill=col, width=10)
    d.line([x, y + 300, x - 70, y + 300], fill=col, width=10); d.line([x, y + 300, x + 70, y + 300], fill=col, width=10)

def balcony(tt, sib=0.0):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, .7)
    img.alpha_composite(MOON_GLOW, (130 - 130, 640 - 130)); d = ImageDraw.Draw(img)
    d.ellipse([105, 615, 155, 665], fill=(235, 232, 200))
    tower(d, tt)
    for (x, h, w) in SKY:                                            # skyline
        d.rectangle([x, 1180 - h, x + w, 1180], fill=(22, 27, 52))
    for (x, yf, ph, n) in SWIN:
        y = 1180 - 40 - yf * 330
        on = math.sin(lf(n) * tt + ph) > -.3
        d.rectangle([x, y, x + 12, y + 16], fill=(170, 136, 70) if on else (30, 36, 62))
    d.rectangle([0, 1180, W, H], fill=(14, 17, 34)); d.rectangle([0, 1170, W, 1196], fill=(44, 50, 84))
    # dad on the plastic chair, back to us, phone low in his hand
    fx, fy = 470, 1120
    gl = PHONE_GLOW.copy(); gl.putalpha(gl.getchannel("A").point(lambda v: int(v * .6)))
    img.alpha_composite(gl, (int(fx + 90 - gl.width / 2), int(fy + 330 - gl.height / 2))); d = ImageDraw.Draw(img)
    d.rectangle([fx - 120, 1420, fx + 120, 1440], fill=(70, 60, 54)); d.line([fx - 100, 1440, fx - 100, 1660], fill=(70, 60, 54), width=10)
    d.line([fx + 100, 1440, fx + 100, 1660], fill=(70, 60, 54), width=10); d.rectangle([fx - 130, 1230, fx + 130, 1250], fill=(70, 60, 54))
    person_seated_back(d, fx, fy, tt=tt)
    d.rounded_rectangle([fx + 76, fy + 300, fx + 112, fy + 360], 7, fill=(215, 232, 255), outline=WHITE, width=3)
    # tea glass on the ledge, steaming (loop-safe)
    tx = 860
    d.polygon([(tx - 30, 1370), (tx + 30, 1370), (tx + 24, 1440), (tx - 24, 1440)], fill=(200, 140, 90)); d.rectangle([tx - 30, 1366, tx + 30, 1376], fill=(230, 230, 235))
    for k in range(3):
        ph = (tt / DUR * 9 + k / 3) % 1
        sx = tx - 12 + 12 * k + 8 * math.sin(ph * 6 + k); sy = 1350 - ph * 90
        d.ellipse([sx - 6, sy - 6, sx + 6, sy + 6], fill=(220, 220, 230, int(150 * (1 - ph))))
    # railing
    d.rectangle([0, 1520, W, 1542], fill=(80, 88, 124))
    for bx in range(20, W, 70): d.rectangle([bx, 1542, bx + 14, 1800], fill=(58, 64, 98))
    d.rectangle([0, 1800, W, 1830], fill=(80, 88, 124))
    return img

def pill(s, fill, txt=(18, 20, 36)):
    L = text_layer(s, F_PIN, txt + (255,), False)
    bb = Image.new("RGBA", (L.width + 44, L.height + 12), (0, 0, 0, 0))
    ImageDraw.Draw(bb).rounded_rectangle([0, 0, bb.width - 1, bb.height - 1], 34, fill=fill + (255,)); bb.alpha_composite(L, (22, 6))
    return bb
P_EVERY = pill("كل ليلة", YELLOW); P_ANGRY = pill("زعلان منك؟", (50, 58, 96), WHITE); P_NOTSEE = pill("مش شايفك؟", (50, 58, 96), WHITE)
def balcony_ui(img, tt):
    if T_EVERY <= tt < 6.85:
        k = (tt - T_EVERY) / .3; a = 1 - clamp((tt - 6.6) / .25)
        paste_scaled(img, P_EVERY, 470, 900 + 4 * math.sin(tt * 4), back(k) if k < 1 else 1, a * clamp(k * 3))
    if T_SILENT <= tt < 6.85:                                     # empty speech bubble over his head
        k = (tt - T_SILENT) / .3; a = 1 - clamp((tt - 6.6) / .25)
        B = Image.new("RGBA", (220, 140), (0, 0, 0, 0)); bd = ImageDraw.Draw(B)
        bd.rounded_rectangle([0, 0, 219, 100], 46, fill=(40, 48, 90, 240)); bd.polygon([(60, 98), (100, 98), (70, 138)], fill=(40, 48, 90, 240))
        for q in range(3): bd.ellipse([66 + q * 34 - 9, 41, 66 + q * 34 + 9, 59], fill=(150, 160, 190, 255))
        paste_scaled(img, B, 640, 1000, back(k) if k < 1 else 1, a * clamp(k * 3))
    for P, t0, y in ((P_ANGRY, T_ANGRY, 860), (P_NOTSEE, T_NOTSEE, 980)):
        if t0 <= tt < 9.45:
            k = (tt - t0) / .3; a = 1 - clamp((tt - 9.2) / .25)
            paste_scaled(img, P, 700, y, back(k) if k < 1 else 1, a * clamp(k * 3))

# ---------- dad's phone: wallpaper, pinned chat, the draft he never sent ----------
PX, PY, PW, PH = 150, 520, 780, 1280
def wallpaper(w, h, tt):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 255)); g = np.zeros((h, w, 3), np.uint8); t_ = np.linspace(0, 1, h)[:, None]
    for c, (a, b) in enumerate(((120, 60), (170, 90), (230, 140))): g[:, :, c] = (a * (1 - t_) + b * t_).astype(np.uint8)
    im = Image.fromarray(g).convert("RGBA"); d = ImageDraw.Draw(im)
    d.ellipse([w * .06, h * .26, w * .26, h * .37], fill=(255, 236, 180))                        # sun
    d.rectangle([0, h * .72, w, h], fill=(60, 110, 70))
    x, y = w * .5, h * .5                                                                     # you, in the gown and cap
    d.polygon([(x - 90, y + 70), (x + 90, y + 70), (x + 130, y + 330), (x - 130, y + 330)], fill=(30, 34, 60))
    d.ellipse([x - 62, y - 62, x + 62, y + 62], fill=(240, 205, 170), outline=(30, 34, 60), width=6)
    d.arc([x - 30, y - 5, x + 30, y + 35], 20, 160, fill=(30, 34, 60), width=6)
    d.ellipse([x - 28, y - 22, x - 14, y - 8], fill=(30, 34, 60)); d.ellipse([x + 14, y - 22, x + 28, y - 8], fill=(30, 34, 60))
    d.polygon([(x - 100, y - 60), (x, y - 110), (x + 100, y - 60), (x, y - 25)], fill=(30, 34, 60))
    d.line([x + 70, y - 60, x + 85, y + 10], fill=YELLOW, width=6); d.ellipse([x + 77, y + 4, x + 93, y + 20], fill=YELLOW)
    d.line([x + 70, y + 110, x + 160, y + 20], fill=(30, 34, 60), width=14)                    # raised arm with the diploma
    d.rounded_rectangle([x + 140, y - 10, x + 210, y + 30], 8, fill=(245, 240, 225))
    for k in range(40):
        cx = (k * 137) % w; cy = ((k * 211) % int(h * .7) + (tt * 60)) % (h * .7)
        d.rectangle([cx, cy, cx + 10, cy + 16], fill=[(245, 185, 66), (235, 90, 110), (110, 190, 240), (250, 250, 250)][k % 4])
    return im

def phone(tt):
    img = balcony(tt).filter(ImageFilter.BoxBlur(14)); img.alpha_composite(Image.new("RGBA", (W, H), (6, 8, 18, 150))); d = ImageDraw.Draw(img)
    d.rounded_rectangle([PX - 8, PY - 8, PX + PW + 8, PY + PH + 8], 92, fill=(60, 80, 160, 90))
    d.rounded_rectangle([PX, PY, PX + PW, PY + PH], 84, fill=(6, 8, 16), outline=(90, 100, 150), width=6)
    sx, sy, sw, sh = PX + 14, PY + 14, PW - 28, PH - 28
    mask = Image.new("L", (sw, sh), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, sw - 1, sh - 1], 76, fill=255)
    scr = Image.new("RGBA", (sw, sh), (6, 8, 16, 255))
    wa = clamp((tt - T_WALL) / .5)
    if wa > 0:
        wp = wallpaper(sw, sh, tt); wp.putalpha(int(255 * wa)); scr.alpha_composite(wp)
    sd = ImageDraw.Draw(scr)
    sd.text((sw / 2, 210), "11:40", font=F_TIME2, fill=(255, 255, 255), anchor="mm")
    T(sd, (sw / 2, 300), "الخميس", F_CS, (235, 235, 240), anchor="ma")
    if tt >= T_GRAD:
        k = (tt - T_GRAD) / .3
        P = pill("يوم التخرج", YELLOW)
        paste_scaled(scr, P, sw / 2, sh * .5 + 420, back(k) if k < 1 else 1, clamp(k * 3) * (1 - clamp((tt - T_SWIPE) / .2)))
    # chat list slides up over the lock screen
    up = ease((tt - T_SWIPE) / .45)
    if up > 0:
        L = Image.new("RGBA", (sw, sh), (12, 15, 30, 255)); ld = ImageDraw.Draw(L)
        T(ld, (sw - 50, 50), "الرسايل", font(66, b"Black"), WHITE, anchor="ra")
        rows = [("ابني", "كل سنة وانت طيب يا بابا", "٣ مارس", True), ("العيلة", "صورة", "امبارح", False), ("أبو محمد", "تمام يا حاج", "الأحد", False)]
        y = 190
        for nm, msg, tm, pinned in rows:
            ld.rounded_rectangle([24, y, sw - 24, y + 150], 30, fill=(26, 32, 62) if pinned else (12, 15, 30))
            ld.ellipse([sw - 150, y + 25, sw - 50, y + 125], fill=(70, 86, 160) if pinned else (50, 58, 96))
            T(ld, (sw - 100, y + 75), nm[0], F_ROW, WHITE, anchor="mm")
            T(ld, (sw - 175, y + 24), nm, F_ROW, WHITE, anchor="ra")
            T(ld, (sw - 175, y + 86), msg, F_ROWS, MUTED, anchor="ra")
            ld.text((50, y + 30), tm, font=F_ROWS, fill=MUTED, direction="rtl", language="ar")
            y += 170
        scr.alpha_composite(L, (0, int(sh * (1 - up))))
        if tt >= T_PIN:                                                # pin on his son's chat
            k = (tt - T_PIN) / .3
            pin = Image.new("RGBA", (90, 90), (0, 0, 0, 0)); pd = ImageDraw.Draw(pin)
            pd.ellipse([0, 0, 89, 89], fill=YELLOW); pd.line([45, 20, 45, 60], fill=(18, 20, 36), width=8); pd.ellipse([28, 14, 62, 42], fill=(18, 20, 36)); pd.line([45, 60, 45, 76], fill=(18, 20, 36), width=4)
            paste_scaled(scr, pin.resize((62, 62)), 80, int(sh * (1 - up)) + 190 + 108, back(k) if k < 1 else 1, clamp(k * 3))
    # open the chat: the old message, and the draft he never sent
    op = ease((tt - T_CHAT) / .4)
    if op > 0:
        C = Image.new("RGBA", (sw, sh), (12, 15, 30, 255)); cd = ImageDraw.Draw(C)
        cd.rounded_rectangle([0, 0, sw, 170], 0, fill=(22, 27, 52))
        cd.ellipse([sw - 150, 40, sw - 60, 130], fill=(70, 86, 160)); T(cd, (sw - 105, 85), "ا", F_ROW, WHITE, anchor="mm")
        T(cd, (sw - 175, 55), "ابني", F_ROW, WHITE, anchor="ra")
        T(cd, (sw / 2, 230), "٣ مارس", F_CS, MUTED, anchor="ma")
        B = text_layer("كل سنة وانت طيب يا بابا", F_CHAT, WHITE + (255,), False)
        bb = Image.new("RGBA", (B.width + 50, B.height + 16), (0, 0, 0, 0)); ImageDraw.Draw(bb).rounded_rectangle([0, 0, bb.width - 1, bb.height - 1], 40, fill=(40, 48, 90, 255)); bb.alpha_composite(B, (25, 8))
        C.alpha_composite(bb, (40, 300))
        cd = ImageDraw.Draw(C)
        iy = sh - 200
        hl = clamp((tt - T_PROUD) / .3)
        cd.rounded_rectangle([30, iy, sw - 150, iy + 120], 60, fill=tuple(int(lerp(a, b, hl)) for a, b in zip((26, 32, 62), YELLOW)), outline=(70, 80, 130), width=3)
        T(cd, (sw - 190, iy + 26), "أنا فخور بيك", F_CHAT, (18, 20, 36) if hl > .5 else WHITE, anchor="ra")
        cd.ellipse([sw - 130, iy + 10, sw - 30, iy + 110], fill=(50, 58, 96))                          # send button, never pressed
        cd.polygon([(sw - 98, iy + 36), (sw - 98, iy + 84), (sw - 56, iy + 60)], fill=(110, 118, 150))
        T(cd, (sw - 190, iy - 56), "مسودة • من ٣ مارس", F_ROWS, MUTED, anchor="ra")
        scr.alpha_composite(C, (int(sw * (1 - op)), 0))
    sm = scr.copy(); sm.putalpha(Image.fromarray(np.minimum(np.asarray(scr.getchannel("A")), np.asarray(mask))))
    img.alpha_composite(sm, (sx, sy))
    if T_PROUD <= tt < T_PROUD + .8:
        gl = YEL_GLOW.copy(); gl.putalpha(gl.getchannel("A").point(lambda v: int(v * .8 * math.sin(math.pi * clamp((tt - T_PROUD) / .8)))))
        img.alpha_composite(gl, (int(sx + sw / 2 - 350 + 40), int(sy + sh - 140 - 350)))
    return img
F_TIME2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 140)

# ---------- end: the sibling chat card ----------
def sib_card(img, tt):
    if tt < T_PLANE + .9: return
    a = clamp((tt - T_PLANE - .9) / .3) * (1 - clamp((tt - END_OUT) / .4))
    if a <= 0: return
    L = Image.new("RGBA", (880, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([0, 0, 879, 169], 46, fill=(30, 36, 66, 245), outline=(90, 100, 150, 255), width=3)
    d.ellipse([770, 45, 850, 125], fill=(200, 120, 140), outline=WHITE, width=3); T(d, (810, 85), "أ", F_CARD, WHITE, anchor="mm")
    T(d, (745, 28), "أخوك", F_CARD, WHITE, anchor="ra")
    seen = tt >= T_SIB
    T(d, (745, 96), "اتشاف" if seen else "بعتّله ريل", F_CS, (120, 220, 150) if seen else (220, 222, 235), anchor="ra")
    if seen:
        k = clamp((tt - T_SIB - .3) / .3)
        S = 70; cx, cy = 90, 85
        pts = [(cx + 2 * 16 * math.sin(t) ** 3 * (.6 + .4 * k), cy - 2 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) * (.6 + .4 * k)) for t in np.linspace(0, TAU, 60)]
        if k > 0: d.polygon(pts, fill=YELLOW + (int(255 * k),))
    k = (tt - T_PLANE - .9) / .35
    paste_scaled(img, L, W / 2, 760 - 60 * (1 - ease(k)), 1, a)

_sc = np.zeros((560, W, 4), np.uint8); _sc[:, :, :3] = (8, 10, 22)
_sc[:, :, 3] = (235 * np.clip(1.15 - np.linspace(0, 1, 560), 0, 1) ** 1.4).astype(np.uint8)[:, None]
SCRIM = Image.fromarray(_sc, "RGBA")
WORDS = [("أبوك",.08),("عمره",.44),("ما",.76),("قالك:",.88),
         ("أنا",1.76),("*فخور",2.0),("بيك.",2.32),
         ("قاعد",3.28),("في",3.56),("*البلكونة",3.64),("لوحده",4.24),
         ("كل",4.72),("ليلة…",5.0),("*ساكت.",5.68),
         ("فاكره",6.64),("*زعلان",6.92),("منك؟",7.2),
         ("ولا",8.0),("مش",8.16),("*شايفك؟",8.32),
         ("بص",9.16),("على",9.44),("*موبايله.",9.6),
         ("*الخلفية…",10.4),
         ("صورتك",11.52),("يوم",11.92),("*التخرج.",12.12),
         ("ورسالتك",13.04),("*الوحيدة",13.48),("اللي",13.88),("بعتهاله",14.0),
         ("السنة",14.453),("دي…",14.8),("*متثبتة",15.2),("فوق.",15.68),
         ("وفي",16.36),("رسالة",16.56),("مكتوبة",16.84),
         ("عمره",17.32),("ما",17.64),("*بعتها:",17.72),
         ("أنا",18.52),("*فخور",18.8),("بيك.",19.28),
         ("ابعته",20.08),("*لأخوك",20.36),("أو",20.68),("*أختك…",20.84),
         ("انتو",21.6),("الاتنين",21.787),("عارفين",22.08),("*قصدي.",22.4)]
GROUPS = [(0,4),(4,7),(7,11),(11,14),(14,17),(17,20),(20,23),(23,24),(24,27),(27,31),(31,35),(35,38),(38,41),(41,44),(44,48),(48,52)]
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
    beat = 0 if (tt < 6.85 or tt > 23.1) else 1 if tt < 9.45 else 2 if tt < 20.0 else 3
    d = ImageDraw.Draw(img)
    for j in range(4):
        cx, cy = 1000 - j * 58, 120
        on = j <= beat
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(YELLOW + (255,)) if on else (40, 46, 78, 255), outline=(90, 100, 150, 255), width=2)
        T(d, (cx, cy + 1), "١٢٣٤"[j], F_BEAT, (18, 20, 36) if on else MUTED, anchor="mm")

DAD = (520, 1300)
def frame(i):
    tt = i / FPS
    if tt < 6.85:
        img = cam(balcony(tt), 1.0 + .01 * tt, W / 2, H / 2).convert("RGBA")
        balcony_ui(img, tt)
    elif tt < 9.45:
        k = ease((tt - 6.85) / .6)
        img = cam(balcony(tt), lerp(1.07, 1.35, k), lerp(W / 2, DAD[0], k), lerp(H / 2, DAD[1] - 250, k)).convert("RGBA")
        balcony_ui(img, tt)
    elif tt < 9.8:
        k = ease((tt - 9.45) / .35)
        a = cam(balcony(tt), lerp(1.35, 3.2, k), lerp(DAD[0], 560, k), lerp(DAD[1] - 250, 1450, k), blur=8 * k)
        b = cam(phone(tt), lerp(1.8, 1.0, k), W / 2, H / 2 + 60, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 20.0:
        z = 1.0 + .005 * (tt - 9.8)
        if T_PROUD <= tt < T_PROUD + .4: z += .04 * math.sin(math.pi * (tt - T_PROUD) / .4)
        img = cam(phone(tt), z, W / 2, H / 2 + 60).convert("RGBA")
    elif tt < 20.35:
        k = ease((tt - 20.0) / .35)
        a = cam(phone(tt), lerp(1.05, 1.8, k), W / 2, H / 2 + 60, blur=8 * k)
        b = cam(balcony(tt), lerp(2.2, 1.0, k), lerp(560, W / 2, k), lerp(1450, H / 2, k), blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    else:
        img = balcony(tt)
        if T_PLANE <= tt < T_PLANE + 1.0:
            k = ease((tt - T_PLANE) / 1.0)
            px, py = lerp(540, 900, k), lerp(1900, 820, k) - 160 * math.sin(math.pi * k)
            d = ImageDraw.Draw(img)
            d.polygon([(px - 56, py - 16), (px + 42, py - 42), (px + 22, py - 6), (px + 36, py + 36)], fill=YELLOW)
        sib_card(img, tt)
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

# balcony: distant city bed, a far car horn, pops, chat sounds, swoosh, seen chime
city = np.convolve(np.random.default_rng(91).standard_normal(n), np.ones(500) / 500, mode="same"); mix += city * 6
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
def ding(tp, g=.2):
    for j, m in enumerate([88, 95]): add(piano(m, 1.0, 1.0), tp + j * .08, g)
hq = np.arange(int(.5 * SR)) / SR
add((np.sin(2 * np.pi * 420 * hq) + .6 * np.sin(2 * np.pi * 530 * hq)) * np.minimum(1, hq / .03) * np.exp(-hq * 3), 3.0, .03)
for w_, ts in WORDS:
    if w_.startswith("*"): pop(ts + VD, .12)
add(WH, 9.4, .5); add(WH, 19.95, .45); add(WH, T_SWIPE - .1, .35); add(WH, T_CHAT - .1, .3)
pop(T_EVERY, .16); pop(T_PIN, .2)
for j, m in enumerate([76, 81, 84]): add(piano(m, 1.8, 1.0), T_PROUD + j * .09, .12)
add(WH[::-1].copy(), T_PLANE, .7)
ding(T_SIB, .14)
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
