# [STORY v2] Reel: "لما صاحبك يسألك «إنت كويس؟»… بتقول الحقيقة؟" (setting: night street walk) — 1080x1920, 30fps, 24.4s
# head fake: the viewer expects him to delete it like every time; he sends it, and the friend answers «وأنا كمان»
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 24.4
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



# ---------- world: night street, walking home under streetlights (loop-safe scroll) ----------
GROUND = 1500
LAMP_GAP = 520
WALK = 520 * 9 / DUR          # world scroll speed chosen so the street repeats exactly at DUR
PAR = .35
PERIOD_B = DUR * WALK * PAR   # building strip period -> seamless loop
rng2 = np.random.default_rng(12)
BLDGS = []
x = 0
while x < PERIOD_B - 200:
    w = rng2.uniform(180, 320); h = rng2.uniform(380, 760)
    wins = [(rng2.uniform(0, 1) < .35) for _ in range(40)]
    BLDGS.append((x, w, h, wins)); x += w + rng2.uniform(10, 40)
STEP_HZ = round(1.14 * DUR) / DUR

def walker(d, x, ground, tt, col=WHITE, r=58):
    """profile stick figure walking left->right, hands in pockets, head a bit down; feet planted on `ground`."""
    ph = tt * 2 * math.pi * STEP_HZ
    TH, SH, TORSO = 135, 135, 250
    legs = []
    for s in (1, -1):
        sp = math.sin(ph + (0 if s > 0 else math.pi))
        cp = math.cos(ph + (0 if s > 0 else math.pi))
        a = .38 * sp                                   # thigh swing (+ = forward)
        bend = .9 * max(0, cp) * (1 - abs(sp) * .4)     # knee bends while the leg swings forward
        knee = (TH * math.sin(a), TH * math.cos(a))
        b2 = a - bend
        foot = (knee[0] + SH * math.sin(b2), knee[1] + SH * math.cos(b2))
        legs.append((knee, foot, cp))
    low = max(f[1] for _, f, _ in legs)
    hip = (x - 10, ground - low)
    hy = hip[1]
    neck = (x - 2, hy - TORSO); head = (x + 6, neck[1] - r)
    d.ellipse([head[0] - r, head[1] - r, head[0] + r, head[1] + r], fill=(18, 22, 44), outline=col, width=9)
    d.ellipse([head[0] + 24 - 8, head[1] + 8 - 9, head[0] + 24 + 8, head[1] + 8 + 9], fill=col)
    d.line([neck, hip], fill=col, width=10)
    sh = (neck[0] - 2, neck[1] + 50)
    d.line([sh, (sh[0] + 22, sh[1] + 105), (hip[0] + 14, hy - 30)], fill=col, width=10, joint="curve")
    for knee, foot, cp in sorted(legs, key=lambda L: L[2]):     # back leg first, dimmer
        c2 = col if cp > 0 else tuple(int(v * .75) for v in col)
        K = (hip[0] + knee[0], hy + knee[1]); F = (hip[0] + foot[0], hy + foot[1])
        d.line([hip, K, F], fill=c2, width=10, joint="curve")
        d.line([F, (F[0] + 26, F[1])], fill=c2, width=10)

def friend_fig(d, x, y, a):
    col = tuple(int(c * a + 14 * (1 - a)) for c in (200, 206, 230))
    r = 50
    d.ellipse([x - r, y - r, x + r, y + r], fill=(18, 22, 44), outline=col, width=8)
    d.line([x, y + r, x, y + r + 230], fill=col, width=9)
    d.line([x, y + r + 50, x - 40, y + r + 130, x - 10, y + r + 150], fill=col, width=9, joint="curve")
    d.line([x, y + r + 230, x - 45, GROUND], fill=col, width=9); d.line([x, y + r + 230, x + 45, GROUND], fill=col, width=9)

def street(tt, friend=0.0):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, 0)
    img.alpha_composite(MOON_GLOW, (880 - MOON_GLOW.width // 2, 590 - MOON_GLOW.height // 2))
    d = ImageDraw.Draw(img); d.ellipse([845, 555, 915, 625], fill=(235, 232, 205))
    off = (tt * WALK * PAR) % PERIOD_B
    for rep in (0, 1):
        for (bx, bw, bh, wins) in BLDGS:
            X = bx - off + rep * PERIOD_B
            if X > W or X + bw < 0: continue
            d.rectangle([X, GROUND - 40 - bh, X + bw, GROUND - 40], fill=(17, 22, 46))
            k = 0
            for wy in range(int(GROUND - bh + 10), GROUND - 80, 70):
                for wx in range(int(X + 24), int(X + bw - 40), 62):
                    on = wins[k % 40]; k += 1
                    if on: d.rectangle([wx, wy, wx + 26, wy + 34], fill=(170, 138, 66))
    d.rectangle([0, GROUND, W, GROUND + 26], fill=(46, 54, 86))
    d.rectangle([0, GROUND + 26, W, H], fill=(12, 14, 28))
    for k in range(6):
        dx = (k * 260 - tt * WALK) % 1560 - 260
        d.rectangle([dx, GROUND + 180, dx + 120, GROUND + 192], fill=(60, 66, 96))
    fx = 470
    cones = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cd = ImageDraw.Draw(cones)
    lamps = []
    for k in range(-1, 4):
        lx = k * LAMP_GAP + 260 - (tt * WALK) % LAMP_GAP
        lamps.append(lx)
        cd.polygon([(lx + 60, 720), (lx - 150, GROUND + 20), (lx + 270, GROUND + 20)], fill=(245, 205, 120, 46))
        cd.ellipse([lx - 140, GROUND - 20, lx + 260, GROUND + 50], fill=(245, 205, 120, 55))
    img.alpha_composite(cones.filter(ImageFilter.GaussianBlur(22)))
    d = ImageDraw.Draw(img)
    for lx in lamps:
        d.line([lx, GROUND, lx, 700], fill=(70, 78, 110), width=12)
        d.line([lx, 704, lx + 60, 704], fill=(70, 78, 110), width=10)
        d.ellipse([lx + 40, 700, lx + 80, 730], fill=(255, 230, 160))
    near = min(lamps, key=lambda L: abs(L + 60 - fx))
    dist = fx - (near + 60)
    sl = clamp(abs(dist) / 260, .15, 1.6)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    sd.polygon([(fx - 20, GROUND + 6), (fx + 20, GROUND + 6), (fx + 20 + math.copysign(420 * sl, dist), GROUND + 34), (fx - 20 + math.copysign(420 * sl, dist), GROUND + 24)], fill=(0, 0, 0, 150))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    d = ImageDraw.Draw(img)
    if friend > 0:   # far down the street, under his own lamp, also on his phone
        fxx, fy = 900, GROUND - 330
        g2 = PHONE_GLOW.copy().resize((240, 240)); g2.putalpha(g2.getchannel("A").point(lambda v: int(v * friend)))
        img.alpha_composite(g2, (fxx - 40 - 120, fy + 150 - 120)); d = ImageDraw.Draw(img)
        friend_fig(d, fxx, fy, friend)
        d.rounded_rectangle([fxx - 52, fy + 120, fxx - 22, fy + 168], 6, fill=(int(215 * friend), int(232 * friend), int(255 * friend)))
    lit = clamp(1 - abs(dist) / 420, .35, 1)
    col = tuple(int(lerp(120, 245, lit)) for _ in range(3))
    walker(d, fx, GROUND + 4, tt, col)
    return img

# ---------- phone: chat with كريم ----------
PX, PY, PW, PH = 150, 500, 780, 1300
F_CB = font(46, b"SemiBold"); F_DR = font(48, b"SemiBold")
def chat_bubble(s, mine, glow=False):
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    bb = d0.textbbox((0, 0), s, font=F_CB, direction="rtl", language="ar")
    w, h = bb[2] - bb[0] + 64, 92
    im = Image.new("RGBA", (w + 20, h + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 10, 10 + w, 10 + h], 36, fill=(48, 70, 150, 255) if mine else (38, 46, 78, 255),
                        outline=YELLOW + (255,) if glow else None, width=4)
    d.text((10 + w - 32, 10 + h // 2), s, font=F_CB, fill=WHITE, direction="rtl", language="ar", anchor="rm")
    return im
B_Q1 = chat_bubble("إنت كويس؟", False); B_Q2 = chat_bubble("حاسك مش مظبوط الفترة دي", False)
B_ME = chat_bubble("وأنا كمان.", False, glow=True)
DRAFT = [("بصراحة أنا تعبان…", 8.1), ("ومش بنام…", 9.06), ("وحاسس إني لوحدي.", 10.5)]
DRAFT_L = [text_layer(s, F_DR, WHITE + (255,), False) for s, _ in DRAFT]
T_SEND = 16.05
def chat_screen(tt):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, .5)
    d.rounded_rectangle([PX - 8, PY - 8, PX + PW + 8, PY + PH + 8], 92, fill=(60, 80, 160, 90))
    d.rounded_rectangle([PX, PY, PX + PW, PY + PH], 84, fill=(12, 15, 30), outline=(90, 100, 150), width=6)
    sx, sy, sw, sh = PX + 22, PY + 22, PW - 44, PH - 44
    # header
    d.rounded_rectangle([sx, sy, sx + sw, sy + 150], 64, fill=(22, 27, 52))
    ax, ay = sx + sw - 90, sy + 80
    d.ellipse([ax - 42, ay - 42, ax + 42, ay + 42], fill=(70, 86, 160), outline=WHITE, width=4)
    T(d, (ax - 64, ay - 40), "كريم", F_NAME, WHITE, anchor="ra")
    T(d, (ax - 64, ay + 12), "متصل الآن", F_SMALL, (120, 220, 150), anchor="ra")
    # messages: friend bubbles on the left (RTL chat: theirs left, mine right)
    by = sy + 200
    img.alpha_composite(B_Q1, (sx + 20, by)); img.alpha_composite(B_Q2, (sx + 20, by + 110))
    d = ImageDraw.Draw(img)
    # draft text box grows line by line; after send it becomes a sent message on the right
    ks = ease((tt - T_SEND) / .35)
    lines = [L for L, (_, t0) in zip(DRAFT_L, DRAFT) if tt >= t0 + VD - .05]
    bx0, bx1 = sx + 20, sx + sw - 20
    box_h = 110 + 66 * max(0, len(lines) - 1)
    comp_y = sy + sh - 30 - box_h                    # compose box at the bottom
    sent_y = by + 250                                # where the sent message lands
    top = lerp(comp_y, sent_y, ks)
    left = lerp(bx0, bx0 + 110, ks)
    sel = clamp((tt - 12.5) / .3) * (1 - clamp((tt - 15.0) / .3))   # text selected, about to be deleted
    fill = (48, 70, 150, 255) if ks > .5 else (30, 36, 64, 255)
    d.rounded_rectangle([left, top, bx1, top + box_h], 40, fill=fill, outline=(RED + (255,)) if sel > .3 else (90, 100, 150, 255), width=4)
    for j, L in enumerate(lines):
        k = clamp((tt - DRAFT[j][1] - VD) / .2)
        if sel > 0:
            ImageDraw.Draw(img).rectangle([bx1 - 40 - L.width, top + 22 + 66 * j, bx1 - 36, top + 22 + 66 * j + L.height], fill=(235, 70, 70, int(110 * sel)))
        paste_scaled(img, L, bx1 - 40 - L.width / 2, top + 22 + 66 * j + L.height / 2, 1, k)
    d = ImageDraw.Draw(img)
    if ks < 1 and lines and int(tt * 2.5) % 2 == 0 and sel < .3:
        cx_ = bx1 - 46 - lines[-1].width; cy_ = top + 26 + 66 * (len(lines) - 1)
        d.line([cx_, cy_, cx_, cy_ + 50], fill=YELLOW, width=4)
    if ks > .9:   # ✓✓ seen
        tx = left + 40; ty = top + box_h - 40
        for o in (0, 18):
            d.line([tx + o, ty, tx + 10 + o, ty + 12, tx + 30 + o, ty - 12], fill=(120, 200, 255), width=5)
    # buttons under the compose box: delete (left) and send (right)
    if ks < 1:
        a = int(255 * (1 - ks))
        dx_, dy_ = sx + 120, sy + sh + 10 - 0
        sxb = sx + sw - 120
        d.rounded_rectangle([dx_ - 70, comp_y - 120, dx_ + 70, comp_y - 30], 40, fill=(40, 30, 44, a), outline=(RED + (a,)), width=4)
        T(d, (dx_, comp_y - 75), "مسح", F_SMALL, RED, anchor="mm")
        d.ellipse([sxb - 46, comp_y - 122, sxb + 46, comp_y - 30], fill=YELLOW + (a,))
        d.polygon([(sxb + 22, comp_y - 76), (sxb - 18, comp_y - 98), (sxb - 10, comp_y - 76), (sxb - 18, comp_y - 54)], fill=(18, 20, 36, a))
        # finger: hovers on delete, then goes to send
        fa = clamp((tt - 11.9) / .3) * (1 - clamp((tt - T_SEND - .1) / .25))
        if fa > 0:
            kf = ease((tt - 15.3) / .55)
            fxp = lerp(dx_, sxb, kf); fyp = comp_y - 76 + 10 * math.sin(tt * 3) * (1 - kf)
            press = 1 - .25 * math.sin(math.pi * clamp((tt - (T_SEND - .2)) / .2))
            fl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); fd = ImageDraw.Draw(fl)
            rr = 56 * press
            fd.ellipse([fxp - rr, fyp - rr, fxp + rr, fyp + rr], fill=(255, 255, 255, int(70 * fa)), outline=(255, 255, 255, int(200 * fa)), width=5)
            img.alpha_composite(fl); d = ImageDraw.Draw(img)
    # reply: typing dots then «وأنا كمان.»
    ry = sent_y + box_h + 40
    if 16.7 < tt < 17.95:
        d.rounded_rectangle([sx + 20, ry, sx + 200, ry + 80], 36, fill=(38, 46, 78))
        for j in range(3):
            o = 8 * math.sin(tt * 10 - j)
            d.ellipse([sx + 60 + j * 40 - 12, ry + 40 - 12 + o, sx + 60 + j * 40 + 12, ry + 40 + 12 + o], fill=(200, 206, 230))
    if tt >= 17.95:
        k = (tt - 17.95) / .3
        paste_scaled(img, B_ME, sx + 20 + B_ME.width / 2, ry + B_ME.height / 2, back(k) if k < 1 else 1, clamp(k * 3))
    return img

# ---------- notification banner ----------
def banner(img, tt, y=470):
    a = clamp((tt - 1.75) / .25) * (1 - clamp((tt - 4.2) / .25))
    if a <= 0: return
    L = Image.new("RGBA", (900, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([0, 0, 899, 149], 44, fill=(30, 36, 66, 240), outline=(90, 100, 150, 255), width=3)
    d.ellipse([800, 35, 870, 105], fill=(70, 86, 160), outline=WHITE, width=3)
    T(d, (775, 30), "كريم", F_NAME, WHITE, anchor="ra")
    T(d, (775, 88), "إنت كويس؟", F_SMALL, (220, 222, 235), anchor="ra")
    T(d, (40, 30), "الآن", F_SMALL, MUTED, anchor="la")
    k = (tt - 1.75) / .35
    paste_scaled(img, L, W / 2, y - 60 * (1 - ease(k)), 1, a)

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
WORDS = [("لما",.08),("صاحبك",.4),("*يسألك",.8),("*«إنت كويس؟»…",1.6),("بتقول",2.88),("*الحقيقة؟",3.2),
         ("إنت",4.32),("ماشي",4.56),("*لوحدك",4.8),("نص",5.24),("الليل،",5.44),("وكتبتله",6.08),("*كل حاجة:",6.72),
         ("إنك",7.6),("*تعبان…",7.92),("ومش",8.72),("*بتنام…",8.88),("وحاسس",9.96),("إنك",10.32),("*لوحدك.",10.56),
         ("وصباعك",11.64),("على",12.16),("*زرار المسح…",12.32),("زي",13.32),("كل",13.52),("مرة.",13.92),
         ("بس",14.64),("المرة",14.8),("دي…",15.2),("*بعتها.",15.72),("ورد",16.8),("عليك:",17.04),("*«وأنا كمان.»",17.787),
         ("ساعات",18.92),("كلنا",19.32),("مستنيين",19.64),("حد",20.08),("*يبدأ.",20.36),
         ("ابعت",21.2),("الريل",21.48),("ده",21.72),("*لصاحبك",21.84),("اللي",22.36),("دايمًا",22.6),("بيسأل.",23.0)]
GROUPS = [(0,3),(3,4),(4,6),(6,9),(9,11),(11,13),(13,15),(15,17),(17,20),(20,23),(23,26),(26,29),(29,30),(30,32),(32,33),(33,36),(36,38),(38,41),(41,45)]
GROUP_END = 24.0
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
    beat = 0 if (tt < 4.5 or tt > 23.9) else 1 if tt < 11.8 else 2 if tt < 16.9 else 3
    d = ImageDraw.Draw(img)
    for j in range(4):
        cx, cy = 1000 - j * 58, 120
        on = j <= beat
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(YELLOW + (255,)) if on else (40, 46, 78, 255), outline=(90, 100, 150, 255), width=2)
        T(d, (cx, cy + 1), "١٢٣٤"[j], F_BEAT, (18, 20, 36) if on else MUTED, anchor="mm")

HEADSPOT = (476, 1040)
def frame(i):
    tt = i / FPS
    fr = clamp((tt - 19.3) / .6) * (1 - clamp((tt - 22.6) / .8))
    if tt < 4.3:
        img = cam(street(tt), 1.0, W / 2, H / 2).convert("RGBA")
    elif tt < 4.8:
        k = ease((tt - 4.3) / .5)
        a = cam(street(tt), lerp(1.0, 2.8, k), lerp(W / 2, HEADSPOT[0], k), lerp(H / 2, HEADSPOT[1], k), blur=8 * k)
        b = cam(chat_screen(tt), lerp(1.9, 1.16, k), W / 2, H / 2 + 130, blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    elif tt < 19.0:
        z = 1.16 + .006 * (tt - 4.8)
        if 15.72 + VD <= tt < 16.3: z += .05 * math.sin(math.pi * (tt - 15.92) / .38)   # punch on 'بعتها'
        img = cam(chat_screen(tt), z, W / 2, H / 2 + 130).convert("RGBA")
        if 15.9 <= tt < 16.4:
            f = 1 - clamp((tt - 15.9) / .5)
            img.alpha_composite(Image.new("RGBA", (W, H), (245, 185, 66, int(70 * f))))
    elif tt < 19.6:
        k = ease((tt - 19.0) / .6)
        a = cam(chat_screen(tt), lerp(1.245, 1.9, k), W / 2, H / 2 + 130, blur=8 * k)
        b = cam(street(tt, fr), lerp(2.2, 1.0, k), lerp(700, W / 2, k), lerp(1300, H / 2, k), blur=8 * (1 - k))
        img = Image.blend(a, b, k).convert("RGBA")
    else:
        img = cam(street(tt, fr), 1.0, W / 2, H / 2).convert("RGBA")
    img.alpha_composite(SCRIM)
    banner(img, tt)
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

# street: footsteps, distant traffic, notification ding, typing, send swoosh, reply ding
traffic = np.convolve(np.random.default_rng(41).standard_normal(n), np.ones(400) / 400, mode="same"); mix += traffic * 5
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
def ding(tp, g=.2):
    for j, m in enumerate([88, 95]): add(piano(m, 1.0, 1.0), tp + j * .08, g)
def click(tp, g=.06):
    tq = np.arange(int(.025 * SR)) / SR; add(np.sin(2 * np.pi * 3200 * tq) * np.exp(-tq * 200), tp, g)
step_t = 0.0
while step_t < DUR:
    if step_t < 4.6 or step_t > 19.2: add(noise(.06, 70, False), step_t, .18)
    step_t += .5 / STEP_HZ
ding(1.75, .14)
for _, t0 in DRAFT:
    for k in range(9): click(t0 + VD + k * .07)
add(WH, 4.25, .5); add(WH, 18.95, .5)
add(WH[::-1].copy(), T_SEND - .3, .8)
ding(17.95, .16)
for w_, ts in WORDS:
    if w_.startswith("*"): pop(ts + VD, .12)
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
