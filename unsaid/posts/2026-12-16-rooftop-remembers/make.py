# [SHORT v2] Reel: "لو حد بعتلك الريل ده… يبقى فاكرك." (setting: Cairo rooftop at night, laundry line + water tank)  — 1080x1920, 30fps, 10.6s
# share mechanic: sending the reel IS the message («أنا هنا»). Head fake: the "someone" is on the next roof, also on his phone.
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 10.6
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


# ---------- world: Cairo rooftop at night (water tank, laundry line, the next roof over) ----------
ROOF = 1460; LEDGE = 1390
F_CARD = font(46, b"Bold"); F_CS = font(38, b"SemiBold"); F_LIST = font(72, b"Black"); F_LH = font(44, b"SemiBold")
rng3 = np.random.default_rng(33)
CITY = []
x = -30
while x < W + 30:
    w = rng3.uniform(80, 170); h = rng3.uniform(160, 420)
    CITY.append((x, w, h, [(rng3.uniform(0, 1) < .3) for _ in range(50)], rng3.uniform(0, 6.3))); x += w + rng3.uniform(2, 14)
SWAY = 2 * math.pi * 2 / DUR          # laundry sway: 2 full periods per loop
FRIEND_X, FRIEND_ROOF = 905, 1215
T_HERE = 7.24 + 0.2                    # 'إنه هنا' -> friend's phone lights up
T_PLANE = 8.08 + 0.2                   # 'ابعته' -> plane leaves

def seated(d, x, y, col, tt):
    br = 3 * math.sin(tt * 2 * math.pi / (DUR / 3))
    hip = (x, y); neck = (x + 30, y - 225 + br); r = 56
    hc = (neck[0] + 22, neck[1] - r + 10)
    knee = (x + 150, y + 8); foot = (x + 140, y + 150)
    d.line([hip, knee, foot], fill=col, width=10, joint="curve")
    d.line([hip, neck], fill=col, width=10)
    ph = (x + 175, y - 95)
    d.line([(neck[0] + 4, neck[1] + 50), (x + 110, y - 40), ph], fill=col, width=10, joint="curve")
    d.ellipse([hc[0] - r, hc[1] - r, hc[0] + r, hc[1] + r], fill=(18, 22, 44), outline=col, width=9)
    d.ellipse([hc[0] + 24 - 8, hc[1] + 22 - 9, hc[0] + 24 + 8, hc[1] + 22 + 9], fill=col)
    return ph

def roof(tt, here=0.0):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, .9)
    img.alpha_composite(MOON_GLOW, (230 - MOON_GLOW.width // 2, 640 - MOON_GLOW.height // 2))
    d = ImageDraw.Draw(img); d.ellipse([195, 605, 265, 675], fill=(235, 232, 205))
    base_y = 1240
    for (bx, bw, bh, wins, ph) in CITY:
        d.rectangle([bx, base_y - bh, bx + bw, base_y], fill=(20, 26, 52))
        k = 0
        for wy in range(int(base_y - bh + 14), base_y - 20, 44):
            for wx in range(int(bx + 12), int(bx + bw - 20), 34):
                if wins[k % 50]:
                    fl = .8 + .2 * math.sin(tt * 2 * math.pi / DUR * 2 + ph + k)
                    d.rectangle([wx, wy, wx + 14, wy + 20], fill=(int(170 * fl), int(138 * fl), int(66 * fl)))
                k += 1
    # the next roof over (right), lower and further
    d.rectangle([700, FRIEND_ROOF, W, ROOF + 40], fill=(26, 32, 60))
    d.rectangle([700, FRIEND_ROOF - 14, W, FRIEND_ROOF], fill=(40, 46, 80))
    fcol = tuple(int(lerp(a_, b_, here)) for a_, b_ in zip((70, 78, 110), (200, 206, 230)))
    if here > 0:
        g = PHONE_GLOW.copy().resize((260, 260)); g.putalpha(g.getchannel("A").point(lambda v: int(v * here)))
        img.alpha_composite(g, (FRIEND_X - 60 - 130, FRIEND_ROOF - 150 - 130)); d = ImageDraw.Draw(img)
    hx, hy, r = FRIEND_X, FRIEND_ROOF - 230, 36
    d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=(18, 22, 44), outline=fcol, width=6)
    d.ellipse([hx - 22, hy + 6, hx - 10, hy + 18], fill=fcol)
    d.line([hx, hy + r, hx, FRIEND_ROOF - 50], fill=fcol, width=7)
    d.line([hx, hy + r + 30, hx - 45, hy + r + 85, hx - 60, hy + r + 70], fill=fcol, width=7, joint="curve")
    d.line([hx, FRIEND_ROOF - 50, hx - 25, FRIEND_ROOF - 14], fill=fcol, width=7); d.line([hx, FRIEND_ROOF - 50, hx + 22, FRIEND_ROOF - 14], fill=fcol, width=7)
    pc = tuple(int(lerp(a_, b_, here)) for a_, b_ in zip((50, 56, 90), (215, 232, 255)))
    d.rounded_rectangle([hx - 72, hy + r + 50, hx - 52, hy + r + 82], 4, fill=pc)
    # our roof
    d.rectangle([0, ROOF, W, H], fill=(14, 16, 32))
    d.rectangle([0, LEDGE, 700, ROOF], fill=(44, 50, 84)); d.rectangle([0, LEDGE - 12, 700, LEDGE], fill=(58, 64, 100))
    # water tank on legs
    tc = (36, 42, 74)
    for lx in (70, 230): d.line([lx, ROOF - 200, lx - 10, LEDGE], fill=tc, width=12)
    d.rounded_rectangle([40, ROOF - 470, 260, ROOF - 200], 40, fill=tc)
    for yy in (ROOF - 400, ROOF - 300): d.line([48, yy, 252, yy], fill=(28, 32, 60), width=6)
    # satellite dish
    d.pieslice([560, 1140, 680, 1260], 120, 300, fill=(40, 46, 80)); d.line([620, 1200, 620, LEDGE], fill=(40, 46, 80), width=8)
    # laundry line across the frame with clothes swaying
    y0, y1 = 820, 850
    pts = [(xx, lerp(y0, y1, xx / W) + 40 * math.sin(math.pi * xx / W)) for xx in range(0, W + 1, 20)]
    d.line(pts, fill=(90, 96, 130), width=3)
    for k, (cx, cw, chh, col) in enumerate(((150, 110, 150, (120, 90, 140)), (330, 90, 120, (80, 110, 150)), (520, 130, 170, (150, 110, 80)), (760, 100, 130, (90, 130, 110)))):
        cy = lerp(y0, y1, cx / W) + 40 * math.sin(math.pi * cx / W)
        sw = 10 * math.sin(tt * SWAY + k * 1.3)
        d.polygon([(cx - cw / 2, cy), (cx + cw / 2, cy), (cx + cw / 2 + sw, cy + chh), (cx - cw / 2 + sw, cy + chh)], fill=col)
        d.line([cx - cw / 2 + 8, cy - 6, cx - cw / 2 + 8, cy + 10], fill=(200, 200, 210), width=5)
        d.line([cx + cw / 2 - 8, cy - 6, cx + cw / 2 - 8, cy + 10], fill=(200, 200, 210), width=5)
    # you, on the ledge, phone glowing
    g = PHONE_GLOW.copy().resize((320, 320)); img.alpha_composite(g, (420 + 175 - 160, LEDGE - 20 - 95 - 160)); d = ImageDraw.Draw(img)
    ph = seated(d, 420, LEDGE - 20, WHITE, tt)
    d.rounded_rectangle([ph[0] - 4, ph[1] - 34, ph[0] + 26, ph[1] + 20], 6, fill=(200, 220, 255), outline=WHITE, width=3)
    return img

# ---------- notification card (UI that builds) ----------
def card(img, tt):
    a = clamp((tt - .84) / .25) * (1 - clamp((tt - 3.2) / .2))
    if a <= 0: return
    L = Image.new("RGBA", (900, 160), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([0, 0, 899, 159], 46, fill=(30, 36, 66, 245), outline=(90, 100, 150, 255), width=3)
    d.ellipse([790, 40, 870, 120], fill=(70, 86, 160), outline=WHITE, width=3)
    T(d, (830, 80), "؟", F_CARD, WHITE, anchor="mm")
    T(d, (765, 32), "حد بيفكر فيك", F_CARD, WHITE, anchor="ra")
    T(d, (765, 94), "بعتلك ريل", F_CS, (220, 222, 235), anchor="ra")
    k = (tt - .84) / .35
    paste_scaled(img, L, W / 2, 1700 + 80 * (1 - ease(k)), 1, a)
    if tt > 2.48 + VD:                                     # 'فاكرك' -> heart pops on the card
        kh = (tt - 2.68) / .3
        hl = heart(90)
        paste_scaled(img, hl, W / 2 - 350, 1700, back(kh) if kh < 1 else 1, a * clamp(kh * 3))

def heart(s):
    im = Image.new("RGBA", (s * 4, s * 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im); S = s * 4
    pts = [(S / 2 + S * .028 * 16 * math.sin(t) ** 3, S * .45 - S * .028 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in np.linspace(0, 2 * math.pi, 80)]
    d.polygon(pts, fill=YELLOW)
    return im.resize((s, s), Image.LANCZOS)

# ---------- phone close-up: the shared reel + "مش مستني منك" list ----------
PX, PY, PW, PH = 150, 470, 780, 1330
LIST = [("رد طويل", 4.64), ("تفسير", 5.44)]
def phone(tt):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, .5)
    d.rounded_rectangle([PX - 8, PY - 8, PX + PW + 8, PY + PH + 8], 92, fill=(60, 80, 160, 90))
    d.rounded_rectangle([PX, PY, PX + PW, PY + PH], 84, fill=(12, 15, 30), outline=(90, 100, 150), width=6)
    sx, sy, sw = PX + 22, PY + 22, PW - 44
    d.rounded_rectangle([sx, sy, sx + sw, sy + 150], 64, fill=(22, 27, 52))
    ax, ay = sx + sw - 90, sy + 80
    d.ellipse([ax - 42, ay - 42, ax + 42, ay + 42], fill=(70, 86, 160), outline=WHITE, width=4)
    T(d, (ax, ay), "؟", F_CARD, WHITE, anchor="mm")
    T(d, (ax - 64, ay - 40), "حد بيفكر فيك", F_NAME, WHITE, anchor="ra")
    T(d, (ax - 64, ay + 12), "متصل الآن", F_SMALL, (120, 220, 150), anchor="ra")
    # shared reel bubble (theirs, left)
    rx, ry = sx + 30, sy + 200
    d.rounded_rectangle([rx, ry, rx + 330, ry + 470], 34, fill=(30, 36, 66), outline=(90, 100, 150), width=3)
    d.rounded_rectangle([rx + 16, ry + 16, rx + 314, ry + 380], 24, fill=(14, 18, 38))
    for (xx, yy, rr) in ((rx + 80, ry + 90, 3), (rx + 230, ry + 60, 2), (rx + 170, ry + 140, 3)): d.ellipse([xx - rr, yy - rr, xx + rr, yy + rr], fill=(200, 200, 220))
    d.ellipse([rx + 125, ry + 160, rx + 205, ry + 240], fill=(255, 255, 255, 60), outline=WHITE, width=4)
    d.polygon([(rx + 155, ry + 180), (rx + 155, ry + 220), (rx + 188, ry + 200)], fill=WHITE)
    T(d, (rx + 300, ry + 400), "the.unsaid.eg", F_CS, MUTED, anchor="ra")
    # list card (mine, right)
    cy0 = ry + 520
    d.rounded_rectangle([sx + 60, cy0, sx + sw - 20, cy0 + 330], 40, fill=(26, 32, 62), outline=(90, 100, 150), width=3)
    T(d, (sx + sw - 60, cy0 + 26), "مش مستني منك:", F_LH, MUTED, anchor="ra")
    y = cy0 + 110
    for s, t0 in LIST:
        ts = t0 + VD
        if tt < ts - .4: break
        k = clamp((tt - (ts - .4)) / .25)
        L = text_layer(s, F_LIST, WHITE + (255,), False)
        cx = sx + sw - 70 - L.width / 2
        paste_scaled(img, L, cx, y + 40, back(k) if k < 1 else 1, clamp(k * 3)); d = ImageDraw.Draw(img)
        ks = clamp((tt - ts) / .3)
        if ks > 0:
            x1 = sx + sw - 70; x0 = x1 - L.width * ks
            d.line([x1 + 8, y + 46, x0 - 8, y + 46], fill=RED, width=9)
        y += 110
    return img

_sc = np.zeros((560, W, 4), np.uint8); _sc[:, :, :3] = (8, 10, 22)
_sc[:, :, 3] = (235 * np.clip(1.15 - np.linspace(0, 1, 560), 0, 1) ** 1.4).astype(np.uint8)[:, None]
SCRIM = Image.fromarray(_sc, "RGBA")
WORDS = [("لو",.08),("حد",.32),("*بعتلك",.64),("الريل",1.08),("ده…",1.52),("يبقى",2.16),("*فاكرك.",2.48),
         ("مش",3.52),("مستني",3.68),("منك",4.12),("*رد طويل،",4.44),("ولا",5.2),("*تفسير…",5.44),
         ("بس",6.4),("عايزك",6.6),("تعرف",7.04),("إنه",7.24),("*هنا.",7.44),
         ("*ابعته",8.08),("لحد",8.44),("نفسك",8.72),("يعرف",9.08),("كده.",9.4)]
GROUPS = [(0,5),(5,7),(7,11),(11,13),(13,18),(18,20),(20,23)]
GROUP_END = 10.15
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

def frame(i):
    tt = i / FPS
    here = clamp((tt - T_HERE) / .3) * (1 - clamp((tt - 9.8) / .3))
    if tt < 3.5:
        k = ease((tt - 2.6) / .8)
        img = cam(roof(tt, here), lerp(1.0, 1.25, k), lerp(W / 2, 600, k), lerp(H / 2, 1250, k)).convert("RGBA")
    elif tt < 3.85:
        k = ease((tt - 3.5) / .35)
        a = cam(roof(tt, here), lerp(1.25, 3.0, k), lerp(600, 600, k), lerp(1250, 1270, k), blur=8 * k)
        b = cam(phone(tt), lerp(1.8, 1.0, k), W / 2, H / 2 + 60, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 6.4:
        img = cam(phone(tt), 1.0 + .015 * (tt - 3.85), W / 2, H / 2 + 60).convert("RGBA")
    elif tt < 6.75:
        k = ease((tt - 6.4) / .35)
        a = cam(phone(tt), lerp(1.04, 1.8, k), W / 2, H / 2 + 60, blur=8 * k)
        b = cam(roof(tt, here), lerp(2.0, 1.0, k), lerp(600, W / 2, k), lerp(1270, H / 2, k), blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    else:
        img = cam(roof(tt, here), 1.0, W / 2, H / 2).convert("RGBA")
    if 6.75 <= tt < 3.5 + 99:
        pass
    card(img, tt)
    if T_HERE <= tt < 8.2:                      # yellow ring around the friend
        k = (tt - T_HERE) / .4; a = 1 - clamp((tt - 7.9) / .3)
        d = ImageDraw.Draw(img); rr = 90 * (back(k) if k < 1 else 1)
        d.ellipse([FRIEND_X - 30 - rr, FRIEND_ROOF - 170 - rr, FRIEND_X - 30 + rr, FRIEND_ROOF - 170 + rr], outline=YELLOW + (int(255 * a),), width=7)
    if T_PLANE <= tt < T_PLANE + 1.3:           # paper plane: your phone -> out over the city
        k = ease((tt - T_PLANE) / 1.3)
        px, py = lerp(600, 1180, k), lerp(1270, 700, k) - 160 * math.sin(math.pi * k)
        d = ImageDraw.Draw(img)
        d.polygon([(px + 56, py - 16), (px - 42, py - 42), (px - 22, py - 6), (px - 36, py + 36)], fill=YELLOW)
    if tt >= 10.05:
        k = math.sin(math.pi * clamp((tt - 10.05) / .55))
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

# rooftop: wind bed, distant city, notification ding, card pop, strike-throughs, plane swoosh
wind = np.convolve(np.random.default_rng(51).standard_normal(n), np.ones(300) / 300, mode="same")
mix += wind * 6 * (1 + .3 * np.sin(2 * np.pi * ta / DUR * 2))
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
def ding(tp, g=.2):
    for j, m in enumerate([88, 95]): add(piano(m, 1.0, 1.0), tp + j * .08, g)
def scratch(tp, g=.12):
    s = noise(.25, 12); add(s, tp, g)
ding(.84, .14)
for w_, ts in WORDS:
    if w_.startswith("*"): pop(ts + VD, .12)
add(WH, 3.45, .55); add(WH, 6.35, .45)
for _, t0 in LIST: scratch(t0 + VD, .18)
for j, m in enumerate([79, 84]): add(piano(m, 1.4, 1.0), T_HERE + j * .07, .12)
add(WH[::-1].copy(), T_PLANE, .7)
add(WH[::-1].copy(), 10.0, .5)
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
