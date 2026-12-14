# [SHORT v2] Reel: "قاعد مستني صاحبك يسألك «مالك؟»… عشان تحكي؟" (setting: café table at the end of the night) — 1080x1920, 30fps, 10.6s
# head fake: it is not only you waiting to be asked; he is waiting for the same question. CTA = send it to him.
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



# ---------- world: café table at the end of the night, two friends, both on their phones ----------
FLOOR = 1600
TABLE_Y = 1290
BULB_GLOW = glow_img(90, 90, (255, 210, 130, 150), 30)
CUP_GLOW = glow_img(600, 300, (255, 214, 140, 60), 60)
F_BUB = font(54, b"Bold"); F_CHIP = font(48, b"Black"); F_IN = font(50, b"SemiBold")
L_X, R_X, HEAD_Y = 300, 780, 1040
T_SENT = 9.45 + 0.2          # paper plane lands
T_UP = T_SENT + .15           # friend looks up

def person(img, d, x, y, tt, face, col, look_up=0.0):
    lean = 3 * math.sin(tt * 1.7 + x)
    r = 60
    hx, hy = x + lean, y + 10 * (1 - look_up)
    d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=(18, 22, 44), outline=col, width=9)
    ey = lerp(18, -6, look_up)
    d.ellipse([hx + face * 26 - 8, hy + ey - 9, hx + face * 26 + 8, hy + ey + 9], fill=col)
    neck = (hx, hy + r); hip = (x, TABLE_Y + 40)
    d.line([neck, hip], fill=col, width=10)
    px, py = x + face * 120, TABLE_Y - 40 - 30 * look_up
    d.line([(hx, hy + r + 60), (px, py)], fill=col, width=10)
    d.line([hip, (x + face * 110, hip[1] + 10), (x + face * 120, FLOOR)], fill=col, width=10, joint="curve")
    g = PHONE_GLOW.copy().resize((260, 260)); g.putalpha(g.getchannel("A").point(lambda v: int(v * .8)))
    img.alpha_composite(g, (int(px - 130), int(py - 130))); d = ImageDraw.Draw(img)
    d.rounded_rectangle([px - 18, py - 30, px + 18, py + 30], 6, fill=(200, 220, 255), outline=col, width=3)
    return d

def cafe(tt):
    img = BASE.copy(); d = ImageDraw.Draw(img)
    stars(d, tt, .6)
    for row, (y0, sag) in enumerate(((520, 70), (640, 50))):
        pts = [(x, y0 + sag * math.sin(math.pi * x / W)) for x in range(-20, W + 40, 20)]
        d.line(pts, fill=(60, 64, 90), width=3)
        for k, x in enumerate(range(30, W, 90)):
            y = y0 + sag * math.sin(math.pi * x / W) + 14
            fl = .75 + .25 * math.sin(tt * 2 * math.pi / DUR * 3 + k * 1.7 + row)   # loop-safe flicker
            g = BULB_GLOW.copy(); g.putalpha(g.getchannel("A").point(lambda v: int(v * fl)))
            img.alpha_composite(g, (int(x - g.width / 2), int(y - g.height / 2)))
            d = ImageDraw.Draw(img); d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(255, 226, 160))
    d.rectangle([0, 760, W, FLOOR], fill=(16, 20, 40))
    d.rectangle([300, 800, 800, 1180], fill=(84, 62, 40)); d.rectangle([300, 800, 800, 816], fill=(40, 44, 70))
    d.line([550, 800, 550, 1180], fill=(40, 44, 70), width=10)
    for tx in (350, 600):
        d.rectangle([tx, 1100, tx + 140, 1112], fill=(46, 34, 26))
        for k in range(2):
            cy = 1100 - 12 - k * 46
            d.line([(tx + 20, cy), (tx + 120, cy)], fill=(46, 34, 26), width=8)
            d.line([(tx + 30, cy), (tx + 30, cy - 40)], fill=(46, 34, 26), width=6); d.line([(tx + 110, cy), (tx + 110, cy - 40)], fill=(46, 34, 26), width=6)
    d.rectangle([0, FLOOR, W, H], fill=(10, 11, 22))
    img.alpha_composite(CUP_GLOW, (W // 2 - CUP_GLOW.width // 2, TABLE_Y - 120 - CUP_GLOW.height // 2))
    d = ImageDraw.Draw(img)
    up = ease((tt - T_UP) / .35) * (1 - ease((tt - 10.05) / .35))
    d = person(img, d, L_X, HEAD_Y, tt, +1, WHITE)
    d = person(img, d, R_X, HEAD_Y + 10, tt, -1, (175, 182, 205), up)
    d.rectangle([150, TABLE_Y, 930, TABLE_Y + 26], fill=(70, 58, 52))
    d.rectangle([520, TABLE_Y + 26, 560, FLOOR], fill=(50, 42, 40))
    for cx in (480, 600):
        d.polygon([(cx - 30, TABLE_Y - 64), (cx + 30, TABLE_Y - 64), (cx + 23, TABLE_Y), (cx - 23, TABLE_Y)], fill=(220, 214, 200))
        d.rectangle([cx - 26, TABLE_Y - 60, cx + 26, TABLE_Y - 50], fill=(150, 80, 40))
    return img

BUB = None
def thought(s):
    im = Image.new("RGBA", (520, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 519, 120], 60, fill=(240, 240, 245, 245))
    T(d, (260, 58), s, F_BUB, (18, 20, 36), anchor="mm")
    d.ellipse([200, 132, 236, 168], fill=(240, 240, 245, 245)); d.ellipse([180, 176, 200, 196], fill=(240, 240, 245, 245))
    return im
TH = thought("لو سألني… هحكي")
TH_R = TH.transpose(Image.FLIP_LEFT_RIGHT)   # tail on the other side
TH_R = thought("لو سألني… هحكي"); _t = Image.new("RGBA", TH_R.size, (0, 0, 0, 0)); _t.alpha_composite(TH_R.crop((0, 0, 520, 125)), (0, 0))
_d = ImageDraw.Draw(_t); _d.ellipse([284, 132, 320, 168], fill=(240, 240, 245, 245)); _d.ellipse([320, 176, 340, 196], fill=(240, 240, 245, 245)); TH_R = _t

def to_screen(x, y, z, cx, cy):
    x0 = clamp(cx - W / z / 2, 0, W - W / z); y0 = clamp(cy - H / z / 2, 0, H - H / z)
    return (x - x0) * z, (y - y0) * z

def send_card(img, tt):
    a = clamp((tt - 7.6) / .3) * (1 - clamp((tt - T_SENT) / .2))
    if a <= 0: return
    L = Image.new("RGBA", (860, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([0, 0, 859, 149], 74, fill=(26, 32, 62, 245), outline=(90, 100, 150, 255), width=3)
    typed = "مالك؟"[:max(0, min(5, int((tt - 8.88) / .1)))] if tt > 8.88 else ""
    if typed: T(d, (780, 75), typed, F_IN, WHITE, anchor="rm")
    else: T(d, (780, 75), "اكتب رسالة…", F_IN, MUTED, anchor="rm")
    d.ellipse([22, 22, 128, 128], fill=YELLOW)
    d.polygon([(100, 75), (52, 50), (62, 75), (52, 100)], fill=(18, 20, 36))
    paste_scaled(img, L, W / 2, 1720, back((tt - 7.6) / .3) if tt < 7.9 else 1, a)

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
WORDS = [("قاعد",.08),("مستني",.52),("صاحبك",.92),("يسألك",1.28),("*«مالك؟»…",2.08),("عشان",3.04),("*تحكي؟",3.4),
         ("وهو",4.16),("قاعد",4.44),("*قدامك…",4.72),("مستني",5.84),("*نفس السؤال.",6.28),
         ("*ابعتله",7.44),("الريل",7.8),("ده…",8.08),("واسأله",8.68),("*إنت الأول.",9.013)]
GROUPS = [(0,4),(4,7),(7,10),(10,12),(12,15),(15,17)]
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
def words_caption(img, tt, y=270):
    for gi, (a, b) in enumerate(GROUPS):
        g0 = WORDS[a][1] + VD if gi else -1.0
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

def frame(i):
    tt = i / FPS
    w = cafe(tt)
    WZ, WCX, WCY = 1.25, W / 2, 1150
    if tt < 4.3:                                   # wide, slow push toward you
        k = ease(tt / 4.3)
        z, cx, cy = lerp(WZ, 1.6, k), lerp(WCX, L_X + 60, k), lerp(WCY, HEAD_Y + 60, k)
    elif tt < 6.55:                                # whip to the friend across the table
        k = ease((tt - 4.3) / .35)
        z, cx, cy = lerp(1.6, 1.75, k), lerp(L_X + 60, R_X - 60, k), HEAD_Y + 60
    elif tt < 7.5:                                 # pull out: both of you, same thought
        k = ease((tt - 6.55) / .5)
        z, cx, cy = lerp(1.75, WZ, k), lerp(R_X - 60, WCX, k), lerp(HEAD_Y + 60, WCY, k)
    else:
        z, cx, cy = WZ, WCX, WCY
    blur = 9 * math.sin(math.pi * clamp((tt - 4.3) / .35)) if 4.3 < tt < 4.65 else 0
    img = cam(w, z, cx, cy, blur).convert("RGBA")
    # thought bubbles
    fadeL = clamp((tt - 2.28) / .25) * (1 - clamp((tt - T_SENT) / .3))
    fadeR = clamp((tt - 6.1) / .25) * (1 - clamp((tt - T_UP) / .25))
    for (hx, th, fa, t0) in ((L_X + 24, TH, fadeL, 2.28), (R_X - 24, TH_R, fadeR, 6.1)):
        if fa > 0:
            sx, sy = to_screen(hx, HEAD_Y - 220, z, cx, cy)
            k = (tt - t0) / .3
            paste_scaled(img, th, sx, sy, (.7 + .4 * clamp((z - 1.25) / .5)) * (back(k) if k < 1 else 1), fa)
    if 6.9 < tt < T_SENT:                           # yellow link between the two identical thoughts
        a = clamp((tt - 6.9) / .3) * (1 - clamp((tt - (T_SENT - .3)) / .3))
        lx, ly = to_screen(L_X + 24, HEAD_Y - 230, z, cx, cy); rx, ry = to_screen(R_X - 24, HEAD_Y - 230, z, cx, cy); lx += 182; rx -= 182
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        od.line([lx + 10, ly, rx - 10, ry], fill=YELLOW + (int(255 * a),), width=8)
        mx = (lx + rx) / 2
        od.ellipse([mx - 40, ly - 40, mx + 40, ly + 40], fill=YELLOW + (int(255 * a),))
        for o in (-10, 10): od.line([mx - 18, ly + o, mx + 18, ly + o], fill=(18, 20, 36, int(255 * a)), width=6)
        img.alpha_composite(ov)
    send_card(img, tt)
    if T_SENT - .45 < tt < T_SENT:                  # paper plane: your phone -> his phone
        k = ease((tt - (T_SENT - .45)) / .45)
        ax, ay = to_screen(L_X + 120, TABLE_Y - 40, z, cx, cy); bx, by = to_screen(R_X - 120, TABLE_Y - 40, z, cx, cy)
        px, py = lerp(ax, bx, k), lerp(ay, by, k) - 160 * math.sin(math.pi * k)
        d = ImageDraw.Draw(img)
        d.polygon([(px + 34, py), (px - 26, py - 22), (px - 14, py), (px - 26, py + 22)], fill=YELLOW)
    if tt >= 10.05:                                 # rewind flicker into the loop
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

# café: low chatter bed, cup clink, notification pop on 'مالك', whoosh on the whip, send swoosh, message ding
bed = np.convolve(np.random.default_rng(31).standard_normal(n), np.ones(90) / 90, mode="same"); mix += bed * 2.2
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
def click(tp, g=.06):
    tq = np.arange(int(.025 * SR)) / SR; add(np.sin(2 * np.pi * 3200 * tq) * np.exp(-tq * 200), tp, g)
def clink(tp, g=.12):
    tq = np.arange(int(.4 * SR)) / SR; add((np.sin(2 * np.pi * 2900 * tq) + .6 * np.sin(2 * np.pi * 4100 * tq)) * np.exp(-tq * 12), tp, g)
clink(.6, .08)
for w_, ts in WORDS:
    if w_.startswith("*"): pop(ts + VD, .12)
add(WH, 4.25, .6); add(WH, 6.5, .4)
for k in range(5): click(8.9 + k * .1)
add(WH[::-1].copy(), T_SENT - .5, .7)
for j, m in enumerate([88, 95]): add(piano(m, 1.0, 1.0), T_SENT + .05 + j * .08, .15)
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
