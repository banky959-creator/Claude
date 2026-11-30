# Reel: "بتوصل تحت البيت… وبتفضل قاعد في العربية" (setting: car in the rain) — 1080x1920, 30fps, 20s, constant motion + music
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 17.0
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
        if L.width > 1000: L = L.resize((1000, int(L.height * 1000 / L.width)), Image.LANCZOS)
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

# ---------- world: car in the rain, parked under the building ----------
CYAN = (90, 210, 230)
rngr = np.random.default_rng(11)
DROPS = [(rngr.uniform(90, 990), rngr.uniform(520, 1130), rngr.uniform(5, 13), rngr.uniform(0, 17)) for _ in range(160)]  # x, y, r, appear time
STREAKS = [(rngr.uniform(100, 980), rngr.uniform(0, 1), rngr.uniform(60, 160), rngr.uniform(.4, 1)) for _ in range(40)]
WINDOWS = [(x, y) for y in range(620, 1000, 95) for x in range(250, 860, 110)]
HOME = (580, 810)  # the lit window of home
def windshield_mask():
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon([(70, 1150), (1010, 1150), (930, 520), (150, 520)], fill=255)
    return m
WS_MASK = windshield_mask()
BANNERS = [("ماما", "إنت فين؟", 0.35), ("الشغل", "محتاجين الملف بكرة بدري", 1.25), ("أحمد", "فاضي نتكلم؟", 2.15)]
F_BN = font(40, b"Bold"); F_BT = font(42, b"Regular")
def banner_img(name, msg):
    im = Image.new("RGBA", (860, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 859, 149], 40, fill=(30, 36, 60, 235), outline=(80, 95, 150, 255), width=2)
    d.rounded_rectangle([760, 35, 830, 105], 18, fill=(70, 100, 220, 255))
    d.text((735, 48), name, font=F_BN, fill=WHITE, direction="rtl", language="ar", anchor="rm")
    d.text((735, 104), msg, font=F_BT, fill=(200, 205, 225), direction="rtl", language="ar", anchor="rm")
    d.text((40, 48), "الآن", font=F_SMALL, fill=MUTED, direction="rtl", language="ar", anchor="lm")
    return im
BANNER_IMG = [banner_img(n, m) for n, m, _ in BANNERS]
MSG = "محتاج أتكلم"
MSG_CACHE = {}
def msg_img(k):
    if k not in MSG_CACHE: MSG_CACHE[k] = bubble_img(MSG[:k], mine=True)
    return MSG_CACHE[k]
END_BUBBLE = tint_yellow(bubble_img(MSG, ghost=True))
ENGINE_OFF = 4.1
WIPE_PERIOD = 1.5

def outside(tt, home_on):
    img = BASE.copy(); d = ImageDraw.Draw(img)
    # building facade
    d.rectangle([180, 560, 900, 1150], fill=(26, 30, 52))
    for j, (x, y) in enumerate(WINDOWS):
        lit = ((j * 37) % 7 == 0) and math.sin(tt * .7 + j) > -0.3
        col = (230, 180, 90) if lit else (40, 46, 74)
        d.rectangle([x, y, x + 60, y + 70], fill=col)
    if home_on > 0:
        c = tuple(int(lerp(40, v, home_on)) for v in (255, 200, 110))
        d.rectangle([HOME[0], HOME[1], HOME[0] + 60, HOME[1] + 70], fill=c)
        gl = glow_img(160, 160, (255, 200, 110, int(90 * home_on)), 30)
        img.alpha_composite(gl, (HOME[0] + 30 - gl.width // 2, HOME[1] + 35 - gl.height // 2))
        d = ImageDraw.Draw(img)
    # street lamp + wet road reflection
    d.line([960, 1150, 960, 640], fill=(60, 66, 96), width=10)
    d.ellipse([920, 610, 1000, 660], fill=(250, 220, 150))
    lamp = glow_img(300, 300, (250, 220, 150, 70), 50)
    img.alpha_composite(lamp, (960 - lamp.width // 2, 635 - lamp.height // 2))
    d = ImageDraw.Draw(img)
    for k in range(6):
        y = 1100 + k * 8
        d.line([900 - k * 6, y, 1020 + k * 6, y], fill=(120, 110, 80), width=2)
    # falling rain outside
    for k in range(70):
        x = (k * 97 + tt * 40) % W; y = (k * 211 + tt * 900) % 700 + 480
        d.line([x, y, x - 6, y + 28], fill=(110, 130, 170), width=2)
    return img

def car(tt):
    engine = tt < ENGINE_OFF
    home_on = 1.0 - ease((tt - 10.4) / .5)  # home light goes out
    view = outside(tt, home_on)
    # glass: drops accumulate once the wipers stop
    glass = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(glass)
    wipe_phase = (tt % WIPE_PERIOD) / WIPE_PERIOD if engine else None
    since_off = max(0.0, tt - ENGINE_OFF)
    for (x, y, r, t0) in DROPS:
        if engine:
            if t0 > 2.0: continue
        elif t0 > 2.0 + since_off * 2.2: continue
        g.ellipse([x - r, y - r * 1.2, x + r, y + r * 1.2], fill=(170, 190, 230, 70), outline=(210, 225, 255, 110))
    if not engine:
        for (x, ph, ln, sp) in STREAKS:
            y = 520 + ((ph + since_off * sp * .25) % 1) * 640
            g.line([x, y, x + 2, y + ln * min(1, since_off / 2)], fill=(190, 210, 245, 90), width=3)
    view.alpha_composite(glass)
    # wipers sweep while the engine is on
    if engine:
        ang = math.sin(math.pi * wipe_phase) * 95
        d = ImageDraw.Draw(view)
        for px in (300, 640):
            a = math.radians(180 - ang)
            d.line([px, 1150, px + 420 * math.cos(a), 1150 - 420 * math.sin(a)], fill=(95, 100, 130), width=14)
    # mask windshield into a dark cabin
    cabin = Image.new("RGBA", (W, H), (8, 10, 20, 255))
    cabin.paste(view, (0, 0), WS_MASK)
    d = ImageDraw.Draw(cabin)
    d.polygon([(70, 1150), (1010, 1150), (930, 520), (150, 520)], outline=(40, 46, 70), width=14)
    # dashboard
    d.rectangle([0, 1150, W, 1920], fill=(14, 16, 28))
    d.rounded_rectangle([40, 1130, 1040, 1220], 30, fill=(22, 26, 44))
    dash = 1.0 - ease((tt - ENGINE_OFF) / .6)
    cc = tuple(int(v * (.25 + .75 * dash)) for v in CYAN)
    colon = ":" if (tt % 1) < .6 else " "
    d.text((780, 1176), "11" + colon + "47", font=F_CLOCK, fill=cc, anchor="mm")
    # steering wheel and the driver from behind
    sway = 4 * math.sin(tt * 1.3)
    d.arc([180, 1250, 660, 1730], 200, 340, fill=(50, 56, 84), width=24)
    hx, hy = 420 + sway, 1430 + 5 * math.sin(tt * 2.2)
    d.arc([hx - 190, hy + 60, hx + 190, hy + 360], 200, 340, fill=WHITE, width=8)  # shoulders (stick style)
    d.line([hx, hy + 70, hx, hy + 95], fill=WHITE, width=8)
    d.ellipse([hx - 70, hy - 70, hx + 70, hy + 70], fill=(18, 22, 44), outline=WHITE, width=9)  # head from behind
    d.arc([hx - 70, hy - 70, hx + 70, hy + 70], 200, 340, fill=(60, 66, 100), width=14)  # hair line
    # phone glow on the lap: on with notifications, face-down at 5.9, on again at 12.2
    on = (1 - ease((tt - 5.9) / .3)) if tt < 9 else ease((tt - 12.2) / .3)
    if on > 0:
        gl = PHONE_GLOW.copy(); gl.putalpha(gl.getchannel("A").point(lambda v: int(v * on)))
        cabin.alpha_composite(gl, (700 - gl.width // 2, 1500 - gl.height // 2))
        d = ImageDraw.Draw(cabin)
        d.rounded_rectangle([650, 1420, 750, 1600], 16, fill=tuple(int(v * on) for v in (215, 232, 255)), outline=WHITE, width=3)
    elif 5.9 <= tt < 12.2:
        d.rounded_rectangle([650, 1420, 750, 1600], 16, fill=(30, 32, 44), outline=(60, 64, 90), width=3)
    return cabin, on

def frame(i):
    tt = i / FPS
    if tt < 14.0:
        img, on = car(tt)
        # notification banners pile up, then slide away when the phone goes face down
        gone = ease((tt - 5.9) / .4)
        for j, (n, m, t0) in enumerate(BANNERS):
            if tt < t0: continue
            k = (tt - t0) / .35
            rank = sum(1 for _, _, t1 in BANNERS[j + 1:] if tt >= t1)
            y = 640 + rank * 170 - 60 * (1 - ease_out(k)) - 500 * gone
            paste_scaled(img, BANNER_IMG[j], W / 2, y, 1, clamp(k * 3) * (1 - gone))
        # the message he finally types
        if tt >= 12.3:
            n = min(len(MSG), 1 + int((tt - 12.3) / 1.0 * len(MSG)))
            paste_scaled(img, msg_img(n), 700, 1330 - 6 * math.sin(tt * 2), .9, ease((tt - 12.3) / .2))
        z = 1.0 + .006 * tt + .05 * ease((tt - 9.0) / 4.0)
        img = cam(img, z, W / 2 + 6 * math.sin(tt * .9), H / 2 + 40 + 6 * math.sin(tt * .7))
        caption(img, tt, -1, "بتوصل تحت البيت…", "وبتفضل قاعد في العربية.", y=300, t2=-1, t_out=3.95)
        caption(img, tt, 4.15, "مش عشان تعبان من السواقة…", None, y=300, t_out=5.85)
        caption(img, tt, 5.95, "دي الدقايق الوحيدة", "اللي محدش عايز منك فيها حاجة.", y=300, t2=6.9, t_out=9.0)
        caption(img, tt, 9.2, "بس لو محتاج تهرب كده كل يوم…", "يبقى فيه حاجة محتاجة تتقال.", y=300, t2=12.3, t_out=13.9)
    else:
        k = ease((tt - 14.0) / .5)
        img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt)
        yl = YEL_GLOW.copy(); yl.putalpha(yl.getchannel("A").point(lambda v: int(v * (.6 + .3 * math.sin(tt * 3)))))
        img.alpha_composite(yl, (W // 2 - yl.width // 2, 1180 - yl.height // 2))
        paste_scaled(img, END_BUBBLE, W / 2, 1180 + 15 * math.sin(tt * 2.5), back((tt - 14.1) / .5) * 1.15, k)
        caption(img, tt, 14.05, "ابعتها للي بيقعد في العربية", "شوية قبل ما يطلع.", y=720, t2=14.35)
        paste_scaled(img, text_layer("the.unsaid.eg@", F_HANDLE, MUTED + (255,), False), W / 2, 1420, 1, ease((tt - 14.8) / .4))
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

# rain bed: brown-ish noise, louder after the engine stops
rn = np.random.default_rng(21).standard_normal(n)
rb = np.convolve(rn, np.ones(30) / 30, mode="same")
rain_env = np.where(ta < ENGINE_OFF, .5, .5 + .5 * np.minimum(1, (ta - ENGINE_OFF) / 1.5))
mix += rb * rain_env * .9
# engine hum until engine off
hum = (.08 * np.sin(2 * np.pi * 48 * ta) + .04 * np.sin(2 * np.pi * 96 * ta)) * (ta < ENGINE_OFF) * np.minimum(1, np.maximum(0, (ENGINE_OFF - ta) / .3))
mix += hum
for tw in (13.9,): add(WH, tw, .9)
def ding(f0=1320):
    tq = np.arange(int(.35 * SR)) / SR
    return (np.sin(2 * np.pi * f0 * tq) + .5 * np.sin(2 * np.pi * f0 * 1.5 * tq)) * np.exp(-tq * 12)
for j, (_, _, t0) in enumerate(BANNERS): add(ding(1320 + 60 * j), t0, .2)
# wiper swishes
tw = 0.0
while tw < ENGINE_OFF:
    add(whoosh(.5) * .5, tw + .1, .35); tw += WIPE_PERIOD
add(noise(.09, 50, False), ENGINE_OFF, .8)   # key turn click
add(noise(.12, 40, False), 5.9, .6)          # phone placed face down
clickrng = np.random.default_rng(3)
for k in range(len(MSG)):
    cl = clickrng.standard_normal(int(.035 * SR)) * np.exp(-np.arange(int(.035 * SR)) / (.004 * SR))
    add(cl, 12.3 + 1.0 * k / len(MSG), .3)
for tp in (14.05, 14.35):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, .25)
for j, m in enumerate([84, 88, 91, 96]): add(piano(m, 2.0, .12), 14.0 + j * .09)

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
