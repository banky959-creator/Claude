# [STORY v2] Reel: "بتقلّب في الستوريز… وكله مبسوط إلا إنت؟" (setting: metro car at night) — 1080x1920, 30fps, 21.8s
# v2 format: wall-to-wall VO, word-by-word captions, head fake (the neighbour IS Ahmad from the beach story), seamless loop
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



# ---------- world: metro car at night, window with city lights streaking past ----------
END_T = 21.8
T_NB = 14.15   # 'بص جنبك' -> neighbour revealed
WX0, WY0, WX1, WY1 = 70, 520, 1010, 1130      # window
rng2 = np.random.default_rng(21)
STREAKS = [(rng2.uniform(0, 3000), rng2.uniform(WY0 + 20, WY1 - 20), rng2.uniform(80, 340), rng2.uniform(2, 7),
            [(245, 185, 66), (255, 240, 210), (150, 190, 255), (235, 120, 90)][rng2.integers(0, 4)], rng2.uniform(.6, 1.4)) for _ in range(46)]
BLDG = [(rng2.uniform(0, 2400), rng2.uniform(120, 420), rng2.uniform(90, 220)) for _ in range(16)]
SPEED = 1400  # px/s of outside world

def sway(tt): return 6 * math.sin(tt * 2.3) + 2 * math.sin(tt * 7.1)

def window_outside(img, tt):
    d = ImageDraw.Draw(img)
    d.rectangle([WX0, WY0, WX1, WY1], fill=(12, 17, 38))
    # far buildings (slow parallax)
    for (bx, bh, bw) in BLDG:
        x = WX1 - ((bx + tt * SPEED * .25) % 2400) + 300
        d.rectangle([x, WY1 - bh, x + bw, WY1], fill=(20, 26, 52))
        for wy in range(int(WY1 - bh + 20), WY1 - 20, 46):
            for wx in range(int(x + 16), int(x + bw - 16), 40):
                if (int(wx * 7 + wy * 3 + bx)) % 5 == 0: d.rectangle([wx, wy, wx + 14, wy + 18], fill=(170, 140, 70))
    # light streaks (fast)
    st = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
    for (sx, sy, ln, th, col, sp) in STREAKS:
        x = WX1 + 200 - ((sx + tt * SPEED * sp) % 3000)
        sd.line([x, sy, x + ln, sy], fill=col + (230,), width=int(th))
    img.alpha_composite(st.filter(ImageFilter.GaussianBlur(3)))
    img.alpha_composite(st)
    # tunnel pillars whipping past
    d = ImageDraw.Draw(img)
    for k in range(3):
        x = WX1 + 100 - ((k * 700 + tt * SPEED * 1.6) % 2100)
        d.rectangle([x, WY0, x + 46, WY1], fill=(8, 10, 22))

def stick(d, x, y, col, arms="phone", look_down=0.0, r=66):
    d.ellipse([x - r, y - r, x + r, y + r], fill=(18, 22, 44), outline=col, width=9)
    ey = 14 * look_down
    for ox in (-22, 22):
        d.ellipse([x + ox - 8, y - 8 + ey - 9, x + ox + 8, y - 8 + ey + 9], fill=col)
    neck = y + r
    d.line([x, neck, x, neck + 250], fill=col, width=10)
    if arms == "phone":   # both hands meeting at the phone in front of the chest
        d.line([x, neck + 60, x - 70, neck + 190], fill=col, width=10); d.line([x - 70, neck + 190, x - 10, neck + 215], fill=col, width=10)
        d.line([x, neck + 60, x + 70, neck + 190], fill=col, width=10); d.line([x + 70, neck + 190, x + 10, neck + 215], fill=col, width=10)
    # seated legs: thighs forward (toward viewer) then down
    d.line([x, neck + 250, x - 60, neck + 300], fill=col, width=10); d.line([x - 60, neck + 300, x - 70, neck + 470], fill=col, width=10)
    d.line([x, neck + 250, x + 60, neck + 300], fill=col, width=10); d.line([x + 60, neck + 300, x + 70, neck + 470], fill=col, width=10)

def standing(d, x, y, col, tt, r=60):
    d.ellipse([x - r, y - r, x + r, y + r], fill=(18, 22, 44), outline=col, width=8)
    for ox in (-20, 20):  # looking toward the seated figure (right)
        d.ellipse([x + ox + 14 - 7, y - 8 - 8, x + ox + 14 + 7, y - 8 + 8], fill=col)
    neck = y + r
    d.line([x, neck, x, neck + 300], fill=col, width=9)
    d.line([x, neck + 50, x + 20, y - 230], fill=col, width=9)           # arm up to the strap
    d.line([x, neck + 50, x + 90 + 15 * math.sin(tt * 6), neck + 150], fill=col, width=9)  # gesturing while talking
    d.line([x, neck + 300, x - 55, neck + 560], fill=col, width=9)
    d.line([x, neck + 300, x + 55, neck + 560], fill=col, width=9)

def metro(tt):
    sw = sway(tt)
    img = Image.new("RGBA", (W, H), (14, 17, 34, 255)); d = ImageDraw.Draw(img)
    window_outside(img, tt)
    d = ImageDraw.Draw(img)
    # reflection of the seated figure in the glass (faint)
    refl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); rd = ImageDraw.Draw(refl)
    rx, ry = 600 + sw * .6, 880
    rd.ellipse([rx - 60, ry - 60, rx + 60, ry + 60], outline=(200, 210, 240, 60), width=7)
    rd.line([rx, ry + 60, rx, ry + 260], fill=(200, 210, 240, 45), width=8)
    img.alpha_composite(refl.filter(ImageFilter.GaussianBlur(2)))
    d = ImageDraw.Draw(img)
    # window frame
    d.rounded_rectangle([WX0 - 18, WY0 - 18, WX1 + 18, WY1 + 18], 34, outline=(46, 54, 86), width=22)
    d.line([(WX0 + WX1) // 2, WY0, (WX0 + WX1) // 2, WY1], fill=(46, 54, 86), width=14)
    # ceiling rail + swaying straps
    d.rectangle([0, 0, W, 150], fill=(10, 12, 26))
    d.line([0, 470, W, 470], fill=(70, 78, 110), width=10)
    for sx in (140, 380, 620, 860):
        a = math.radians(8 * math.sin(tt * 2.3 + .4))
        ex, ey = sx + 90 * math.sin(a), 470 + 90 * math.cos(a)
        d.line([sx, 470, ex, ey], fill=(70, 78, 110), width=6)
        d.ellipse([ex - 22, ey - 4, ex + 22, ey + 40], outline=(90, 98, 130), width=6)
    # bench + floor
    d.rectangle([0, 1520, W, 1600], fill=(40, 48, 84))
    d.rectangle([0, 1600, W, 1700], fill=(24, 28, 50))
    d.rectangle([0, 1700, W, H], fill=(10, 11, 22))
    # neighbour standing at the left, talking
    standing(d, 170 + sw * .8, 760, (150, 158, 185), tt)
    # seated figure, phone, earphones
    x, y = 610 + sw, 1150
    stick(d, x, y, WHITE, look_down=1.0)
    px, py = x, y + 66 + 220
    gl = PHONE_GLOW.copy(); gl.putalpha(gl.getchannel("A").point(lambda v: int(v * .7)))
    img.alpha_composite(gl, (int(px - gl.width / 2), int(py - gl.height / 2)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([px - 40, py - 62, px + 40, py + 62], 12, fill=(20, 24, 40), outline=(200, 210, 240), width=4)
    d.rectangle([px - 30, py - 50, px + 30, py + 50], fill=(70, 100, 190))
    # earbud wires: from each ear down to the phone
    for side in (-1, 1):
        ex_, ey_ = x + side * 64, y + 10
        d.ellipse([ex_ - 13, ey_ - 13, ex_ + 13, ey_ + 13], fill=(245, 245, 250))
        d.line([(ex_, ey_ + 10), (ex_ + side * 12, y + 110), (x + side * 8, y + 170), (px, py + 62)], fill=(230, 230, 240), width=4, joint="curve")
    nb = clamp((tt - T_NB) / .4) * (1 - clamp((tt - 20.6) / .6))
    if nb > 0:   # the neighbour is on his phone too
        nx, ny = 170 + sw * .8 + 60, 1010
        g2 = PHONE_GLOW.copy(); g2 = g2.resize((g2.width // 2, g2.height // 2)); g2.putalpha(g2.getchannel("A").point(lambda v: int(v * nb)))
        img.alpha_composite(g2, (int(nx - g2.width / 2), int(ny - g2.height / 2))); d = ImageDraw.Draw(img)
        d.rounded_rectangle([nx - 16, ny - 26, nx + 16, ny + 26], 6, fill=(215, 232, 255), outline=(150, 158, 185), width=3)
        kc = clamp((tt - T_NB - .5) / .35) * (1 - clamp((tt - 17.4) / .4))
        if kc > 0:
            card = Image.new("RGBA", (250, 330), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
            scr = Image.new("RGBA", (230, 310), (0, 0, 0, 255)); story_content(scr, "beach", tt, 0, 0, 230, 310)
            m = Image.new("L", (230, 310), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, 229, 309], 24, fill=255)
            cd.rounded_rectangle([0, 0, 249, 329], 30, fill=(10, 12, 22), outline=(200, 210, 240), width=4)
            card.paste(scr, (10, 10), m); cd = ImageDraw.Draw(card)
            cd.ellipse([196, 24, 230, 58], fill=(70, 86, 160), outline=WHITE, width=3)
            T(cd, (188, 26), "أحمد", F_SMALL, WHITE, anchor="ra")
            paste_scaled(img, card, nx + 210, ny - 250, .6 + .4 * back(kc), kc)
            d = ImageDraw.Draw(img)
            d.line([nx + 20, ny - 30, nx + 110, ny - 110], fill=(200, 210, 240, int(160 * kc)), width=4)
    return img

def moon_icon(size=120):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, size, size], fill=YELLOW + (255,))
    d.ellipse([size * .32, -size * .08, size * 1.1, size * .8], fill=(0, 0, 0, 0))
    return im
MOON = moon_icon()
_sc = np.zeros((560, W, 4), np.uint8); _sc[:, :, :3] = (8, 10, 22)
_sc[:, :, 3] = (235 * np.clip(1.15 - np.linspace(0, 1, 560), 0, 1) ** 1.4).astype(np.uint8)[:, None]
SCRIM = Image.fromarray(_sc, "RGBA")

# ---------- phone: scrolling through everyone's happy stories ----------
STORIES = [("أحمد", "beach", 4.2), ("منى", "cake", 5.56), ("كريم", "gym", 6.76), ("قصتك", "mine", 8.0)]
STORY_END = 12.6
F_ST = font(64, b"Black"); F_ST2 = font(44, b"Bold")
PX, PY, PW, PH = 150, 520, 780, 1260
def story_content(img, kind, tt, x0, y0, w, h):
    d = ImageDraw.Draw(img)
    if kind == "beach":
        for j in range(20):
            c = tuple(int(lerp(a, b, j / 19)) for a, b in zip((250, 150, 90), (255, 214, 140)))
            d.rectangle([x0, y0 + j * h * .55 / 20, x0 + w, y0 + (j + 1) * h * .55 / 20 + 1], fill=c)
        d.ellipse([x0 + w / 2 - 90, y0 + h * .55 - 110, x0 + w / 2 + 90, y0 + h * .55 + 70], fill=(255, 240, 190))
        d.rectangle([x0, y0 + h * .55, x0 + w, y0 + h], fill=(40, 110, 170))
        for j in range(8):
            yy = y0 + h * .6 + j * 50
            d.line([(x0 + (k * 40 + tt * 80 + j * 30) % w, yy) for k in range(0, 1)] + [(x0 + (tt * 80 + j * 30) % w + 120, yy)], fill=(140, 200, 240), width=5)
        T(d, (x0 + w / 2, y0 + h - 200), "أحلى إجازة", F_ST, WHITE, anchor="mm")
    elif kind == "cake":
        d.rectangle([x0, y0, x0 + w, y0 + h], fill=(70, 30, 60))
        for k in range(30):
            cx = x0 + (k * 97) % w; cy = y0 + ((k * 211 + tt * 120) % h)
            d.rectangle([cx, cy, cx + 12, cy + 18], fill=[(245, 185, 66), (240, 120, 160), (120, 200, 240)][k % 3])
        cx, cy = x0 + w / 2, y0 + h * .62
        d.rounded_rectangle([cx - 200, cy - 60, cx + 200, cy + 120], 20, fill=(250, 220, 230)); d.rounded_rectangle([cx - 150, cy - 170, cx + 150, cy - 50], 20, fill=(255, 236, 240))
        for k in range(3):
            kx = cx - 80 + k * 80; d.rectangle([kx - 8, cy - 250, kx + 8, cy - 170], fill=(120, 200, 240))
            fl = 1 + .2 * math.sin(tt * 15 + k)
            d.ellipse([kx - 14, cy - 300 * 1 - 10 * fl, kx + 14, cy - 250], fill=(255, 200, 80))
        T(d, (x0 + w / 2, y0 + 230), "عيد ميلادي", F_ST, WHITE, anchor="mm")
    elif kind == "gym":
        d.rectangle([x0, y0, x0 + w, y0 + h], fill=(40, 44, 56))
        cx, cy = x0 + w / 2, y0 + h * .5 + 20 * math.sin(tt * 5)
        d.rectangle([cx - 200, cy - 12, cx + 200, cy + 12], fill=(190, 195, 210))
        for s in (-1, 1):
            d.rounded_rectangle([cx + s * 200 - 30, cy - 110, cx + s * 200 + 30, cy + 110], 12, fill=(30, 30, 36))
            d.rounded_rectangle([cx + s * 140 - 22, cy - 80, cx + s * 140 + 22, cy + 80], 10, fill=(30, 30, 36))
        T(d, (x0 + w / 2, y0 + 300), "اليوم ١٠٠", F_ST, WHITE, anchor="mm")
        T(d, (x0 + w / 2, y0 + 390), "ولا يوم فوّته", F_ST2, YELLOW, anchor="mm")
    else:   # his own story: coffee + sun, "يوم حلو"
        for j in range(20):
            c = tuple(int(lerp(a, b, j / 19)) for a, b in zip((255, 220, 150), (250, 170, 110)))
            d.rectangle([x0, y0 + j * h / 20, x0 + w, y0 + (j + 1) * h / 20 + 1], fill=c)
        sx_, sy_ = x0 + w - 170, y0 + 260
        d.ellipse([sx_ - 70, sy_ - 70, sx_ + 70, sy_ + 70], fill=(255, 245, 200))
        for k in range(10):
            a = k * math.pi / 5 + tt * .5
            d.line([sx_ + 95 * math.cos(a), sy_ + 95 * math.sin(a), sx_ + 130 * math.cos(a), sy_ + 130 * math.sin(a)], fill=(255, 245, 200), width=8)
        cx, cy = x0 + w / 2, y0 + h * .62
        d.polygon([(cx - 120, cy - 120), (cx + 120, cy - 120), (cx + 95, cy + 130), (cx - 95, cy + 130)], fill=(255, 255, 255))
        d.arc([cx + 80, cy - 70, cx + 180, cy + 50], 270, 90, fill=(255, 255, 255), width=18)
        d.rectangle([cx - 110, cy - 110, cx + 110, cy - 80], fill=(140, 90, 60))
        for k in range(3):
            sx2 = cx - 50 + 50 * k + 12 * math.sin(tt * 2 + k); sy2 = cy - 160 - ((tt * 50 + k * 40) % 120)
            d.ellipse([sx2 - 12, sy2 - 12, sx2 + 12, sy2 + 12], fill=(255, 255, 255, 120))
        T(d, (x0 + w / 2, y0 + h - 230), "يوم حلو", F_ST, (90, 50, 30), anchor="mm")

def story_screen(tt):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, .5)
    d.rounded_rectangle([PX - 8, PY - 8, PX + PW + 8, PY + PH + 8], 92, fill=(60, 80, 160, 90))
    d.rounded_rectangle([PX, PY, PX + PW, PY + PH], 84, fill=(10, 12, 22), outline=(90, 100, 150), width=6)
    sx, sy, sw, sh = PX + 22, PY + 22, PW - 44, PH - 44
    idx = 0
    for j, (_, _, t0) in enumerate(STORIES):
        if tt >= t0: idx = j
    name, kind, t0 = STORIES[idx]
    t1 = STORIES[idx + 1][2] if idx + 1 < len(STORIES) else STORY_END
    scr = Image.new("RGBA", (sw, sh), (0, 0, 0, 255))
    story_content(scr, kind, tt, 0, 0, sw, sh)
    m = Image.new("L", (sw, sh), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, sw - 1, sh - 1], 64, fill=255)
    k = ease((tt - t0) / .18) if idx > 0 else 1
    img.paste(scr, (int(sx + (1 - k) * 120), sy), m)
    d = ImageDraw.Draw(img)
    # progress bars, newest at the right side (RTL)
    n = len(STORIES); gap = 10; bw = (sw - 80 - gap * (n - 1)) / n
    for j in range(n):
        bx1 = sx + sw - 40 - j * (bw + gap); bx0 = bx1 - bw
        d.rounded_rectangle([bx0, sy + 70, bx1, sy + 78], 4, fill=(255, 255, 255, 90))
        f = 1 if j < idx else (clamp((tt - t0) / (t1 - t0)) if j == idx else 0)
        if f > 0: d.rounded_rectangle([bx1 - bw * f, sy + 70, bx1, sy + 78], 4, fill=WHITE)
    ax, ay = sx + sw - 80, sy + 140
    d.ellipse([ax - 38, ay - 38, ax + 38, ay + 38], fill=(70, 86, 160), outline=WHITE, width=4)
    T(d, (ax - 56, ay - 26), name, F_NAME, WHITE, anchor="ra")
    T(d, (ax - 56 - d.textlength(name, font=F_NAME, direction="rtl", language="ar") - 16, ay - 18), "منذ ٢ س" if kind != "mine" else "الآن", F_SMALL, (230, 230, 235), anchor="ra")
    if kind == "mine":   # views count at the bottom, like your own story
        T(d, (sx + 60, sy + sh - 80), "شافها ٣٤", F_SMALL, WHITE, anchor="la")
    return img

PHONE_SPOT = (610, 1150 + 66 + 220)
VD = 0.2   # VO starts 200ms in (mix delay)
# (word, start, end) from ElevenLabs alignment; groups of 2-4 words; '*' = key word in a yellow box
WORDS = [("بتقلّب",.08),("في",.6),("الستوريز…",.72),("وكله",2.0),("مبسوط",2.4),("إلا",2.88),("*إنت؟",3.08),
         ("*أحمد",4.0),("في",4.36),("الساحل.",4.48),("*منى",5.36),("بتحتفل.",5.6),("*كريم",6.56),("في",6.84),("الجيم.",6.96),
         ("*وإنت؟",7.8),("منزّل",8.68),("ستوري",9.04),("*«يوم حلو»…",9.6),("وإنت",10.68),("*مش مبسوط",10.96),("خالص.",11.44),
         ("فاكر",12.48),("إنك",12.72),("*لوحدك؟",12.96),("بص",13.92),("*جنبك.",14.16),("يمكن",14.96),("كلهم…",15.36),
         ("*زيك",16.2),("بالظبط.",16.48),("لو",17.44),("إنت",17.56),("كمان",17.84),("بتعمل",18.04),("كده،",18.44),
         ("اكتب",19.0),("*«أنا»…",19.4),("وهرد",20.053),("عليك.",20.52)]
GROUPS = [(0,3),(3,7),(7,10),(10,12),(12,15),(15,18),(18,19),(19,22),(22,25),(25,27),(27,29),(29,31),(31,34),(34,36),(36,38),(38,40)]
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
def words_caption(img, tt, y=270):
    for gi, (a, b) in enumerate(GROUPS):
        g0 = WORDS[a][1] + VD
        g1 = (WORDS[GROUPS[gi + 1][0]][1] + VD) if gi + 1 < len(GROUPS) else GROUP_END
        if not (g0 - .05 <= tt < g1): continue
        ws = WORDS[a:b]
        layers = [word_layer(w, 1) for w, _ in ws]
        gap = 24; tot = sum(L.width for L in layers) + gap * (len(layers) - 1)
        sc = min(1.0, 980 / tot)
        x = W / 2 + tot * sc / 2      # RTL: first word on the right
        fade = 1 - clamp((tt - (g1 - .08)) / .08) if gi + 1 == len(GROUPS) else 1
        for (w, ws_t), L in zip(ws, layers):
            cx = x - L.width * sc / 2
            ts = ws_t + VD
            if tt >= ts:
                k = (tt - ts) / .18
                paste_scaled(img, L, cx, y, sc * (back(k) if k < 1 else 1), clamp(k * 4) * fade)
            else:
                paste_scaled(img, word_layer(w, 0), cx, y, sc, .22 * fade)
            x -= L.width * sc + gap * sc
        return

F_BEAT = font(34, b"Bold")
def beat_dots(img, tt):
    beat = 0 if (tt < 4.2 or tt > 21.3) else 1 if tt < 12.6 else 2 if tt < 17.6 else 3
    d = ImageDraw.Draw(img)
    for j in range(4):
        cx, cy = 1000 - j * 58, 120
        on = j <= beat
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(YELLOW + (255,)) if on else (40, 46, 78, 255), outline=(90, 100, 150, 255), width=2)
        T(d, (cx, cy + 1), "١٢٣٤"[j], F_BEAT, (18, 20, 36) if on else MUTED, anchor="mm")

def tunnel(img, tt, t0, dur=1.0):
    k = (tt - t0) / dur
    if 0 < k < 1:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        x = lerp(W + 400, -600, k)
        od.polygon([(x, 0), (x + 380, 0), (x + 80, H), (x - 300, H)], fill=(255, 190, 110, 55))
        img.alpha_composite(ov.filter(ImageFilter.GaussianBlur(40)))

NB_SPOT = (330, 900)
def frame(i):
    tt = i / FPS
    if tt < 3.75:
        img = cam(metro(tt), 1.0 + .03 * tt, W / 2, H / 2 + 80).convert("RGBA")
    elif tt < 4.2:
        k = ease((tt - 3.75) / .45)
        a = cam(metro(tt), lerp(1.11, 3.4, k), lerp(W / 2, PHONE_SPOT[0], k), lerp(H / 2 + 80, PHONE_SPOT[1], k), blur=8 * k)
        b = cam(story_screen(max(tt, 4.2)), lerp(1.8, 1.0, k), W / 2, H / 2 + 100, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < STORY_END:
        img = cam(story_screen(tt), 1.0 + .01 * (tt - 4.2), W / 2, H / 2 + 100).convert("RGBA")
    elif tt < 13.1:
        k = ease((tt - STORY_END) / .5)
        a = cam(story_screen(tt), lerp(1.08, 1.8, k), W / 2, H / 2 + 100, blur=8 * k)
        b = cam(metro(tt), lerp(3.4, 1.15, k), lerp(PHONE_SPOT[0], W / 2, k), lerp(PHONE_SPOT[1], H / 2 + 80, k), blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    else:
        # wide -> push to the neighbour on 'بص' -> hold (tunnel light sweep) -> back to the exact opening frame for the loop
        kin = ease((tt - 14.05) / .55); kout = ease((tt - 17.5) / 1.2)
        k = kin * (1 - kout)
        z = lerp(lerp(1.15, 1.0, kout), 1.75 + .03 * (tt - 14.6), k)
        cx = lerp(W / 2, NB_SPOT[0], k); cy = lerp(H / 2 + 80, NB_SPOT[1], k)
        if tt > 18.7: z = lerp(1.0, 1.0, 1)   # settle on frame-0 framing
        img = cam(metro(tt), z, cx, cy).convert("RGBA")
        tunnel(img, tt, 15.4, 1.1); tunnel(img, tt, 19.2, 1.1)
    img.alpha_composite(SCRIM)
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


# metro: low rumble, rail clacks, brief chime of a neighbour talking (muffled)
rum = np.convolve(np.random.default_rng(41).standard_normal(n), np.ones(220) / 220, mode="same")
mix += rum * 6 * (.8 + .2 * np.sin(2 * np.pi * .7 * ta)) * np.clip((END_T + .2 - ta) / .4, 0, 1)
for k in range(18):
    tc = .35 + k * .68
    if tc < END_T: add(noise(.05, 60, False), tc, .35); add(noise(.05, 60, False), tc + .12, .25)
bed = np.convolve(np.random.default_rng(31).standard_normal(n), np.ones(60) / 60, mode="same"); mix += bed * .2
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
for _, _, t0 in STORIES[1:]:
    tq = np.arange(int(.05 * SR)) / SR; add(np.sin(2 * np.pi * 1800 * tq) * np.exp(-tq * 80), t0, .12)   # tap to next story
for w, ts in WORDS:
    if w.startswith("*"): pop(ts + VD, .13)
for tw in (3.7, 12.55, 14.0, 17.5): add(WH, tw, .55)
for j, m in enumerate([84, 88, 91, 96]): add(piano(m, 1.6, .10), 14.6 + j * .07)   # reveal sparkle
mix *= np.minimum(1, (DUR - ta) / .35) * np.minimum(1, ta / .05)
mix /= np.max(np.abs(mix)) + 1e-9
with wave.open(OUT + ".wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * .9 * 32767).astype(np.int16).tobytes())

p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-i", OUT + ".wav",
                      "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "19",
                      "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
for i in range(N): p.stdin.write(frame(i).tobytes())
p.stdin.close(); p.wait(); print("done", OUT)
