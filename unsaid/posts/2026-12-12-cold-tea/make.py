# [SHORT v2] Reel: "بتعمل شاي الساعة تلاتة الفجر… وتنساه لحد ما يبرد؟" (setting: kitchen at 3am) — 1080x1920, 30fps, 12.4s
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



# ---------- world: kitchen at 3am, tea going cold on the counter ----------
F_CLOCK = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 54)
F_CHIP = font(48, b"Black"); F_BUB = font(60, b"Bold")
WIN = (600, 470, 990, 900)
rng3 = np.random.default_rng(12)
CITY = [(WIN[0] + j * 42 + rng3.uniform(-8, 8), rng3.uniform(120, 300)) for j in range(10)]
CITY_LIT = [[(rng3.uniform(4, 30), rng3.uniform(10, 280), rng3.uniform(0, 6)) for _ in range(5)] for _ in CITY]
MUG = (890, 1255)
HEAD = (690, 975)

def hot(tt):
    if tt < 11.5: return 1 - ease((tt - 2.7) / 1.6) if tt < 10.3 else ease((tt - 10.3) / 1.0)
    return 1.0
def clock_min(tt):
    if tt < 2.7: return 0
    if tt < 4.4: return int(lerp(0, 47, ease((tt - 2.7) / 1.7)))
    if tt < 11.6: return 47 + int((tt - 4.4) / 1.4)
    return int(lerp(52, 0, ease((tt - 11.6) / .6)))   # rewind for the loop

def figure(d, tt, x, y, col=WHITE):
    b = 4 * math.sin(tt * 1.6)
    y = y + b; r = 66
    d.ellipse([x - r, y - r, x + r, y + r], fill=(18, 22, 44), outline=col, width=9)
    for ox in (-22, 22):
        d.ellipse([x + ox + 14 - 8, y + 6 - 9, x + ox + 14 + 8, y + 6 + 9], fill=col)   # looking down-right at the mug
    d.line([x, y + r, x, y + r + 330], fill=col, width=10)
    d.line([x, y + r + 70, x + 120, y + r + 200, x + 150, 1290 - y + y], fill=col, width=10, joint="curve")   # hand on the counter
    d.line([x, y + r + 70, x - 70, y + r + 250], fill=col, width=10)
    d.line([x, y + r + 330, x - 60, 1760], fill=col, width=10)
    d.line([x, y + r + 330, x + 60, 1760], fill=col, width=10)

def kitchen(tt):
    img = Image.new("RGBA", (W, H), (16, 19, 38, 255)); d = ImageDraw.Draw(img)
    # window: night sky, moon, city
    x0, y0, x1, y1 = WIN
    d.rectangle(WIN, fill=(12, 16, 40))
    for (sx, sy, r, ph, sp) in STARS[:30]:
        px, py = x0 + (sx % (x1 - x0)), y0 + (sy % (y1 - y0 - 150))
        v = int(120 + 120 * (.5 + .5 * math.sin(tt * 2 * sp + ph))); d.ellipse([px - r, py - r, px + r, py + r], fill=(v, v, v))
    mx, my = x0 + 270, y0 + 120
    img.alpha_composite(MOON_GLOW, (int(mx - 130), int(my - 130))); d = ImageDraw.Draw(img)
    d.ellipse([mx - 42, my - 42, mx + 42, my + 42], fill=(240, 236, 210))
    for (cx, ch), lit in zip(CITY, CITY_LIT):
        d.rectangle([cx, y1 - ch, cx + 38, y1], fill=(22, 26, 52))
        for (lx, ly, ph) in lit:
            if math.sin(tt * .7 + ph) > -.3 and ly < ch - 10:
                d.rectangle([cx + lx % 30, y1 - ch + ly, cx + lx % 30 + 6, y1 - ch + ly + 8], fill=(245, 185, 66))
    d.rectangle([x0 - 16, y0 - 16, x1 + 16, y1 + 16], outline=(52, 60, 96), width=18)
    d.line([(x0 + x1) // 2, y0, (x0 + x1) // 2, y1], fill=(52, 60, 96), width=12)
    # upper cabinets + hood
    d.rectangle([40, 420, 520, 760], fill=(26, 30, 56), outline=(44, 50, 84), width=6)
    d.line([280, 420, 280, 760], fill=(44, 50, 84), width=6)
    for hx in (250, 310): d.line([hx, 700, hx, 740], fill=(90, 98, 130), width=6)
    # counter + lower cabinets
    d.rectangle([0, 1290, W, 1330], fill=(58, 66, 104))
    d.rectangle([0, 1330, W, 1720], fill=(24, 28, 52))
    for cx in (270, 540, 810): d.line([cx, 1350, cx, 1700], fill=(36, 42, 72), width=6)
    d.rectangle([0, 1720, W, H], fill=(10, 11, 22))
    # stove + kettle with a small blue flame
    d.rectangle([70, 1270, 430, 1292], fill=(40, 46, 76))
    for k in range(7):
        fx = 200 + k * 12; fh = 16 + 8 * math.sin(tt * 18 + k * 1.7)
        d.polygon([(fx - 6, 1270), (fx + 6, 1270), (fx, 1270 - fh)], fill=(90, 150, 255))
    d.ellipse([150, 1120, 350, 1272], fill=(70, 78, 110), outline=(120, 128, 160), width=5)
    d.line([340, 1170, 410, 1130], fill=(120, 128, 160), width=12)
    d.arc([190, 1070, 310, 1150], 180, 360, fill=(120, 128, 160), width=8)
    if 10.1 < tt < 11.6:   # kettle boiling again
        a = 1 - abs((tt - 10.85) / .75)
        for k in range(4):
            sx_ = 410 + 30 * k + 10 * math.sin(tt * 6 + k); sy_ = 1120 - 40 * k - ((tt * 120) % 40)
            d.ellipse([sx_ - 18, sy_ - 18, sx_ + 18, sy_ + 18], outline=(220, 225, 240, int(150 * a)), width=4)
    # oven clock
    d.rounded_rectangle([150, 1380, 350, 1460], 12, fill=(8, 10, 20), outline=(44, 50, 84), width=4)
    T(d, (250, 1420), f"3:{clock_min(tt):02d}", F_CLOCK, (90, 230, 140), anchor="mm")
    # figure
    figure(d, tt, *HEAD)
    # mug + steam
    mx, my = MUG
    d.rounded_rectangle([mx - 50, my - 70, mx + 50, my + 35], 14, fill=(235, 235, 240))
    d.arc([mx + 30, my - 50, mx + 85, my + 10], 270, 90, fill=(235, 235, 240), width=12)
    h = hot(tt)
    if h > .02:
        st = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        for k in range(3):
            pts = [(mx - 26 + 26 * k + 14 * math.sin(tt * 2.2 + j * .55 + k), my - 85 - j * 14) for j in range(14)]
            sd.line(pts, fill=(230, 232, 245, int(170 * h)), width=7, joint="curve")
        img.alpha_composite(st.filter(ImageFilter.GaussianBlur(3)))
    return img

def temp_chip(img, tt, x, y, s=1.0):
    a = clamp((tt - 2.7) / .3) * (1 - clamp((tt - 5.85) / .2))
    if a <= 0: return
    h = hot(tt); deg = int(lerp(22, 80, h))
    col = tuple(int(lerp(c1, c2, h)) for c1, c2 in zip((120, 170, 240), (245, 140, 70)))
    L = Image.new("RGBA", (250, 96), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([0, 0, 249, 95], 48, fill=(14, 17, 34, 235), outline=col + (255,), width=4)
    d.ellipse([18, 24, 66, 72], fill=col)
    T(d, (160, 48), f"{deg}°", F_CHIP, WHITE, anchor="mm")
    paste_scaled(img, L, x, y, s * (back((tt - 2.7) / .3) if tt < 3.0 else 1), a)

def moon_icon(size=120):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, size, size], fill=YELLOW + (255,))
    d.ellipse([size * .32, -size * .08, size * 1.1, size * .8], fill=(0, 0, 0, 0))
    return im
MOON = moon_icon()
_sc = np.zeros((560, W, 4), np.uint8); _sc[:, :, :3] = (8, 10, 22)
_sc[:, :, 3] = (235 * np.clip(1.15 - np.linspace(0, 1, 560), 0, 1) ** 1.4).astype(np.uint8)[:, None]
SCRIM = Image.fromarray(_sc, "RGBA")
VD = 0.2
WORDS = [("بتعمل",.08),("*شاي",.56),("الساعة",.8),("*تلاتة",1.2),("الفجر…",1.56),
         ("وتنساه",2.4),("لحد",2.8),("ما",3.12),("*يبرد؟",3.24),
         ("فاكر",4.16),("إنك",4.48),("نسيت",4.64),("*الشاي؟",4.92),("*لأ…",5.76),
         ("إنت",6.44),("كنت",6.68),("*بتفكر",6.92),("في",7.36),("*نفس الحاجة",7.56),("للمرة",8.16),("*المية.",8.68),
         ("لو",9.48),("ده",9.64),("إنت،",9.76),("اكتب",10.44),("*«أنا».",11.04)]
GROUPS = [(0,3),(3,5),(5,9),(9,13),(13,14),(14,17),(17,19),(19,21),(21,24),(24,26)]
GROUP_END = 12.05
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
                paste_scaled(img, word_layer(w, 0), cx, y, sc, .42 * fade)
            x -= L.width * sc + gap * sc
        return

def thought_loop(img, tt, cx, cy, a):
    if a <= 0: return
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    rot = tt * 240
    R = 250
    od.arc([cx - R, cy - R, cx + R, cy + R], rot, rot + 300, fill=YELLOW + (int(230 * a),), width=12)
    ang = math.radians(rot + 300)
    hx, hy = cx + R * math.cos(ang), cy + R * math.sin(ang)
    tx, ty = -math.sin(ang), math.cos(ang)
    od.polygon([(hx + tx * 40, hy + ty * 40), (hx - ty * 26 - tx * 6, hy + tx * 26 - ty * 6), (hx + ty * 26 - tx * 6, hy - tx * 26 - ty * 6)], fill=YELLOW + (int(230 * a),))
    img.alpha_composite(ov)
    # thought bubble, the same sentence over and over
    n = 97 + min(3, int((tt - 6.2) / .85)) if tt < 8.88 else 100
    bub = Image.new("RGBA", (560, 150), (0, 0, 0, 0)); bd = ImageDraw.Draw(bub)
    bd.rounded_rectangle([0, 0, 559, 129], 60, fill=(240, 240, 245, 245))
    T(bd, (280, 62), "ليه قلت كده؟", F_BUB, (18, 20, 36), anchor="mm")
    pulse = 1 + .06 * max(0, math.sin((tt - 6.2) / .85 * math.pi * 2))
    paste_scaled(img, bub, cx, cy - R - 150, pulse, a)
    for k, (dx, dy, r) in enumerate([(-60, -R - 50, 22), (-40, -R + 0, 14)]):
        ImageDraw.Draw(img).ellipse([cx + dx - r, cy + dy - r, cx + dx + r, cy + dy + r], fill=(240, 240, 245, int(245 * a)))
    chip = Image.new("RGBA", (330, 100), (0, 0, 0, 0)); cd = ImageDraw.Draw(chip)
    hit = tt >= 8.88
    cd.rounded_rectangle([0, 0, 329, 99], 50, fill=(YELLOW + (255,)) if hit else (14, 17, 34, 235), outline=YELLOW + (255,), width=4)
    T(cd, (165, 50), f"المرة رقم {n}", F_CHIP, (18, 20, 36) if hit else WHITE, anchor="mm")
    k = (tt - 8.88) / .3
    paste_scaled(img, chip, cx, cy + R + 120, (back(k) if 0 < k < 1 else 1) * (1.12 if hit else 1), a)

def frame(i):
    tt = i / FPS
    w = kitchen(tt)
    if tt < 4.35:                                     # wide, slow push
        z, cx, cy = 1.0 + .02 * tt, W / 2, H / 2 + 60; blur = 0
    elif tt < 5.95:                                   # head fake: push into the mug
        k = ease((tt - 4.35) / .5)
        z, cx, cy = lerp(1.087, 2.4, k) + .08 * (tt - 4.35), lerp(W / 2, MUG[0] - 60, k), lerp(H / 2 + 60, MUG[1] - 120, k); blur = 0
    elif tt < 9.6:                                    # 'لأ…' whip to his head: the real reason
        k = ease((tt - 5.95) / .3)
        z = lerp(2.53, 2.0, k); cx = lerp(MUG[0] - 60, HEAD[0], k); cy = lerp(MUG[1] - 120, HEAD[1] - 120, k)
        blur = 10 * math.sin(math.pi * clamp((tt - 5.95) / .3))
    else:                                             # back to the opening frame, kettle on again, then rewind
        k = ease((tt - 9.6) / .7)
        z, cx, cy = lerp(2.0, 1.0, k), lerp(HEAD[0], W / 2, k), lerp(HEAD[1] - 120, H / 2 + 60, k); blur = 0
    img = cam(w, z, cx, cy, blur).convert("RGBA")
    if 5.95 <= tt < 9.9:                              # visual reset: the kitchen dims, only the thought stays lit
        a = clamp((tt - 5.95) / .3) * (1 - clamp((tt - 9.6) / .3))
        img.alpha_composite(Image.new("RGBA", (W, H), (10, 8, 28, int(150 * a))))
        hx = (HEAD[0] - clamp(cx - W / z / 2, 0, W - W / z)) * z; hy = (HEAD[1] - clamp(cy - H / z / 2, 0, H - H / z)) * z
        thought_loop(img, tt, hx, hy, a)
    if 2.7 <= tt < 6.1:
        mx = (MUG[0] - clamp(cx - W / z / 2, 0, W - W / z)) * z; my = (MUG[1] - clamp(cy - H / z / 2, 0, H - H / z)) * z
        temp_chip(img, tt, mx, my - 230 * min(z, 1.6), min(1.4, .8 + .3 * z))
    if 11.6 <= tt:                                    # rewind flicker into the loop
        k = math.sin(math.pi * clamp((tt - 11.6) / .6))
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

# kitchen: fridge hum, clock ticks during the time-lapse, kettle hiss, pops on key words, rewind sweep
hum = np.sin(2 * np.pi * 60 * ta) * .05 + np.sin(2 * np.pi * 120 * ta) * .025
mix += hum * 8
bed = np.convolve(np.random.default_rng(31).standard_normal(n), np.ones(60) / 60, mode="same"); mix += bed * .2
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
def tick():
    tq = np.arange(int(.03 * SR)) / SR; return np.sin(2 * np.pi * 2400 * tq) * np.exp(-tq * 150)
for k in range(14): add(tick(), 2.7 + k * .12, .12)
for k in range(4): add(tick(), 6.2 + k * .85, .18)
for w_, ts in WORDS:
    if w_.startswith("*"): pop(ts + VD, .13)
add(WH, 4.3, .5); add(WH, 5.9, .7); add(WH, 9.55, .5)
hs = noise(1.4, 1.5, True) * .3 * np.sin(np.linspace(0, np.pi, int(1.4 * SR))); add(hs, 10.2, .6)
rw = WH[::-1].copy(); add(rw, 11.6, .7)
for j, m in enumerate([84, 88, 91, 96]): add(piano(m, 1.4, .10), 8.88 + j * .06)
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
