# Reel: "إنت الصاحب اللي الكل بيكلمه لما يتعب" — 1080x1920, 30fps, 20s, constant motion + music
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 17.5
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
INCOMING = ["فاضي؟", "محتاج أتكلم معاك", "إنت الوحيد اللي بيفهمني", "ردّ عليّا ضروري", "مش قادر خلاص"]
IN_T = [0.15, 0.75, 1.35, 1.95, 2.55]
IN_IMG = [bubble_img(m, mine=False) for m in INCOMING]
REPLIES = [("أنا سامعك", 3.0), ("متقلقش", 3.85), ("هتعدي", 5.85)]
RE_IMG = [bubble_img(m, mine=True) for m, _ in REPLIES]
EMPTY_IMG = text_layer("مفيش رسايل جديدة", F_SMALL, MUTED + (255,), False)
UNSAID = "أنا كمان تعبان"
UNSAID_CACHE = {}
def unsaid_img(k):
    if k not in UNSAID_CACHE: UNSAID_CACHE[k] = bubble_img(UNSAID[:k] if k else " ", ghost=True)
    return UNSAID_CACHE[k]
END_BUBBLE = tint_yellow(bubble_img("إنت كويس؟", ghost=True))

# ---------- world: bedroom ----------
def stars(d, tt, a=1.0):
    for (x, y, r, ph, sp) in STARS:
        tw = .5 + .5 * math.sin(tt * 2.2 * sp + ph); v = int((90 + 150 * tw) * a)
        x2 = (x - tt * 6 * sp) % W
        d.ellipse([x2 - r, y - r, x2 + r, y + r], fill=(v, v, min(255, v + 25)))

PHONE_POS = (430, 1010)
def room(tt, clock, dim=0.0, phone_on=True, look_up=0.0, glow_flick=1.0):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt, 1 - dim * .5)
    wx, wy, ww, wh = 140, 640, 360, 380
    img.alpha_composite(MOON_GLOW, (wx + 255 - MOON_GLOW.width // 2, wy + 95 - MOON_GLOW.height // 2))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([wx, wy, wx + ww, wy + wh], 14, fill=(28, 40, 82, 230), outline=(70, 90, 150), width=8)
    mx, my = wx + 255, wy + 95
    for r, c in ((52, (90, 100, 140)), (40, (235, 232, 210))): d.ellipse([mx - r, my - r, mx + r, my + r], fill=c)
    # moving cloud
    cx = wx - 120 + (tt * 25) % (ww + 240)
    for ox, oy, rr in ((0, 0, 34), (40, -14, 40), (85, 0, 32)):
        if not (wx + 10 < cx + ox - rr and cx + ox + rr < wx + ww - 10): continue
        d.ellipse([cx + ox - rr, my + 20 + oy - rr, cx + ox + rr, my + 20 + oy + rr], fill=(55, 66, 110))
    d.rounded_rectangle([wx, wy, wx + ww, wy + wh], 14, outline=(70, 90, 150), width=8)
    d.line([wx + ww // 2, wy, wx + ww // 2, wy + wh], fill=(70, 90, 150), width=8)
    d.line([wx, wy + wh // 2, wx + ww, wy + wh // 2], fill=(70, 90, 150), width=8)
    for i in range(14):
        x = wx + 25 + (i * 53) % (ww - 50); y = wy + wh // 2 + 40 + (i * 37) % (wh // 2 - 70)
        on = math.sin(tt * 1.3 + i * 2.1) > -0.6
        d.rectangle([x, y, x + 7, y + 9], fill=(240, 200, 110) if on else (60, 60, 80))
    nx, ny = 800, 1180
    d.rounded_rectangle([nx, ny, nx + 210, ny + 220], 10, fill=(32, 40, 78))
    d.rounded_rectangle([nx + 25, ny - 75, nx + 185, ny], 10, fill=(18, 12, 20))
    colon = ":" if (tt % 1) < .6 else " "
    d.text((nx + 105, ny - 38), clock.replace(":", colon), font=F_CLOCK, fill=RED, anchor="mm")
    br = 6 * math.sin(tt * 2.4)  # breathing
    d.rounded_rectangle([60, 1240, 860, 1420], 30, fill=(40, 52, 120))
    d.rounded_rectangle([60, 1400, 860, 1450], 10, fill=(26, 32, 70))
    d.rectangle([90, 1450, 120, 1520], fill=(26, 32, 70)); d.rectangle([800, 1450, 830, 1520], fill=(26, 32, 70))
    d.rounded_rectangle([90, 1190, 330, 1270], 40, fill=(70, 86, 160))
    d.rounded_rectangle([300, 1200 - br, 860, 1330], 60, fill=(66, 90, 190))
    hx, hy = 250, 1175 - br * .4 + 3 * math.sin(tt * 1.1)
    d.ellipse([hx - 70, hy - 70, hx + 70, hy + 70], fill=(18, 22, 44), outline=WHITE, width=9)
    blink = ((tt + 1.5) % 2.9) < .12
    ey = hy - 8 - 18 * look_up
    for ex in (hx - 8 + 10 * look_up, hx + 30 + 4 * look_up):
        if blink: d.line([ex - 8, ey, ex + 8, ey], fill=WHITE, width=5)
        else: d.ellipse([ex - 7, ey - 8, ex + 7, ey + 8], fill=WHITE)
    if phone_on:
        ang = 4 * math.sin(tt * 3.1)
        px, py = PHONE_POS
        ax, ay = 330, 1250
        tipx, tipy = px - 30 + ang, py + 50
        d.line([ax, ay - br, tipx, tipy], fill=WHITE, width=10)
        gl = PHONE_GLOW.copy()
        if glow_flick != 1: gl.putalpha(gl.getchannel("A").point(lambda v: int(v * glow_flick)))
        img.alpha_composite(gl, (px - gl.width // 2, py - gl.height // 2))
        ph = Image.new("RGBA", (70, 160), (0, 0, 0, 0))
        ImageDraw.Draw(ph).rounded_rectangle([0, 0, 69, 159], 12, fill=(215, 232, 255), outline=WHITE, width=3)
        ph = ph.rotate(-22 + ang, Image.BILINEAR, expand=True)
        img.alpha_composite(ph, (px - ph.width // 2, py - ph.height // 2))
    if dim > 0: img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(190 * dim))))
    return img

# ---------- camera ----------
def cam(img, z, cx, cy, blur=0):
    z = max(1.0, z); cw, ch = W / z, H / z
    x0 = clamp(cx - cw / 2, 0, W - cw); y0 = clamp(cy - ch / 2, 0, H - ch)
    out = img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR)
    if blur > 0.5: out = out.filter(ImageFilter.BoxBlur(blur))
    return out

def frame(i):
    tt = i / FPS
    if tt < 14.6:
        dark = ease((tt - 6.9) / 1.0)
        phone_on = tt < 10.3
        look = ease((tt - 10.4) / .8)
        img = room(tt, "01:12" if tt < 9 else "01:13", dim=.15 + .35 * dark, phone_on=phone_on, look_up=look,
                   glow_flick=(1 - .7 * dark) * (.85 + .15 * math.sin(tt * 9)))
        # incoming messages stack on the right, pushed up as new ones arrive
        if tt < 7.4:
            fade_all = 1 - ease((tt - 6.6) / .6)
            arrived = [j for j, t0 in enumerate(IN_T) if tt >= t0]
            for rank, j in enumerate(reversed(arrived)):
                k = (tt - IN_T[j]) / .3
                y = 1060 - rank * 120 - 40 * (1 - ease_out(k))
                x = 760 + 8 * math.sin(tt * 2 + j)
                paste_scaled(img, IN_IMG[j], x, y, (back(k) if k < 1 else 1) * .82, clamp(k * 3) * fade_all)
        # replies fly out from the phone toward the top-right
        for j, (m, t0) in enumerate(REPLIES):
            k = (tt - t0) / 1.4
            if 0 <= k < 1:
                x = lerp(PHONE_POS[0] + 40, 560, ease_out(k)); y = lerp(PHONE_POS[1] - 40, 600, ease_out(k))
                paste_scaled(img, RE_IMG[j], x, y, (back(k * 3) if k < .33 else 1) * (.95 - .2 * k), 1 - k ** 3)
        # "no new messages" after the noise stops
        if 7.5 <= tt < 10.4:
            k = (tt - 7.5) / .4
            paste_scaled(img, EMPTY_IMG, 760, 1000, back(k) if k < 1 else 1, clamp(k * 3) * (1 - ease((tt - 10.0) / .4)))
        # the unsaid sentence, typed above his head and never sent
        if tt >= 11.2:
            n = min(len(UNSAID), 1 + int((tt - 11.2) / 1.3 * len(UNSAID)))
            a = .85 * (1 - ease((tt - 13.9) / .6))
            paste_scaled(img, unsaid_img(n), 330, 930 - 8 * math.sin(tt * 2), .85, a)
        z = 1.0 + .015 * tt + .08 * ease((tt - 7.0) / 3.0)
        img = cam(img, z, lerp(W / 2, 330, ease((tt - 7.0) / 3.0)), lerp(H / 2, H / 2 + 80, ease((tt - 7.0) / 3.0)))
        caption(img, tt, -1, "إنت الصاحب اللي الكل", "بيكلمه لما يتعب.", y=300, t2=-1, t_out=2.95)
        caption(img, tt, 3.15, "بتسمع… وبتطبطب…", "وبتقول «هتعدي».", y=300, t2=5.95, t_out=6.95)
        caption(img, tt, 7.15, "بس آخر مرة حد سألك إنت…", "كانت إمتى؟", y=300, t2=9.3, t_out=10.45)
        caption(img, tt, 11.3, "القوي برضه بيتعب…", "هو بس مش بيعرف يقول.", y=300, t2=13.1, t_out=14.45)
    else:
        k = ease((tt - 14.6) / .5)
        img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt)
        yl = YEL_GLOW.copy(); yl.putalpha(yl.getchannel("A").point(lambda v: int(v * (.6 + .3 * math.sin(tt * 3)))))
        img.alpha_composite(yl, (W // 2 - yl.width // 2, 1180 - yl.height // 2))
        paste_scaled(img, END_BUBBLE, W / 2, 1180 + 15 * math.sin(tt * 2.5), back((tt - 14.7) / .5) * 1.15, k)
        caption(img, tt, 14.65, "ابعتها لصاحبك", "اللي دايماً بيسمع.", y=720, t2=14.95)
        paste_scaled(img, text_layer("the.unsaid.eg@", F_HANDLE, MUTED + (255,), False), W / 2, 1420, 1, ease((tt - 15.4) / .4))
    return img.convert("RGB")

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
t = 0.15
while t < 14.6:
    if 6.9 <= t < 11.2: t += beat; continue
    k = int(round((t - 0.15) / beat)) % 4
    if k in (0, 2): add(KICK, t, .55)
    if k in (1, 3): add(SNARE, t, .28)
    add(HAT, t, .2); add(HAT, t + beat / 2, .12)
    t += beat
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
for tw in (14.5,): add(WH, tw, .9)
def ding(f0=1320):
    tq = np.arange(int(.35 * SR)) / SR
    return (np.sin(2 * np.pi * f0 * tq) + .5 * np.sin(2 * np.pi * f0 * 1.5 * tq)) * np.exp(-tq * 12)
for j, t0 in enumerate(IN_T): add(ding(1320 + 60 * j), t0, .22)
for m, t0 in REPLIES:
    tq = np.arange(int(.25 * SR)) / SR; add(np.sin(2 * np.pi * (500 + 1400 * tq / .25) * tq) * np.exp(-tq * 14), t0, .18)
clickrng = np.random.default_rng(3)
for k in range(len(UNSAID)):
    cl = clickrng.standard_normal(int(.035 * SR)) * np.exp(-np.arange(int(.035 * SR)) / (.004 * SR))
    add(cl, 11.2 + 1.3 * k / len(UNSAID), .3)
for tp in (14.65, 14.95):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, .25)
for j, m in enumerate([84, 88, 91, 96]): add(piano(m, 2.0, .12), 14.6 + j * .09)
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
