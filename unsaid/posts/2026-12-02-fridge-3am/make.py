# [SHORT] Reel: "بتفتح التلاجة الساعة 3… ومش جعان؟" (setting: kitchen at 3am) — 1080x1920, 30fps, 20s, constant motion + music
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



# ---------- world: dark kitchen at 3am, only the fridge light ----------
GREEN = (90, 230, 140)
FX0, FY0, FX1, FY1 = 590, 640, 960, 1560   # fridge body
END_T = 6.3
def door_open(tt):
    return ease((tt - 0.15) / .5) * (1 - ease((tt - 5.75) / .45))

def stick_front(d, x, y, look_x=0.0, look_down=0.0, lit=1.0):
    col = tuple(int(lerp(120, 245, lit)) for _ in range(3))
    r = 70
    d.ellipse([x - r, y - r, x + r, y + r], fill=(18, 22, 44), outline=col, width=9)
    ex = 22 * look_x; ey = 16 * look_down
    for ox in (-24, 24):
        d.ellipse([x + ox + ex - 8, y - 10 + ey - 9, x + ox + ex + 8, y - 10 + ey + 9], fill=col)
    d.line([x, y + r, x, y + r + 300], fill=col, width=10)
    d.line([x, y + r + 60, x - 110, y + r + 220], fill=col, width=10)
    d.line([x, y + r + 60, x + 120, y + r + 150], fill=col, width=10)   # arm reaching to the door
    d.line([x, y + r + 300, x - 70, y + r + 520], fill=col, width=10)
    d.line([x, y + r + 300, x + 70, y + r + 520], fill=col, width=10)

def kitchen(tt):
    o = door_open(tt)
    img = Image.new("RGBA", (W, H), (7, 9, 18, 255)); d = ImageDraw.Draw(img)
    # window with a little moon, wall tiles, counter + microwave clock
    d.rounded_rectangle([110, 560, 400, 860], 10, fill=(16, 22, 46), outline=(40, 50, 80), width=8)
    d.ellipse([300, 600, 350, 650], fill=(200, 200, 180))
    d.rectangle([0, 1180, 560, 1240], fill=(30, 34, 52))          # counter top
    d.rectangle([0, 1240, 560, 1700], fill=(18, 20, 34))
    d.rounded_rectangle([80, 1040, 360, 1180], 12, fill=(26, 30, 46))  # microwave
    colon = ":" if (tt % 1) < .6 else " "
    d.text((300, 1110), "03" + colon + "12", font=F_CLOCK, fill=GREEN, anchor="mm")
    d.rectangle([0, 1700, W, H], fill=(12, 13, 24))                # floor
    # light spill from the open fridge
    if o > 0:
        spill = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(spill)
        sd.polygon([(FX0, FY0), (FX0, FY1), (FX0 - 700 * o, 1920), (FX0 - 150 * o, 400)], fill=(255, 245, 215, int(70 * o)))
        img.alpha_composite(spill.filter(ImageFilter.GaussianBlur(40)))
        gl = glow_img(520, 900, (255, 245, 220, int(120 * o)), 60)
        img.alpha_composite(gl, ((FX0 + FX1) // 2 - gl.width // 2, (FY0 + FY1) // 2 - gl.height // 2))
        d = ImageDraw.Draw(img)
    # fridge body + interior
    d.rounded_rectangle([FX0, FY0, FX1, FY1], 22, fill=(38, 42, 62))
    if o > 0:
        inner = tuple(int(lerp(40, v, o)) for v in (250, 246, 230))
        d.rectangle([FX0 + 18, FY0 + 18, FX1 - 18, FY1 - 18], fill=inner)
        for y in (900, 1120, 1340):
            d.line([FX0 + 18, y, FX1 - 18, y], fill=tuple(int(v * .8) for v in inner), width=6)
        # a few lonely items
        d.rounded_rectangle([660, 790, 720, 895], 10, fill=(90, 150, 210))
        d.rounded_rectangle([780, 1030, 900, 1115], 8, fill=(220, 140, 80))
        d.ellipse([700, 1270, 780, 1335], fill=(240, 200, 90))
    # the door swinging open toward the viewer (right edge)
    dw = (FX1 - FX0) * (1 - o) + 40 * o
    dx0 = FX1 - dw if o < .02 else FX1 - 10
    d.polygon([(dx0, FY0 - 20 * o), (dx0 + max(dw, 60) * (1 - .3 * o), FY0 - 60 * o), (dx0 + max(dw, 60) * (1 - .3 * o), FY1 + 60 * o), (dx0, FY1 + 20 * o)], fill=(52, 58, 84), outline=(70, 78, 110))
    # the figure, lit by the fridge
    look_down = ease((tt - 3.5) / .6)
    sway = 3 * math.sin(tt * 2)
    stick_front(d, 430 + sway, 1090, look_x=.8 * (1 - look_down), look_down=look_down, lit=.25 + .75 * o)
    # fridge hum shimmer + floating dust in the light
    if o > 0:
        for k in range(18):
            px = FX0 - 40 - ((k * 53 + tt * 20) % 420); py = 700 + ((k * 97 + tt * 35) % 900)
            d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=(255, 250, 235, int(160 * o)))
    return img

def moon_icon(size=120):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, size, size], fill=YELLOW + (255,))
    d.ellipse([size * .32, -size * .08, size * 1.1, size * .8], fill=(0, 0, 0, 0))
    return im
MOON = moon_icon()

def frame(i):
    tt = i / FPS
    if tt < END_T:
        img = kitchen(tt)
        z = 1.0 + .03 * ease(tt / 6) + .04 * ease((tt - 3.4) / 2.5)
        img = cam(img, z, W / 2 - 40 * ease((tt - 3.4) / 2.5), H / 2 + 40)
        caption(img, tt, -1, "بتفتح التلاجة الساعة 3…", "ومش جعان؟", y=300, t2=-1, t_out=3.45)
        caption(img, tt, 3.55, "إنت بس مش عارف تعمل إيه", "بالفراغ ده.", y=300, t2=4.95, t_out=6.15)
    else:
        k = ease((tt - END_T) / .35)
        img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt)
        yl = YEL_GLOW.copy(); yl.putalpha(yl.getchannel("A").point(lambda v: int(v * (.6 + .3 * math.sin(tt * 3)))))
        img.alpha_composite(yl, (W // 2 - yl.width // 2, 1150 - yl.height // 2))
        paste_scaled(img, MOON, W / 2, 1150 + 12 * math.sin(tt * 3), back((tt - END_T) / .4) * 1.3, k)
        caption(img, tt, END_T, "لو إنت كمان…", "سيب قمر في الكومنتات.", y=700, t2=END_T + .2)
        paste_scaled(img, text_layer("the.unsaid.eg@", F_HANDLE, MUTED + (255,), False), W / 2, 1420, 1, ease((tt - END_T - .4) / .3))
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


# fridge: door click, hum while open, seal thump on close
add(noise(.06, 70, False), 0.15, .7)
hum_env = np.clip((ta - .3) / .3, 0, 1) * np.clip((5.9 - ta) / .2, 0, 1)
mix += (.05 * np.sin(2 * np.pi * 60 * ta) + .025 * np.sin(2 * np.pi * 120 * ta) + .02 * np.convolve(np.random.default_rng(41).standard_normal(n), np.ones(80) / 80, mode="same")) * hum_env * 3
add(noise(.15, 25, False), 6.0, .7)
bed = np.convolve(np.random.default_rng(31).standard_normal(n), np.ones(60) / 60, mode="same"); mix += bed * .25
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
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
