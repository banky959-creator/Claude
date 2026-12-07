# [STORY] Reel: "بتقول «تمام»… وإنت مش تمام؟" (setting: rooftop at night, laundry lines, water tank) — 1080x1920, 30fps, 14s, constant motion + music
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 14.0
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



# ---------- world: rooftop at night (with a far rooftop for the reveal) ----------
def stick(d, x, y, col, arms="phone", look_down=0.0, r=66, w=1.0):
    lw = max(3, int(9 * w)); r = r * w
    d.ellipse([x - r, y - r, x + r, y + r], fill=(18, 22, 44), outline=col, width=lw)
    ey = 14 * look_down * w
    for ox in (-22 * w, 22 * w):
        d.ellipse([x + ox - 8 * w, y - 8 * w + ey - 9 * w, x + ox + 8 * w, y - 8 * w + ey + 9 * w], fill=col)
    neck = y + r; L = lambda v: v * w
    d.line([x, neck, x, neck + L(250)], fill=col, width=lw)
    d.line([x, neck + L(60), x - L(70), neck + L(190)], fill=col, width=lw); d.line([x - L(70), neck + L(190), x - L(10), neck + L(215)], fill=col, width=lw)
    d.line([x, neck + L(60), x + L(70), neck + L(190)], fill=col, width=lw); d.line([x + L(70), neck + L(190), x + L(10), neck + L(215)], fill=col, width=lw)
    d.line([x, neck + L(250), x - L(60), neck + L(300)], fill=col, width=lw); d.line([x - L(60), neck + L(300), x - L(70), neck + L(470)], fill=col, width=lw)
    d.line([x, neck + L(250), x + L(60), neck + L(300)], fill=col, width=lw); d.line([x + L(60), neck + L(300), x + L(70), neck + L(470)], fill=col, width=lw)
    return (x, neck + L(205))

END_T = 12.0
PARAPET = 1450
SKY = np.random.default_rng(11)
SKYLINE = []
x = -300
while x < 2200:
    bw = SKY.uniform(110, 230); bh = SKY.uniform(260, 620)
    wins = [(SKY.uniform(.1, .9), SKY.uniform(.08, .92), SKY.uniform(0, 6.3), SKY.random() < .35) for _ in range(int(bw * bh / 9000))]
    SKYLINE.append((x, bw, bh, wins)); x += bw + SKY.uniform(4, 30)
SMALL_GLOW = glow_img(140, 140, (150, 190, 255, 120), 30)

def far_roof(img, d, ox, tt, lit):
    """the other rooftop: a smaller building to the right, a tiny figure on its edge with a phone glow."""
    bx = 1500 - ox
    d.rectangle([bx - 260, 1180, bx + 300, H], fill=(20, 25, 50))
    d.rectangle([bx - 270, 1168, bx + 310, 1184], fill=(30, 36, 66))
    d.rectangle([bx + 150, 1060, bx + 250, 1168], fill=(30, 36, 66)); d.ellipse([bx + 150, 1045, bx + 250, 1075], fill=(36, 42, 74))
    for k in range(3):
        for j in range(4):
            if (k + j) % 3: d.rectangle([bx - 220 + j * 120, 1260 + k * 120, bx - 170 + j * 120, 1320 + k * 120], fill=(70, 62, 40))
    fx, fy = bx - 40, 1168 - 158
    g = SMALL_GLOW.copy(); g.putalpha(g.getchannel("A").point(lambda v: int(v * lit)))
    img.alpha_composite(g, (int(fx - g.width / 2), int(fy + 100 - g.height / 2)))
    d = ImageDraw.Draw(img)
    stick(d, fx, fy + 2 * math.sin(tt * 1.3), (200, 205, 225), look_down=1.0, w=.5)
    d.rounded_rectangle([fx - 10, fy + 92, fx + 10, fy + 120], 4, fill=(215, 232, 255))
    return d

def shirt(d, x, y, sw, col, kind):
    if kind == 0:   # t-shirt
        d.polygon([(x - 40, y), (x + 40, y), (x + 60, y + 30), (x + 42, y + 42), (x + 34, y + 30), (x + 34, y + 110), (x - 34, y + 110), (x - 34, y + 30), (x - 42, y + 42), (x - 60, y + 30)], fill=col)
    else:           # towel
        d.rectangle([x - 45, y, x + 45, y + 140], fill=col); d.line([x - 45, y + 120, x + 45, y + 120], fill=(255, 255, 255, 60), width=4)

def rooftop(tt, ox=0.0, phone_lit=1.0, far_lit=0.0, notif=None):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, .9)
    img.alpha_composite(MOON_GLOW, (int(300 - ox * .45 - MOON_GLOW.width / 2), int(600 - MOON_GLOW.height / 2)))
    d = ImageDraw.Draw(img); d.ellipse([300 - ox * .45 - 46, 554, 300 - ox * .45 + 46, 646], fill=(235, 232, 210))
    # skyline (parallax), windows flicker on and off
    for (bx, bw, bh, wins) in SKYLINE:
        x0 = bx - ox * .45; top = 1250 - bh
        if x0 > W or x0 + bw < 0: continue
        d.rectangle([x0, top, x0 + bw, 1400], fill=(17, 22, 46))
        for (u, v, ph, warm) in wins:
            on = math.sin(tt * .7 + ph * 3) > -.2
            if on: d.rectangle([x0 + u * bw - 7, top + v * bh - 10, x0 + u * bw + 7, top + v * bh + 10], fill=(150, 120, 60) if warm else (60, 76, 120))
    d = far_roof(img, d, ox, tt, far_lit)
    # our roof
    ro = ox
    d.rectangle([-50 - ro, 1150, 1260 - ro, PARAPET], fill=(24, 30, 58))      # roof floor seen from the edge
    # water tank on a stand
    tx = 840 - ro
    for lx in (tx - 70, tx + 70): d.line([lx, 1160, lx, 960], fill=(60, 66, 100), width=10)
    d.rectangle([tx - 110, 760, tx + 110, 960], fill=(34, 40, 72)); d.ellipse([tx - 110, 730, tx + 110, 790], fill=(44, 50, 86))
    d.line([tx - 110, 860, tx + 110, 860], fill=(28, 34, 62), width=6)
    # laundry line sways in the wind
    wind = math.sin(tt * 1.6)
    p0, p1 = (40 - ro, 820), (700 - ro, 800)
    d.line([p0[0], 820, p0[0], 1160], fill=(60, 66, 100), width=8); d.line([p1[0], 800, p1[0], 1160], fill=(60, 66, 100), width=8)
    sag = lambda u: lerp(p0[1], p1[1], u) + 70 * math.sin(math.pi * u) + 10 * wind * math.sin(math.pi * u)
    d.line([(lerp(p0[0], p1[0], u / 20), sag(u / 20)) for u in range(21)], fill=(120, 126, 160), width=3)
    for k, (u, col, kind) in enumerate(((.18, (150, 70, 70), 0), (.42, (80, 120, 170), 1), (.66, (200, 190, 160), 0), (.86, (110, 140, 110), 1))):
        cx = lerp(p0[0], p1[0], u); cy = sag(u)
        L = Image.new("RGBA", (160, 200), (0, 0, 0, 0)); shirt(ImageDraw.Draw(L), 80, 10, 0, col, kind)
        L = L.rotate(9 * math.sin(tt * 1.6 + k * .9), Image.BILINEAR, center=(80, 10))
        img.alpha_composite(L, (int(cx - 80), int(cy - 10)))
    d = ImageDraw.Draw(img)
    # parapet
    d.rectangle([-50 - ro, PARAPET, 1260 - ro, H], fill=(14, 17, 34)); d.rectangle([-50 - ro, PARAPET - 18, 1260 - ro, PARAPET + 6], fill=(40, 46, 80))
    # our figure sitting on the parapet edge, legs hanging
    fx = 430 - ro; fy = PARAPET - 316 + 3 * math.sin(tt * 1.4)
    if phone_lit > 0:
        g = PHONE_GLOW.copy(); g.putalpha(g.getchannel("A").point(lambda v: int(v * phone_lit)))
        img.alpha_composite(g, (int(fx - g.width / 2), int(fy + 260 - g.height / 2))); d = ImageDraw.Draw(img)
    hx, hy = stick(d, fx, fy, WHITE, look_down=1.0)
    d.rounded_rectangle([hx - 22, hy - 30, hx + 22, hy + 30], 8, fill=(215, 232, 255) if phone_lit > .3 else (60, 70, 100), outline=WHITE, width=3)
    if notif is not None and notif > 0:
        k = back(notif / .3)
        paste_scaled(img, NOTIF, fx, fy - 200 - 8 * math.sin(tt * 4), k * .85, clamp(notif * 4))
    return img

def notif_img():
    im = Image.new("RGBA", (560, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 559, 149], 40, fill=(34, 42, 74, 245), outline=(110, 130, 220), width=3)
    d.ellipse([470, 35, 540, 105], fill=(70, 86, 160))
    T(d, (450, 38), "أحمد", F_NAME, WHITE, anchor="ra"); T(d, (450, 92), "عامل إيه؟ بقالك كتير", F_SMALL, MUTED, anchor="ra")
    return im
NOTIF = notif_img()

# ---------- phone screen ----------
DEL = ("بصراحة مش كويس خالص", 3.3, 4.5, 4.95, 5.55)
SEND = ("تمام الحمد لله وإنت؟", 5.85, 6.75, 7.1)
REPLY_T = 8.0
def typed_at(tt):
    s, a, b, c, e = DEL
    if a <= tt < e:
        n = len(s)
        if tt < b: return s[:int(n * (tt - a) / (b - a)) + 1], False
        if tt < c: return s, False
        return s[:max(0, n - int(n * (tt - c) / (e - c)))], True
    s, a, b, c = SEND
    if a <= tt < c:
        return s[:int(len(s) * clamp((tt - a) / (b - a))) + 1] if tt < b else s, False
    return "", False

def ticks(d, x, y, col):
    for o in (0, 16):
        d.line([(x + o, y), (x + o + 10, y + 12), (x + o + 30, y - 12)], fill=col, width=5)

PX, PY, PW, PH = 150, 560, 780, 1200
def phone_screen(tt):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, .5)
    s, deleting = typed_at(tt)
    ox = PX + (7 * math.sin(tt * 70) if deleting else 0)
    d.rounded_rectangle([ox - 8, PY - 8, ox + PW + 8, PY + PH + 8], 92, fill=(60, 80, 160, 90))
    d.rounded_rectangle([ox, PY, ox + PW, PY + PH], 84, fill=(10, 12, 22), outline=(90, 100, 150), width=6)
    sx, sy, sw, sh = ox + 22, PY + 22, PW - 44, PH - 44
    d.rounded_rectangle([sx, sy, sx + sw, sy + sh], 64, fill=(16, 22, 40))
    d.rounded_rectangle([sx + sw // 2 - 70, sy + 18, sx + sw // 2 + 70, sy + 50], 16, fill=(0, 0, 0))
    d.rectangle([sx, sy + 70, sx + sw, sy + 200], fill=(24, 32, 58))
    ax, ay = sx + sw - 90, sy + 135
    d.ellipse([ax - 45, ay - 45, ax + 45, ay + 45], fill=(70, 86, 160))
    d.ellipse([ax - 16, ay - 30, ax + 16, ay + 2], fill=(160, 175, 220))
    d.pieslice([ax - 34, ay + 2, ax + 34, ay + 60], 180, 360, fill=(160, 175, 220))
    T(d, (ax - 70, ay - 42), "أحمد", F_NAME, WHITE, anchor="ra")
    status = "بيكتب…" if SEND[3] + .35 < tt < REPLY_T else "متصل الآن"
    T(d, (ax - 70, ay + 10), status, F_SMALL, YELLOW if status != "متصل الآن" else MUTED, anchor="ra")
    def bub(y, txt, mine, k=1.0, tk=False):
        bb = d.textbbox((0, 0), txt, font=F_CHAT, direction="rtl", language="ar"); bw = bb[2] - bb[0] + 60 + (60 if tk else 0)
        x1, x0, col = (sx + sw - 40, sx + sw - 40 - bw, (48, 70, 150)) if mine else (sx + 40 + bw, sx + 40, (38, 46, 78))
        if k < 1:
            L = Image.new("RGBA", (bw + 20, 116), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
            dl.rounded_rectangle([10, 10, 10 + bw, 106], 34, fill=col + (255,)); T(dl, (bw - 20, 56), txt, F_CHAT, WHITE, anchor="rm")
            paste_scaled(img, L, (x0 + x1) / 2, y + 48, back(k), clamp(k * 3)); return
        d.rounded_rectangle([x0, y, x1, y + 96], 34, fill=col); T(d, (x1 - 30, y + 46), txt, F_CHAT, WHITE, anchor="rm")
        if tk: ticks(d, x0 + 22, y + 50, (120, 200, 255))
    bub(sy + 280, "عامل إيه؟ بقالك كتير", False)
    if tt >= SEND[3]:
        k = (tt - SEND[3]) / .3; bub(sy + 400, SEND[0], True, k, tk=True)
    if SEND[3] + .35 < tt < REPLY_T:   # typing dots
        for j in range(3):
            yy = sy + 560 - 10 * max(0, math.sin(tt * 9 - j * .8))
            d.ellipse([sx + 60 + j * 34 - 10, yy - 10, sx + 60 + j * 34 + 10, yy + 10], fill=MUTED)
    if tt >= REPLY_T:
        bub(sy + 520, "تمام الحمد لله", False, (tt - REPLY_T) / .3)
    iy = sy + sh - 160
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([sx + 30, iy, sx + sw - 140, iy + 110], 55, fill=(30, 38, 66),
                        outline=RED if deleting else ((110, 140, 255) if s else (60, 72, 120)), width=5)
    r = 50 * (1 + (0.08 * math.sin(tt * 12) if s and not deleting else 0)); bx, by = sx + sw - 70, iy + 55
    d.ellipse([bx - r, by - r, bx + r, by + r], fill=(70, 100, 220) if s else (40, 50, 90))
    d.polygon([(bx - 22, by), (bx + 18, by - 25), (bx + 18, by + 25)], fill=WHITE)
    right = sx + sw - 180
    if s:
        T(d, (right, iy + 55), s, F_CHAT, WHITE, anchor="rm")
        bb = d.textbbox((right, iy + 55), s, font=F_CHAT, direction="rtl", language="ar", anchor="rm"); cx = bb[0] - 8
    else:
        T(d, (right, iy + 55), "اكتب رسالة", F_CHAT, (90, 100, 140), anchor="rm"); cx = right + 8
    if (tt * 2.5) % 1 < .6: d.rectangle([cx - 3, iy + 25, cx + 2, iy + 85], fill=YELLOW)
    # the deleted truth floats up as a ghost
    if tt >= DEL[4]:
        k = (tt - DEL[4]) / 1.4
        if k < 1: paste_scaled(img, GHOST, sx + sw / 2 + 60 * math.sin(k * 3), iy - 40 - ease_out(k) * 700, 1 - .3 * k, (1 - k) * .9, rot=8 * math.sin(k * 4))
    return img
GHOST = tint_yellow(bubble_img(DEL[0], ghost=True))

FIG_PHONE = (430, PARAPET - 316 + 66 + 205)
def frame(i):
    tt = i / FPS
    if tt < 2.6:
        img = cam(rooftop(tt, notif=(tt - .9) if tt > .9 else None), 1.0 + .05 * tt, W / 2, H / 2 + 80)
        img = img.convert("RGBA"); img.alpha_composite(SCRIM)
        caption(img, tt, -1, "بتقول «تمام»…", "وإنت مش تمام؟", y=270, t2=-1)
    elif tt < 3.1:
        k = ease((tt - 2.6) / .5)
        a = cam(rooftop(tt, notif=tt - .9), lerp(1.13, 3.4, k), lerp(W / 2, FIG_PHONE[0], k), lerp(H / 2 + 80, FIG_PHONE[1], k), blur=8 * k)
        b = cam(phone_screen(tt), lerp(1.8, 1.0, k), W / 2, H / 2 + 100, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA"); img.alpha_composite(SCRIM)
        caption(img, tt, -1, "بتقول «تمام»…", "وإنت مش تمام؟", y=270, t2=-1, t_out=2.62)
    elif tt < 8.7:
        img = cam(phone_screen(tt), 1.0 + .012 * (tt - 3.1), W / 2, H / 2 + 100).convert("RGBA")
        caption(img, tt, 3.25, "كتبت الحقيقة…", "ومسحتها.", y=260, t2=5.0, t_out=6.9)
        caption(img, tt, 7.1, "", "وبعت «تمام».", y=260, t2=7.1, t_out=8.5)
    elif tt < 9.2:
        k = ease((tt - 8.7) / .5)
        a = cam(phone_screen(tt), lerp(1.0, 1.8, k), W / 2, H / 2 + 100, blur=8 * k)
        b = cam(rooftop(tt), lerp(3.4, 1.15, k), lerp(FIG_PHONE[0], W / 2, k), lerp(FIG_PHONE[1], H / 2 + 80, k), blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < END_T:
        pk = ease((tt - 9.2) / 1.1)
        img = cam(rooftop(tt, ox=760 * pk, phone_lit=1 - .5 * pk, far_lit=clamp((tt - 9.6) / .4)), lerp(1.15, 1.4, pk) + .02 * (tt - 9.2), lerp(W / 2, 700, pk), lerp(H / 2 + 80, 1050, pk))
        img = img.convert("RGBA")
        if tt > 10.3:   # his reply floats over the far figure
            k = (tt - 10.3) / .3
            paste_scaled(img, REPLY_B, 560, 720 - 8 * math.sin(tt * 3), back(k) * .9, clamp(k * 3))
        img.alpha_composite(SCRIM)
        caption(img, tt, 9.35, "وهو كمان قالك «تمام»…", "وهو قاعد لوحده زيك.", y=270, t2=10.75, t_out=11.8)
    else:
        k = ease((tt - END_T) / .35)
        img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt)
        yl = YEL_GLOW.copy(); yl.putalpha(yl.getchannel("A").point(lambda v: int(v * (.6 + .3 * math.sin(tt * 3)))))
        img.alpha_composite(yl, (W // 2 - yl.width // 2, 1150 - yl.height // 2))
        paste_scaled(img, MOON, W / 2, 1150 + 12 * math.sin(tt * 3), back((tt - END_T) / .4) * 1.3, k)
        caption(img, tt, END_T, "ابعتها لحد دايمًا بيقولك", "«تمام»… واسأله تاني.", y=700, t2=END_T + .2)
        paste_scaled(img, text_layer("the.unsaid.eg@", F_HANDLE, MUTED + (255,), False), W / 2, 1420, 1, ease((tt - END_T - .4) / .3))
    return img.convert("RGB")
REPLY_B = bubble_img("تمام الحمد لله", mine=True)

def moon_icon(size=120):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, size, size], fill=YELLOW + (255,))
    d.ellipse([size * .32, -size * .08, size * 1.1, size * .8], fill=(0, 0, 0, 0))
    return im
MOON = moon_icon()
_sc = np.zeros((560, W, 4), np.uint8); _sc[:, :, :3] = (8, 10, 22)
_sc[:, :, 3] = (235 * np.clip(1.15 - np.linspace(0, 1, 560), 0, 1) ** 1.4).astype(np.uint8)[:, None]
SCRIM = Image.fromarray(_sc, "RGBA")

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


# rooftop: wind bed, notification, typing clicks, delete buzz, send swoosh, reply ding
wind = np.convolve(np.random.default_rng(41).standard_normal(n), np.ones(160) / 160, mode="same")
mix += wind * 2.6 * (.7 + .3 * np.sin(ta * 1.6))
def ding(tp, f=1320, g=.12):
    tq = np.arange(int(.5 * SR)) / SR; add((np.sin(2 * np.pi * f * tq) + .5 * np.sin(2 * np.pi * f * 1.5 * tq)) * np.exp(-tq * 9), tp, g)
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
CLICK = noise(.03, 160) * .5
for (s, a_, b_) in ((DEL[0], DEL[1], DEL[2]), (SEND[0], SEND[1], SEND[2])):
    for j in range(len(s)): add(CLICK, a_ + (b_ - a_) * j / len(s), .5)
for j in range(len(DEL[0])): add(CLICK, DEL[3] + (DEL[4] - DEL[3]) * j / len(DEL[0]), .35)
tq = np.arange(int(.45 * SR)) / SR; add(np.sign(np.sin(2 * np.pi * 90 * tq)) * np.exp(-tq * 6) * .25, DEL[3])
ding(.9, 1320, .14); add(WH, SEND[3] - .1, .7); ding(REPLY_T, 990, .14); ding(10.3, 990, .1)
for tp in (3.25, 5.0, 7.1, 9.35, 10.75): pop(tp, .16)
for tp in (END_T, END_T + .2): pop(tp, .25)
add(WH, END_T - .15, .8)
for j, m in enumerate([84, 88, 91, 96]): add(piano(m, 1.6, .12), END_T + j * .07)
mix *= np.minimum(1, (DUR - ta) / 1.2)
mix /= np.max(np.abs(mix)) + 1e-9
with wave.open(OUT + ".wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * .9 * 32767).astype(np.int16).tobytes())

p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-i", OUT + ".wav",
                      "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "19",
                      "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
for i in range(N): p.stdin.write(frame(i).tobytes())
p.stdin.close(); p.wait(); print("done", OUT)
