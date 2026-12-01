# Reel: "كل شباك منوّر قدامك" (setting: balcony with Cairo Tower) — 1080x1920, 30fps, 20s, constant motion + music
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, FONT = sys.argv[1], sys.argv[2]
W, H, FPS, DUR = 1080, 1920, 30, 15.6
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


# ---------- world: balcony at night, apartment block across, Cairo Tower far away ----------
WARM = (240, 190, 100)
COLS = list(range(170, 960, 98)); ROWS = list(range(560, 1180, 112))
rngw = np.random.default_rng(5)
WIN = {(c, r): rngw.random() < .38 for c in range(len(COLS)) for r in range(len(ROWS))}
# windows that carry thought bubbles: (col,row, assumption, truth, t_pop, t_flip)
THOUGHTS = [(1, 1, "مبسوطين", "مش عارف أنام", 0.35, 4.8),
            (5, 2, "مرتاحين", "بفكر في بكرة", 1.05, 5.3),
            (3, 4, "حياتهم مظبوطة", "حاسس إني لوحدي", 1.75, 5.8)]
for c, r, *_ in THOUGHTS: WIN[(c, r)] = True
OTHER = (COLS[6] + 30, ROWS[4] + 40)   # the balcony across where someone else stands
WIN[(6, 4)] = False
F_TH = font(50, b"SemiBold")
def thought_img(s, col, txt):
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    bb = d0.textbbox((0, 0), s, font=F_TH, direction="rtl", language="ar")
    w, h = bb[2] - bb[0] + 56, 90
    im = Image.new("RGBA", (w + 10, h + 30), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([5, 5, 5 + w, 5 + h], 34, fill=col)
    d.polygon([(w // 2 - 10, h + 4), (w // 2 + 10, h + 4), (w // 2, h + 24)], fill=col)
    d.text((5 + w - 25, 5 + h // 2), s, font=F_TH, fill=txt, direction="rtl", language="ar", anchor="rm")
    return im
TH_A = [thought_img(a, (255, 236, 190, 235), (90, 60, 10)) for _, _, a, _, _, _ in THOUGHTS]
TH_T = [thought_img(t, (40, 48, 82, 235), WHITE) for _, _, _, t, _, _ in THOUGHTS]
OTHER_TH = thought_img("شكله مرتاح", (255, 236, 190, 235), (90, 60, 10))
END_BUBBLE = tint_yellow(bubble_img("مش لوحدك", ghost=True))

def stick(d, x, y, s=1.0, look=0.0):
    r = 34 * s
    d.ellipse([x - r, y - r, x + r, y + r], fill=(18, 22, 44), outline=WHITE, width=max(3, int(6 * s)))
    d.line([x, y + r, x, y + r + 90 * s], fill=WHITE, width=max(3, int(6 * s)))
    d.line([x, y + r + 25 * s, x + 55 * s, y + r + 70 * s], fill=WHITE, width=max(3, int(6 * s)))
    d.line([x, y + r + 25 * s, x - 55 * s, y + r + 70 * s], fill=WHITE, width=max(3, int(6 * s)))

def balcony(tt):
    img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt)
    # moon + Cairo Tower silhouette far right
    tx = 960
    d.polygon([(tx - 14, 1180), (tx + 14, 1180), (tx + 8, 470), (tx - 8, 470)], fill=(30, 34, 58))
    d.polygon([(tx - 34, 470), (tx + 34, 470), (tx + 22, 420), (tx - 22, 420)], fill=(30, 34, 58))
    d.line([tx, 420, tx, 360], fill=(30, 34, 58), width=6)
    if (tt % 1.4) < .7:
        g = glow_img(40, 40, (255, 60, 60, 160), 12); img.alpha_composite(g, (tx - g.width // 2, 360 - g.height // 2)); d = ImageDraw.Draw(img)
    # apartment block across the street
    d.rectangle([130, 500, 1000, 1260], fill=(24, 28, 50))
    warm_boost = ease((tt - 10.7) / .8)
    for (c, r), lit in WIN.items():
        x, y = COLS[c], ROWS[r]
        flick = math.sin(tt * .9 + c * 1.7 + r) > -0.85
        if lit and flick:
            k = .85 + .15 * warm_boost + .08 * warm_boost * math.sin(tt * 3)
            d.rectangle([x, y, x + 62, y + 72], fill=tuple(int(v * k) for v in WARM))
        else:
            d.rectangle([x, y, x + 62, y + 72], fill=(38, 44, 72))
    # the other balcony: someone else standing awake
    ox, oy = OTHER
    d.rectangle([ox - 75, oy - 110, ox + 75, oy + 45], fill=(48, 56, 92))
    a_other = ease((tt - 7.3) / .6)
    if a_other > 0:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        stick(ld, ox, oy - 55, .75)
        ld.line([ox - 60, oy + 10, ox + 60, oy + 10], fill=(150, 160, 200), width=4)
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a_other)))
        img.alpha_composite(lay); d = ImageDraw.Draw(img)
    # street glow
    d.rectangle([0, 1260, W, 1330], fill=(20, 22, 38))
    for k in range(3):
        cx = (tt * 260 + k * 420) % 1400 - 160
        g = glow_img(90, 30, (255, 220, 150, 90), 14); img.alpha_composite(g, (int(cx) - g.width // 2, 1295 - g.height // 2))
    d = ImageDraw.Draw(img)
    # our balcony: railing, tea glass with steam, our figure from behind
    br = 3 * math.sin(tt * 2.1)
    hx, hy = 330, 1330 + br
    d.ellipse([hx - 72, hy - 72, hx + 72, hy + 72], fill=(18, 22, 44), outline=WHITE, width=9)
    d.arc([hx - 200, hy + 70, hx + 200, hy + 380], 200, 340, fill=WHITE, width=8)
    d.line([hx - 120, hy + 110, hx - 180, hy + 190], fill=WHITE, width=8)
    d.line([hx + 120, hy + 110, hx + 200, hy + 190], fill=WHITE, width=8)
    d.rectangle([0, 1520, W, 1540], fill=(90, 100, 140))
    for x in range(30, W, 70): d.rectangle([x, 1540, x + 10, 1760], fill=(70, 80, 120))
    d.rectangle([0, 1760, W, 1920], fill=(14, 16, 30))
    gx, gy = 640, 1470
    d.polygon([(gx - 26, gy - 50), (gx + 26, gy - 50), (gx + 20, gy + 50), (gx - 20, gy + 50)], fill=(200, 120, 60, 255), outline=(240, 220, 200))
    for k in range(3):
        ph = (tt * .6 + k / 3) % 1
        sx = gx - 10 + k * 10 + 14 * math.sin(tt * 2 + k + ph * 6)
        sy = gy - 60 - ph * 140
        a = int(140 * (1 - ph))
        d.ellipse([sx - 8, sy - 8, sx + 8, sy + 8], fill=(220, 225, 240, a))
    return img

def frame(i):
    tt = i / FPS
    if tt < 12.6:
        img = balcony(tt)
        fade_all = 1 - ease((tt - 10.4) / .5)
        for j, (c, r, a, t, t0, tf) in enumerate(THOUGHTS):
            if tt < t0: continue
            k = (tt - t0) / .35
            x, y = COLS[c] + 31, ROWS[r] - 52
            # flip from what he assumes to what's true
            if tt < tf: src, sx = TH_A[j], 1.0
            else:
                f = (tt - tf) / .4
                src = TH_A[j] if f < .5 else TH_T[j]
                sx = abs(1 - 2 * clamp(f))
            L = src
            if sx < .999: L = src.resize((max(1, int(src.width * max(sx, .02))), src.height))
            paste_scaled(img, L, x, y + 4 * math.sin(tt * 2 + j), (back(k) if k < 1 else 1) * 1.0, clamp(k * 3) * fade_all)
        if tt >= 9.1:
            k = (tt - 9.1) / .35
            paste_scaled(img, OTHER_TH, OTHER[0] - 10, OTHER[1] - 160, (back(k) if k < 1 else 1) * .85, clamp(k * 3) * fade_all)
        foc = ease((tt - 7.2) / 2.0) * (1 - ease((tt - 10.6) / 1.2))
        z = 1.0 + .008 * tt + .09 * foc
        img = cam(img, z, lerp(W / 2, OTHER[0] - 80, foc), lerp(H / 2 + 60, H / 2 - 30, foc))
        caption(img, tt, -1, "كل شباك منوّر قدامك…", "فاكر إن اللي جواه مرتاح.", y=300, t2=-1, t_out=4.55)
        caption(img, tt, 4.75, "بس ممكن يكون هو كمان", "واقف في البلكونة…", y=300, t2=5.9, t_out=7.35)
        caption(img, tt, 7.55, "بيبص على شباكك…", "وفاكر نفس الحاجة.", y=300, t2=9.15, t_out=10.6)
        caption(img, tt, 10.8, "إنت مش لوحدك", "في السهر ده.", y=300, t2=11.4, t_out=12.45)
    else:
        k = ease((tt - 12.6) / .5)
        img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt)
        yl = YEL_GLOW.copy(); yl.putalpha(yl.getchannel("A").point(lambda v: int(v * (.6 + .3 * math.sin(tt * 3)))))
        img.alpha_composite(yl, (W // 2 - yl.width // 2, 1180 - yl.height // 2))
        paste_scaled(img, END_BUBBLE, W / 2, 1180 + 15 * math.sin(tt * 2.5), back((tt - 12.7) / .5) * 1.15, k)
        caption(img, tt, 12.65, "ابعتها للي", "سهران دلوقتي.", y=720, t2=12.95)
        paste_scaled(img, text_layer("the.unsaid.eg@", F_HANDLE, MUTED + (255,), False), W / 2, 1420, 1, ease((tt - 13.4) / .4))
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

# city night ambience: low traffic hum + soft noise bed
bed = np.convolve(np.random.default_rng(31).standard_normal(n), np.ones(60) / 60, mode="same")
mix += bed * .5 + .03 * np.sin(2 * np.pi * 55 * ta) * (0.6 + 0.4 * np.sin(2 * np.pi * .07 * ta))
for tc in (2.6, 8.2):  # distant car pass
    env = np.exp(-((ta - tc) / .9) ** 2); mix += np.convolve(np.random.default_rng(int(tc * 10)).standard_normal(n), np.ones(25) / 25, mode="same") * env * .6
add(noise(.05, 80, False), 0.05, .5)  # spoon on tea glass
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
for (_, _, _, _, t0, tf) in THOUGHTS: pop(t0); add(whoosh(.35) * .6, tf, .4)
pop(9.1)
for tp in (12.65, 12.95): pop(tp, .25)
for tw in (12.5,): add(WH, tw, .9)
for j, m in enumerate([84, 88, 91, 96]): add(piano(m, 2.0, .12), 10.8 + j * .09)
for j, m in enumerate([84, 88, 91, 96]): add(piano(m, 2.0, .1), 12.6 + j * .09)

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
