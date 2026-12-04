# [SHORT] Reel: "بتاخد الطريق الطويل للبيت… وإنت عارف الأقصر؟" (setting: street walk under streetlights) — 1080x1920, 30fps, 8s, constant motion + music
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 8.0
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



# ---------- world: night street, walking home under streetlights ----------
END_T = 6.35
GROUND = 1500
LAMP_GAP = 520
WALK = 190            # px/s the world scrolls past
rng2 = np.random.default_rng(12)
BLDGS = []
x = -200
while x < 4000:
    w = rng2.uniform(180, 320); h = rng2.uniform(380, 760)
    wins = [(rng2.uniform(0, 1) < .35) for _ in range(40)]
    BLDGS.append((x, w, h, wins)); x += w + rng2.uniform(10, 40)

def walker(d, x, ground, tt, col=WHITE, r=58):
    """profile stick figure walking left->right, hands in pockets, head a bit down; feet planted on `ground`."""
    ph = tt * 2 * math.pi * 1.14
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

def street(tt):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt)
    # moon
    img.alpha_composite(MOON_GLOW, (880 - MOON_GLOW.width // 2, 590 - MOON_GLOW.height // 2))
    d = ImageDraw.Draw(img); d.ellipse([845, 555, 915, 625], fill=(235, 232, 205))
    # buildings (slow parallax)
    off = tt * WALK * .35
    for (bx, bw, bh, wins) in BLDGS:
        X = bx - off
        if X > W or X + bw < 0: continue
        d.rectangle([X, GROUND - 40 - bh, X + bw, GROUND - 40], fill=(17, 22, 46))
        k = 0
        for wy in range(int(GROUND - bh + 10), GROUND - 80, 70):
            for wx in range(int(X + 24), int(X + bw - 40), 62):
                on = wins[k % 40]; k += 1
                if on: d.rectangle([wx, wy, wx + 26, wy + 34], fill=(170, 138, 66))
    # sidewalk + road
    d.rectangle([0, GROUND, W, GROUND + 26], fill=(46, 54, 86))
    d.rectangle([0, GROUND + 26, W, H], fill=(12, 14, 28))
    for k in range(8):
        dx = (k * 260 - tt * WALK * 1.0) % (W + 260) - 130
        d.rectangle([dx, GROUND + 180, dx + 120, GROUND + 192], fill=(60, 66, 96))
    # streetlights (move at walking speed), light cones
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
    # shadow: stretches as the nearest lamp gets further away
    near = min(lamps, key=lambda L: abs(L + 60 - fx))
    dist = fx - (near + 60)
    sl = clamp(abs(dist) / 260, .15, 1.6)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    sd.polygon([(fx - 20, GROUND + 6), (fx + 20, GROUND + 6), (fx + 20 + math.copysign(420 * sl, dist), GROUND + 34), (fx - 20 + math.copysign(420 * sl, dist), GROUND + 24)], fill=(0, 0, 0, 150))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    d = ImageDraw.Draw(img)
    lit = clamp(1 - abs(dist) / 420, .35, 1)
    col = tuple(int(lerp(120, 245, lit)) for _ in range(3))
    walker(d, fx, GROUND + 4, tt, col)
    return img

def maps_card(tt):
    """navigation app: fastest route greyed, the long one chosen."""
    cw, ch = 800, 470
    im = Image.new("RGBA", (cw + 40, ch + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([20, 20, 20 + cw, 20 + ch], 44, fill=(26, 32, 62, 245), outline=(80, 96, 160), width=3)
    # tiny map with two routes
    mx0, my0, mx1, my1 = 60, 60, cw - 20, 250
    d.rounded_rectangle([mx0, my0, mx1, my1], 26, fill=(20, 26, 50))
    for gx in range(mx0 + 40, mx1, 90): d.line([gx, my0 + 10, gx, my1 - 10], fill=(32, 40, 72), width=3)
    for gy in range(my0 + 40, my1, 60): d.line([mx0 + 10, gy, mx1 - 10, gy], fill=(32, 40, 72), width=3)
    A, B = (mx0 + 70, my1 - 50), (mx1 - 70, my0 + 50)
    d.line([A, (A[0] + 300, A[1]), (A[0] + 300, B[1]), B], fill=(90, 100, 140), width=8, joint="curve")   # short
    k = ease((tt - 4.15) / 1.1)
    pts = [A, (A[0], my0 + 30), (mx0 + 380, my0 + 30), (mx0 + 380, my1 - 20), (mx1 - 30, my1 - 20), (mx1 - 30, B[1]), B]
    seg = []
    L = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; tot = sum(L) * k; acc = 0
    seg.append(pts[0])
    for i, l in enumerate(L):
        if acc + l <= tot: seg.append(pts[i + 1]); acc += l
        else:
            f = (tot - acc) / l; seg.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f)); break
    if len(seg) > 1: d.line(seg, fill=YELLOW, width=10, joint="curve")
    d.ellipse([A[0] - 14, A[1] - 14, A[0] + 14, A[1] + 14], fill=WHITE)
    d.ellipse([B[0] - 16, B[1] - 16, B[0] + 16, B[1] + 16], fill=YELLOW)
    # two rows
    T(d, (cw - 20, 285), "أسرع طريق", F_SMALL, MUTED, anchor="ra"); d.text((60, 285), "6 min", font=F_SMALL, fill=MUTED, anchor="la")
    d.line([60, 315, cw - 20, 315], fill=(70, 80, 120), width=3)
    sel = clamp((tt - 4.7) / .3)
    d.rounded_rectangle([50, 350, cw - 10, 460], 26, fill=(int(lerp(36, 70, sel)), int(lerp(44, 56, sel)), int(lerp(80, 40, sel))), outline=YELLOW if sel > .5 else (70, 80, 120), width=4)
    T(d, (cw - 40, 380), "الطريق الطويل", F_NAME, WHITE, anchor="ra")
    d.text((80, 382), "25 min", font=F_NAME, fill=YELLOW, anchor="la")
    return im

def frame(i):
    tt = i / FPS
    if tt < END_T:
        img = street(tt)
        z = 1.0 + .04 * ease(tt / 6) + .06 * ease((tt - 3.9) / 2.3)
        img = cam(img, z, W / 2, H / 2 + 120)
        img = img.convert("RGBA"); img.alpha_composite(SCRIM)
        if tt > 4.0:
            k = (tt - 4.0) / .35
            paste_scaled(img, maps_card(tt), W / 2, 1110, back(k) if k < 1 else 1 + .01 * math.sin(tt * 4), clamp(k * 3) * (1 - ease((tt - 6.0) / .25)))
        caption(img, tt, -1, "بتاخد الطريق الطويل للبيت…", "وإنت عارف الأقصر؟", y=270, t2=-1, t_out=3.85)
        caption(img, tt, 4.05, "عشان محتاج", "شوية مع نفسك.", y=270, t2=4.85, t_out=6.15)
    else:
        k = ease((tt - END_T) / .35)
        img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt)
        yl = YEL_GLOW.copy(); yl.putalpha(yl.getchannel("A").point(lambda v: int(v * (.6 + .3 * math.sin(tt * 3)))))
        img.alpha_composite(yl, (W // 2 - yl.width // 2, 1150 - yl.height // 2))
        paste_scaled(img, LAMP_ICON, W / 2, 1150 + 12 * math.sin(tt * 3), back((tt - END_T) / .4), k)
        caption(img, tt, END_T, "طريقك الطويل كام دقيقة؟", "اكتبها في الكومنتات.", y=700, t2=END_T + .2)
        paste_scaled(img, text_layer("the.unsaid.eg@", F_HANDLE, MUTED + (255,), False), W / 2, 1420, 1, ease((tt - END_T - .4) / .3))
    return img.convert("RGB")

def lamp_icon(size=220):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = YELLOW + (255,)
    d.line([size * .4, size * .95, size * .4, size * .12], fill=c, width=16)
    d.line([size * .4, size * .14, size * .72, size * .14], fill=c, width=14)
    d.ellipse([size * .62, size * .14, size * .84, size * .32], fill=c)
    return im
LAMP_ICON = lamp_icon()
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


# street: soft footsteps, distant traffic hush, lamp buzz when passing under a light
bed = np.convolve(np.random.default_rng(31).standard_normal(n), np.ones(120) / 120, mode="same"); mix += bed * 1.2
for k in range(14):
    tf = .2 + k * .44
    if tf < END_T: add(noise(.07, 55, False), tf, .28)
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
pop(4.05, .18); pop(4.85, .18)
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
