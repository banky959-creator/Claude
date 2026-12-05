# [SHORT] Reel: "آخر واحد في المكتب… ومش عشان الشغل؟" (setting: office desk after hours) — 1080x1920, 30fps, 8s, constant motion + music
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



# ---------- world: office after hours ----------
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

END_T = 6.4
FLOOR = 1560
DESK_Y = 1240
F_CLOCK2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 40)
LAMP_POOL = glow_img(760, 520, (255, 214, 140, 120), 70)
MON_GLOW = glow_img(520, 420, (140, 180, 255, 90), 60)

def office(tt):
    img = Image.new("RGBA", (W, H), (9, 11, 24, 255)); d = ImageDraw.Draw(img)
    # big window wall with the city behind
    d.rectangle([0, 420, W, 1080], fill=(14, 19, 42))
    rng3 = np.random.default_rng(3)
    for k in range(60):
        x = rng3.uniform(0, W); y = rng3.uniform(760, 1060); h = rng3.uniform(80, 300); w = rng3.uniform(50, 120)
        d.rectangle([x, y - h, x + w, 1080], fill=(18, 24, 50))
    for k in range(120):
        x = rng3.uniform(0, W); y = rng3.uniform(700, 1060)
        if (k * 7 + int(tt * 1.2) * 3) % 11 != 0:
            d.rectangle([x, y, x + 10, y + 12], fill=(160, 130, 70))
    for mx in range(0, W + 1, 270): d.line([mx, 420, mx, 1080], fill=(30, 36, 62), width=14)
    d.line([0, 420, W, 420], fill=(30, 36, 62), width=14)
    # ceiling panels: all off except one far one flickering
    d.rectangle([0, 0, W, 410], fill=(7, 8, 18))
    for k, px in enumerate((90, 420, 750)):
        on = (k == 2) and (math.sin(tt * 23) + math.sin(tt * 7.3) > -.6)
        d.rectangle([px, 30, px + 240, 50], fill=(200, 210, 230) if on else (24, 28, 44))
    # wall clock 11:47
    d.ellipse([60, 470, 190, 600], fill=(20, 24, 44), outline=(90, 100, 140), width=6)
    a1 = math.radians(-90 + 360 * (47 + tt / 60) / 60); a2 = math.radians(-90 + 360 * (11 + 47 / 60) / 12)
    d.line([125, 535, 125 + 48 * math.cos(a1), 535 + 48 * math.sin(a1)], fill=(220, 220, 230), width=5)
    d.line([125, 535, 125 + 32 * math.cos(a2), 535 + 32 * math.sin(a2)], fill=(220, 220, 230), width=7)
    # empty desks + chairs in the dark
    for dx in (-120, 820):
        d.rectangle([dx, 1180, dx + 380, 1205], fill=(28, 32, 52)); d.rectangle([dx + 20, 1205, dx + 34, FLOOR], fill=(22, 26, 44))
        d.rectangle([dx + 120, 1060, dx + 300, 1175], fill=(20, 24, 40))
    d.rectangle([0, FLOOR, W, H], fill=(10, 11, 22))
    # lamp pool + monitor glow
    img.alpha_composite(LAMP_POOL, (330 - LAMP_POOL.width // 2, DESK_Y - 40 - LAMP_POOL.height // 2))
    gl = MON_GLOW.copy(); gl.putalpha(gl.getchannel("A").point(lambda v: int(v * (.85 + .15 * math.sin(tt * 3)))))
    img.alpha_composite(gl, (690 - gl.width // 2, 1050 - gl.height // 2))
    d = ImageDraw.Draw(img)
    # the figure, seated behind the desk (front view), breathing
    br = 4 * math.sin(tt * 1.6)
    stick(d, 540, 960 + br, WHITE, look_down=.6)
    # desk in front of the figure
    d.rectangle([150, DESK_Y, 930, DESK_Y + 30], fill=(58, 52, 60))
    d.rectangle([180, DESK_Y + 30, 200, FLOOR], fill=(40, 36, 46)); d.rectangle([880, DESK_Y + 30, 900, FLOOR], fill=(40, 36, 46))
    # desk lamp
    d.line([250, DESK_Y, 250, 1080], fill=(90, 84, 96), width=10); d.line([250, 1080, 330, 1030], fill=(90, 84, 96), width=10)
    d.polygon([(300, 1010), (380, 1010), (400, 1060), (280, 1060)], fill=(120, 110, 120))
    # monitor (back facing us slightly to the right) with glow edge
    d.rounded_rectangle([600, 1000, 820, 1150], 10, fill=(24, 28, 46), outline=(140, 180, 255), width=4)
    d.rectangle([700, 1150, 720, DESK_Y], fill=(60, 64, 84))
    # mug with steam
    d.rounded_rectangle([420, DESK_Y - 70, 480, DESK_Y], 10, fill=(200, 190, 170))
    for k in range(3):
        sx = 440 + 14 * k + 10 * math.sin(tt * 2 + k); sy = DESK_Y - 90 - ((tt * 40 + k * 30) % 80)
        d.ellipse([sx - 6, sy - 6, sx + 6, sy + 6], fill=(220, 220, 230, 90))
    # phone on the desk, buzzing from 3.95
    bz = 6 * math.sin(tt * 90) if (3.95 < tt < 4.45 or 4.55 < tt < 5.05) else 0
    lit = tt > 3.95
    d.rounded_rectangle([540 + bz, DESK_Y - 18, 640 + bz, DESK_Y], 6, fill=(120, 160, 255) if lit else (30, 34, 50))
    return img

def chat_card(tt):
    cw, ch = 780, 440
    im = Image.new("RGBA", (cw + 40, ch + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([20, 20, 20 + cw, 20 + ch], 44, fill=(22, 28, 56, 245), outline=(80, 96, 160), width=3)
    d.ellipse([cw - 90, 50, cw - 20, 120], fill=(60, 70, 120))
    T(d, (cw - 110, 58), "ماما", F_NAME, WHITE, anchor="ra")
    d.text((70, 72), "11:47", font=F_SMALL, fill=MUTED, anchor="la")
    d.line([50, 140, cw - 10, 140], fill=(50, 60, 100), width=2)
    b1 = bubble_img("هتروّح إمتى؟", mine=False)
    im.alpha_composite(b1, (cw - b1.width - 10, 165))
    if tt > 4.9:
        typed = "شوية كده"
        n = int(clamp((tt - 4.9) / .4) * len(typed)) if tt < 5.3 else len(typed)
        if tt < 5.3:
            box = [60, 320, cw - 20, 410]
            d.rounded_rectangle(box, 40, fill=(34, 42, 76))
            T(d, (cw - 60, 365), typed[:n] + ("|" if (tt * 4) % 1 < .5 else ""), F_CHAT, WHITE, anchor="rm")
        else:
            b2 = bubble_img(typed, mine=True)
            k = clamp((tt - 5.3) / .2)
            im.alpha_composite(b2, (40, int(lerp(330, 300, k))))
            for o in (0, 14):
                cx = 30 + b2.width - 30 + o; d.line([(cx - 14, 418), (cx - 6, 426), (cx + 8, 410)], fill=(140, 180, 255), width=4)
    return im

def frame(i):
    tt = i / FPS
    if tt < END_T:
        img = office(tt)
        zk = ease((tt - 3.7) / 1.0)
        z = 1.0 + .04 * ease(tt / 3.9) + .18 * zk
        img = cam(img, z, W / 2 + 20 * math.sin(tt * .7), H / 2 + 200 * zk)
        img = img.convert("RGBA"); img.alpha_composite(SCRIM)
        if tt > 3.95:
            k = (tt - 3.95) / .35
            paste_scaled(img, chat_card(tt), W / 2, 1180, back(k) if k < 1 else 1 + .01 * math.sin(tt * 4), clamp(k * 3) * (1 - ease((tt - 6.15) / .25)))
        caption(img, tt, -1, "آخر واحد في المكتب…", "ومش عشان الشغل؟", y=270, t2=-1, t_out=3.6)
        caption(img, tt, 3.78, "عشان البيت", "أتقل منه.", y=270, t2=4.42, t_out=6.2)
    else:
        k = ease((tt - END_T) / .35)
        img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt)
        yl = YEL_GLOW.copy(); yl.putalpha(yl.getchannel("A").point(lambda v: int(v * (.6 + .3 * math.sin(tt * 3)))))
        img.alpha_composite(yl, (W // 2 - yl.width // 2, 1150 - yl.height // 2))
        paste_scaled(img, MOON, W / 2, 1150 + 12 * math.sin(tt * 3), back((tt - END_T) / .4) * 1.3, k)
        caption(img, tt, END_T, "إنت لسه برّه ولا روّحت؟", "اكتب «برّه» أو «روّحت».", y=700, t2=END_T + .2)
        paste_scaled(img, text_layer("the.unsaid.eg@", F_HANDLE, MUTED + (255,), False), W / 2, 1420, 1, ease((tt - END_T - .4) / .3))
    return img.convert("RGB")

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


# office: AC hum, keyboard taps, phone buzz, message tick
hum = np.convolve(np.random.default_rng(41).standard_normal(n), np.ones(180) / 180, mode="same"); mix += hum * 3 + .02 * np.sin(2 * np.pi * 100 * ta)
for k in range(16):
    tk = .3 + k * .19 + .05 * math.sin(k * 3)
    if tk < 3.3: add(noise(.03, 120, False), tk, .22)
buzz = np.sin(2 * np.pi * 150 * ta[:int(.5 * SR)]) * (np.sin(2 * np.pi * 12 * ta[:int(.5 * SR)]) > 0)
add(buzz, 3.95, .12); add(buzz, 4.55, .12)
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
pop(3.95, .18); pop(5.3, .2)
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
