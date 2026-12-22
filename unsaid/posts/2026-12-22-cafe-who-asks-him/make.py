# [SHORT v2] Reel: "صاحبك اللي دايمًا بيسأل عليك…" (setting: warm café at the end of the night, your friend across the table) — 1080x1920, 30fps, 13.5s
# share mechanic: sending the reel IS the question coming back to him («وإنت عامل إيه؟»). Warm palette on purpose (the dark navy reels stalled 17-21 Dec).
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 13.5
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


# ---------- world: warm café at the end of the night, your friend across the table ----------
TAU = 2 * math.pi
def lf(n): return TAU * n / DUR
WBG1, WBG2 = (34, 20, 24), (72, 42, 36)
_g = np.zeros((H, W, 3), np.uint8); _t = np.linspace(0, 1, H)[:, None]
for c in range(3): _g[:, :, c] = (WBG1[c] * (1 - _t) + WBG2[c] * _t).astype(np.uint8)
WBASE = Image.fromarray(_g).convert("RGBA")
FLOOR = 1620; TABLE_Y = 1300
BULB_GLOW = glow_img(110, 110, (255, 200, 120, 170), 34)
LAMP_GLOW = glow_img(900, 700, (255, 190, 110, 70), 120)
F_BUB = font(48, b"Bold"); F_ROW = font(44, b"Bold"); F_ROWS = font(36, b"SemiBold"); F_CS = font(38, b"SemiBold")
L_X, R_X, HEAD_Y = 290, 790, 1040
T_ASK = 1.12 + VD; T_CHECK = 2.4 + VD; T_REM = 3.92 + VD
T_HIM = 7.2 + VD; T_HOW = 7.76 + VD; T_WHEN = 9.2 + VD
T_PLANE = 10.08 + VD; T_BACK = 11.68 + VD; UI_OUT = 12.6

def person(img, d, x, y, tt, face, col, look_up=0.0, smile=0.0):
    lean = 3 * math.sin(lf(3) * tt + x)
    r = 60
    hx, hy = x + lean, y + 10 * (1 - look_up)
    d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=(40, 26, 30), outline=col, width=9)
    ey = lerp(18, -6, look_up)
    d.ellipse([hx + face * 26 - 8, hy + ey - 9, hx + face * 26 + 8, hy + ey + 9], fill=col)
    if smile > 0:
        d.arc([hx + face * 14 - 20, hy + 6, hx + face * 14 + 20, hy + 36], 20, 160, fill=col + (int(255 * smile),) if len(col) == 3 else col, width=5)
    neck = (hx, hy + r); hip = (x, TABLE_Y + 40)
    d.line([neck, hip], fill=col, width=10)
    px, py = x + face * 120, TABLE_Y - 40 - 30 * look_up
    d.line([(hx, hy + r + 60), (px, py)], fill=col, width=10)
    d.line([hip, (x + face * 110, hip[1] + 10), (x + face * 120, FLOOR)], fill=col, width=10, joint="curve")
    g = PHONE_GLOW.copy().resize((240, 240)); g.putalpha(g.getchannel("A").point(lambda v: int(v * .6)))
    img.alpha_composite(g, (int(px - 120), int(py - 120))); d = ImageDraw.Draw(img)
    d.rounded_rectangle([px - 18, py - 30, px + 18, py + 30], 6, fill=(220, 226, 255), outline=col, width=3)
    return d, (px, py)

def cafe(tt, up=0.0, smile=0.0):
    img = WBASE.copy(); d = ImageDraw.Draw(img)
    img.alpha_composite(LAMP_GLOW, (W // 2 - 450, 700 - 350)); d = ImageDraw.Draw(img)
    for row, (y0, sag) in enumerate(((560, 70), (680, 50))):
        pts = [(x, y0 + sag * math.sin(math.pi * x / W)) for x in range(-20, W + 40, 20)]
        d.line(pts, fill=(90, 64, 56), width=3)
        for k, x in enumerate(range(30, W, 90)):
            y = y0 + sag * math.sin(math.pi * x / W) + 14
            fl = .75 + .25 * math.sin(lf(3) * tt + k * 1.7 + row)
            g = BULB_GLOW.copy(); g.putalpha(g.getchannel("A").point(lambda v: int(v * fl)))
            img.alpha_composite(g, (int(x - g.width / 2), int(y - g.height / 2)))
            d = ImageDraw.Draw(img); d.ellipse([x - 10, y - 10, x + 10, y + 10], fill=(255, 226, 160))
    d.rectangle([0, 800, W, FLOOR], fill=(52, 34, 32))
    for x in range(0, W, 120): d.line([x, 800, x, FLOOR], fill=(60, 40, 38), width=3)         # wood panels
    d.rectangle([380, 860, 700, 1090], fill=(30, 20, 22), outline=(110, 80, 60), width=6)     # framed mirror
    d.rectangle([0, FLOOR, W, H], fill=(26, 16, 18))
    d, _ = person(img, d, L_X, HEAD_Y, tt, +1, WHITE)
    d, fp = person(img, d, R_X, HEAD_Y + 10, tt, -1, (240, 214, 180), up, smile)
    d.rectangle([150, TABLE_Y, 930, TABLE_Y + 26], fill=(120, 84, 60))
    d.rectangle([520, TABLE_Y + 26, 560, FLOOR], fill=(80, 56, 46))
    for k, cx in enumerate((470, 610)):                           # two tea glasses, steaming
        d.polygon([(cx - 28, TABLE_Y - 70), (cx + 28, TABLE_Y - 70), (cx + 22, TABLE_Y), (cx - 22, TABLE_Y)], fill=(200, 120, 70))
        d.rectangle([cx - 28, TABLE_Y - 74, cx + 28, TABLE_Y - 64], fill=(235, 230, 225))
        for q in range(2):
            ph = (tt / DUR * 8 + q / 2 + k * .3) % 1
            sx = cx - 6 + 10 * q + 6 * math.sin(ph * 6); sy = TABLE_Y - 90 - ph * 80
            d.ellipse([sx - 6, sy - 6, sx + 6, sy + 6], fill=(240, 230, 220, int(150 * (1 - ph))))
    return img, fp

def bubble(s, mine=False):
    L = text_layer(s, F_BUB, ((40, 24, 20) if mine else WHITE) + (255,), False)
    bb = Image.new("RGBA", (L.width + 50, L.height + 16), (0, 0, 0, 0))
    ImageDraw.Draw(bb).rounded_rectangle([0, 0, bb.width - 1, bb.height - 1], 40, fill=(YELLOW if mine else (96, 64, 60)) + (255,))
    bb.alpha_composite(L, (25, 8)); return bb
HIS = [(bubble("عامل إيه؟"), T_ASK), (bubble("طمني عليك"), T_CHECK), (bubble("بالتوفيق بكرة في المقابلة"), T_REM)]
def his_bubbles(img, tt):
    if tt >= 5.6: return
    y = 640
    for B, t0 in HIS:
        if tt < t0: break
        k = (tt - t0) / .3; a = 1 - clamp((tt - 5.35) / .25)
        paste_scaled(img, B, W - 60 - B.width / 2, y, back(k) if k < 1 else 1, a * clamp(k * 3))
        y += 112

# ---------- his phone: everything he receives is a request ----------
PX, PY, PW, PH = 150, 520, 780, 1260
ROWS = [("الشغل", "ممكن تخلّص ده النهارده؟", 6.2), ("أحمد", "فاضي؟ عايزك في خدمة", 6.45), ("الجروب", "حد معاه رقم السباك؟", 6.7), ("ماما", "هات عيش وإنت جاي", 6.95)]
def phone(tt):
    img, _ = cafe(tt)
    img = img.filter(ImageFilter.BoxBlur(14)); img.alpha_composite(Image.new("RGBA", (W, H), (20, 12, 14, 150))); d = ImageDraw.Draw(img)
    d.rounded_rectangle([PX - 8, PY - 8, PX + PW + 8, PY + PH + 8], 92, fill=(160, 110, 70, 90))
    d.rounded_rectangle([PX, PY, PX + PW, PY + PH], 84, fill=(22, 16, 20), outline=(150, 110, 90), width=6)
    sx, sy, sw = PX + 22, PY + 22, PW - 44
    T(d, (sx + sw - 50, sy + 30), "رسايله", font(66, b"Black"), WHITE, anchor="ra")
    y = sy + 170
    for nm, msg, t0 in ROWS:
        if tt < t0 - .2: break
        k = clamp((tt - (t0 - .2)) / .25)
        row = Image.new("RGBA", (sw - 60, 150), (0, 0, 0, 0)); rd = ImageDraw.Draw(row)
        rd.rounded_rectangle([0, 0, row.width - 1, 149], 30, fill=(40, 28, 30))
        rd.ellipse([row.width - 120, 25, row.width - 20, 125], fill=(96, 64, 60))
        T(rd, (row.width - 70, 75), nm[0], F_ROW, WHITE, anchor="mm")
        T(rd, (row.width - 145, 22), nm, F_ROW, WHITE, anchor="ra")
        T(rd, (row.width - 145, 84), msg, F_ROWS, (200, 180, 170), anchor="ra")
        paste_scaled(img, row, sx + sw / 2, y + 75 + 40 * (1 - ease(k)), 1, k)
        y += 170
    if tt >= T_HOW:                                              # stamp: none of them asked how he is
        k = (tt - T_HOW) / .35
        st = Image.new("RGBA", (620, 200), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([0, 0, 619, 199], 30, outline=(235, 80, 70, 255), width=10)
        T(sd, (310, 24), "ولا واحدة فيهم:", font(44, b"Bold"), (235, 80, 70), anchor="ma")
        T(sd, (310, 92), "«إنت عامل إيه؟»", font(60, b"Black"), (235, 80, 70), anchor="ma")
        paste_scaled(img, st, sx + sw / 2, sy + 980, (1.6 - .6 * ease(k)) if k < 1 else 1, clamp(k * 2.5), rot=-6)
    if tt >= T_WHEN:
        k = clamp((tt - T_WHEN) / .3)
        L = text_layer("آخر مرة: ؟", font(56, b"Black"), (200, 180, 170, 255), False)
        paste_scaled(img, L, sx + sw / 2, sy + 1150, 1, k)
    return img

_sc = np.zeros((560, W, 4), np.uint8); _sc[:, :, :3] = (22, 12, 14)
_sc[:, :, 3] = (235 * np.clip(1.15 - np.linspace(0, 1, 560), 0, 1) ** 1.4).astype(np.uint8)[:, None]
SCRIM = Image.fromarray(_sc, "RGBA")
WORDS = [("صاحبك",.16),("اللي",.56),("دايمًا",.76),("*بيسأل",1.12),("عليك…",1.6),
         ("*وبيطمن",2.4),("عليك…",3.04),
         ("وبيفتكر",3.92),("كل",4.56),("*حاجة.",4.96),
         ("آخر",5.84),("مرة",6.2),("حد",6.4),("سأله",6.72),("*هو:",7.2),
         ("إنت",7.76),("عامل",8.0),("*إيه؟",8.28),
         ("كانت",8.88),("*إمتى؟",9.2),
         ("*ابعتهوله…",10.08),
         ("وخلي",11.04),("السؤال",11.32),("*يجيله",11.68),("المرة",11.973),("دي.",12.4)]
GROUPS = [(0,5),(5,7),(7,10),(10,15),(15,18),(18,20),(20,21),(21,26)]
GROUP_END = 13.05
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


FZ = (790, 1150)
def frame(i):
    tt = i / FPS
    up = ease((tt - T_BACK) / .35) * (1 - ease((tt - UI_OUT) / .35))
    if tt < 5.6:
        k = ease((tt - 4.9) / .7)
        c, _ = cafe(tt)
        img = cam(c, lerp(1.0, 1.3, k), lerp(W / 2, FZ[0] - 60, k), lerp(H / 2, FZ[1], k)).convert("RGBA")
        his_bubbles(img, tt)
    elif tt < 5.95:
        k = ease((tt - 5.6) / .35)
        c, _ = cafe(tt)
        a = cam(c, lerp(1.3, 3.0, k), FZ[0] - 60 * (1 - k), FZ[1], blur=8 * k)
        b = cam(phone(tt), lerp(1.8, 1.0, k), W / 2, H / 2 + 60, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 9.9:
        img = cam(phone(tt), 1.0 + .012 * (tt - 5.95), W / 2, H / 2 + 60).convert("RGBA")
    elif tt < 10.25:
        k = ease((tt - 9.9) / .35)
        c, _ = cafe(tt)
        a = cam(phone(tt), lerp(1.05, 1.8, k), W / 2, H / 2 + 60, blur=8 * k)
        b = cam(c, lerp(2.2, 1.0, k), lerp(FZ[0], W / 2, k), lerp(FZ[1], H / 2, k), blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    else:
        img, fp = cafe(tt, up, up)
        d = ImageDraw.Draw(img)
        if T_PLANE <= tt < T_PLANE + 1.0:
            k = ease((tt - T_PLANE) / 1.0)
            px, py = lerp(L_X + 120, fp[0], k), lerp(TABLE_Y - 40, fp[1], k) - 260 * math.sin(math.pi * k)
            d.polygon([(px + 56, py - 16), (px - 42, py - 42), (px - 22, py - 6), (px - 36, py + 36)], fill=YELLOW)
        if tt >= T_BACK:
            k = (tt - T_BACK) / .3; a = 1 - clamp((tt - UI_OUT) / .3)
            B = bubble("وإنت عامل إيه؟", True)
            gl = YEL_GLOW.resize((560, 360)); gl.putalpha(gl.getchannel("A").point(lambda v: int(v * a * .8)))
            img.alpha_composite(gl, (R_X - 60 - 280, 860 - 180))
            paste_scaled(img, B, R_X - 60, 860, back(k) if k < 1 else 1, a * clamp(k * 3))
    if tt >= 12.95:
        k = math.sin(math.pi * clamp((tt - 12.95) / (DUR - 12.95)))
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

# café: room tone + cups clinking, message pops, swooshes, stamp thud, plane, warm chime
room = np.convolve(np.random.default_rng(101).standard_normal(n), np.ones(300) / 300, mode="same"); mix += room * 7
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
def ding(tp, g=.2):
    for j, m in enumerate([88, 95]): add(piano(m, 1.0, 1.0), tp + j * .08, g)
def clink(tp, g=.05):
    tq = np.arange(int(.4 * SR)) / SR; add((np.sin(2 * np.pi * 2600 * tq) + .5 * np.sin(2 * np.pi * 3900 * tq)) * np.exp(-tq * 18), tp, g)
clink(.9); clink(4.4, .04)
for w_, ts in WORDS:
    if w_.startswith("*"): pop(ts + VD, .12)
for _, t0 in HIS: ding(t0, .1)
add(WH, 5.55, .5); add(WH, 9.85, .45)
for _, _, t0 in ROWS: pop(t0, .08)
tq = np.arange(int(.3 * SR)) / SR; add(np.sin(2 * np.pi * 70 * tq) * np.exp(-tq * 14), T_HOW + .15, .5)
add(WH[::-1].copy(), T_PLANE, .7)
for j, m in enumerate([79, 84, 88]): add(piano(m, 1.6, 1.0), T_BACK + j * .08, .12)
add(WH[::-1].copy(), 12.9, .5)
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
