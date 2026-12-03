# [SHORT] Reel: "حاطط السماعات… ومفيش حاجة شغالة؟" (setting: metro window at night) — 1080x1920, 30fps, 8s, constant motion + music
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



# ---------- world: metro car at night, window with city lights streaking past ----------
END_T = 6.3
WX0, WY0, WX1, WY1 = 70, 520, 1010, 1130      # window
rng2 = np.random.default_rng(21)
STREAKS = [(rng2.uniform(0, 3000), rng2.uniform(WY0 + 20, WY1 - 20), rng2.uniform(80, 340), rng2.uniform(2, 7),
            [(245, 185, 66), (255, 240, 210), (150, 190, 255), (235, 120, 90)][rng2.integers(0, 4)], rng2.uniform(.6, 1.4)) for _ in range(46)]
BLDG = [(rng2.uniform(0, 2400), rng2.uniform(120, 420), rng2.uniform(90, 220)) for _ in range(16)]
SPEED = 1400  # px/s of outside world

def sway(tt): return 6 * math.sin(tt * 2.3) + 2 * math.sin(tt * 7.1)

def window_outside(img, tt):
    d = ImageDraw.Draw(img)
    d.rectangle([WX0, WY0, WX1, WY1], fill=(12, 17, 38))
    # far buildings (slow parallax)
    for (bx, bh, bw) in BLDG:
        x = WX1 - ((bx + tt * SPEED * .25) % 2400) + 300
        d.rectangle([x, WY1 - bh, x + bw, WY1], fill=(20, 26, 52))
        for wy in range(int(WY1 - bh + 20), WY1 - 20, 46):
            for wx in range(int(x + 16), int(x + bw - 16), 40):
                if (int(wx * 7 + wy * 3 + bx)) % 5 == 0: d.rectangle([wx, wy, wx + 14, wy + 18], fill=(170, 140, 70))
    # light streaks (fast)
    st = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
    for (sx, sy, ln, th, col, sp) in STREAKS:
        x = WX1 + 200 - ((sx + tt * SPEED * sp) % 3000)
        sd.line([x, sy, x + ln, sy], fill=col + (230,), width=int(th))
    img.alpha_composite(st.filter(ImageFilter.GaussianBlur(3)))
    img.alpha_composite(st)
    # tunnel pillars whipping past
    d = ImageDraw.Draw(img)
    for k in range(3):
        x = WX1 + 100 - ((k * 700 + tt * SPEED * 1.6) % 2100)
        d.rectangle([x, WY0, x + 46, WY1], fill=(8, 10, 22))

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

def standing(d, x, y, col, tt, r=60):
    d.ellipse([x - r, y - r, x + r, y + r], fill=(18, 22, 44), outline=col, width=8)
    for ox in (-20, 20):  # looking toward the seated figure (right)
        d.ellipse([x + ox + 14 - 7, y - 8 - 8, x + ox + 14 + 7, y - 8 + 8], fill=col)
    neck = y + r
    d.line([x, neck, x, neck + 300], fill=col, width=9)
    d.line([x, neck + 50, x + 20, y - 230], fill=col, width=9)           # arm up to the strap
    d.line([x, neck + 50, x + 90 + 15 * math.sin(tt * 6), neck + 150], fill=col, width=9)  # gesturing while talking
    d.line([x, neck + 300, x - 55, neck + 560], fill=col, width=9)
    d.line([x, neck + 300, x + 55, neck + 560], fill=col, width=9)

def metro(tt):
    sw = sway(tt)
    img = Image.new("RGBA", (W, H), (14, 17, 34, 255)); d = ImageDraw.Draw(img)
    window_outside(img, tt)
    d = ImageDraw.Draw(img)
    # reflection of the seated figure in the glass (faint)
    refl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); rd = ImageDraw.Draw(refl)
    rx, ry = 600 + sw * .6, 880
    rd.ellipse([rx - 60, ry - 60, rx + 60, ry + 60], outline=(200, 210, 240, 60), width=7)
    rd.line([rx, ry + 60, rx, ry + 260], fill=(200, 210, 240, 45), width=8)
    img.alpha_composite(refl.filter(ImageFilter.GaussianBlur(2)))
    d = ImageDraw.Draw(img)
    # window frame
    d.rounded_rectangle([WX0 - 18, WY0 - 18, WX1 + 18, WY1 + 18], 34, outline=(46, 54, 86), width=22)
    d.line([(WX0 + WX1) // 2, WY0, (WX0 + WX1) // 2, WY1], fill=(46, 54, 86), width=14)
    # ceiling rail + swaying straps
    d.rectangle([0, 0, W, 150], fill=(10, 12, 26))
    d.line([0, 470, W, 470], fill=(70, 78, 110), width=10)
    for sx in (140, 380, 620, 860):
        a = math.radians(8 * math.sin(tt * 2.3 + .4))
        ex, ey = sx + 90 * math.sin(a), 470 + 90 * math.cos(a)
        d.line([sx, 470, ex, ey], fill=(70, 78, 110), width=6)
        d.ellipse([ex - 22, ey - 4, ex + 22, ey + 40], outline=(90, 98, 130), width=6)
    # bench + floor
    d.rectangle([0, 1520, W, 1600], fill=(40, 48, 84))
    d.rectangle([0, 1600, W, 1700], fill=(24, 28, 50))
    d.rectangle([0, 1700, W, H], fill=(10, 11, 22))
    # neighbour standing at the left, talking
    standing(d, 170 + sw * .8, 760, (150, 158, 185), tt)
    # seated figure, phone, earphones
    x, y = 610 + sw, 1150
    stick(d, x, y, WHITE, look_down=1.0)
    px, py = x, y + 66 + 220
    gl = PHONE_GLOW.copy(); gl.putalpha(gl.getchannel("A").point(lambda v: int(v * .7)))
    img.alpha_composite(gl, (int(px - gl.width / 2), int(py - gl.height / 2)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([px - 40, py - 62, px + 40, py + 62], 12, fill=(20, 24, 40), outline=(200, 210, 240), width=4)
    d.rectangle([px - 30, py - 50, px + 30, py + 50], fill=(70, 100, 190))
    # earbud wires: from each ear down to the phone
    for side in (-1, 1):
        ex_, ey_ = x + side * 64, y + 10
        d.ellipse([ex_ - 13, ey_ - 13, ex_ + 13, ey_ + 13], fill=(245, 245, 250))
        d.line([(ex_, ey_ + 10), (ex_ + side * 12, y + 110), (x + side * 8, y + 170), (px, py + 62)], fill=(230, 230, 240), width=4, joint="curve")
    # neighbour's speech bubble (unanswered)
    if 1.0 < tt < 3.4:
        k = back((tt - 1.0) / .35); fa = 1 - ease((tt - 3.1) / .3)
        dots = Image.new("RGBA", (230, 130), (0, 0, 0, 0)); bd = ImageDraw.Draw(dots)
        bd.rounded_rectangle([10, 10, 220, 100], 40, fill=(38, 46, 78, 255))
        bd.polygon([(40, 95), (30, 128), (80, 98)], fill=(38, 46, 78, 255))
        for j in range(3):
            v = int(150 + 100 * (.5 + .5 * math.sin(tt * 8 - j)))
            bd.ellipse([55 + j * 50, 45, 75 + j * 50, 65], fill=(v, v, v + 5 if v < 250 else 255))
        paste_scaled(img, dots, 300 + sw * .8, 610, k, fa)
    return img

def player_card(tt):
    """music player that is not playing anything: 0:00, paused."""
    cw, ch = 760, 330
    im = Image.new("RGBA", (cw + 40, ch + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([20, 20, 20 + cw, 20 + ch], 44, fill=(26, 32, 62, 245), outline=(80, 96, 160), width=3)
    # album art placeholder
    d.rounded_rectangle([cw - 190, 60, cw - 10, 240], 24, fill=(40, 50, 92))
    nc = (90, 104, 160)
    d.ellipse([cw - 140, 170, cw - 100, 205], fill=nc); d.ellipse([cw - 80, 155, cw - 40, 190], fill=nc)
    d.line([cw - 102, 188, cw - 102, 95], fill=nc, width=9); d.line([cw - 42, 173, cw - 42, 80], fill=nc, width=9)
    d.line([cw - 102, 95, cw - 42, 80], fill=nc, width=14)
    T(d, (cw - 230, 80), "مفيش حاجة شغالة", F_NAME, WHITE, anchor="ra")
    T(d, (cw - 230, 150), "—", F_SMALL, MUTED, anchor="ra")
    # progress bar stuck at 0 with blinking head
    d.rounded_rectangle([70, 285, cw - 30, 295], 5, fill=(60, 70, 110))
    a = 255 if (tt * 2) % 1 < .6 else 90
    d.ellipse([58, 278, 82, 302], fill=YELLOW + (a,))
    d.text((70, 312), "0:00", font=F_SMALL, fill=MUTED, anchor="la")
    d.text((cw - 30, 312), "0:00", font=F_SMALL, fill=MUTED, anchor="ra")
    # big play button (= paused)
    d.ellipse([90, 120, 210, 240], fill=YELLOW)
    d.polygon([(135, 150), (135, 210), (185, 180)], fill=(20, 24, 44))
    return im

def headphones_icon(size=200):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.arc([20, 20, size - 20, size + 10], 180, 360, fill=YELLOW + (255,), width=18)
    d.rounded_rectangle([8, size * .5, 58, size * .9], 18, fill=YELLOW + (255,))
    d.rounded_rectangle([size - 58, size * .5, size - 8, size * .9], 18, fill=YELLOW + (255,))
    return im
HP = headphones_icon()

_sc = np.zeros((560, W, 4), np.uint8); _sc[:, :, :3] = (8, 10, 22)
_sc[:, :, 3] = (235 * np.clip(1.15 - np.linspace(0, 1, 560), 0, 1) ** 1.4).astype(np.uint8)[:, None]
SCRIM = Image.fromarray(_sc, "RGBA")

def frame(i):
    tt = i / FPS
    if tt < END_T:
        img = metro(tt)
        zk = ease((tt - 3.4) / 1.0)
        z = 1.0 + .03 * ease(tt / 3.4) + .35 * zk
        img = cam(img, z, W / 2 + 40 * zk, H / 2 + 330 * zk)
        img = img.convert("RGBA"); img.alpha_composite(SCRIM)
        if tt > 3.6:
            k = (tt - 3.6) / .35
            paste_scaled(img, player_card(tt), W / 2, 1180, back(k) if k < 1 else 1 + .01 * math.sin(tt * 4), clamp(k * 3) * (1 - ease((tt - 6.0) / .25)))
        caption(img, tt, -1, "حاطط السماعات…", "ومفيش حاجة شغالة؟", y=270, t2=-1, t_out=3.45)
        caption(img, tt, 3.55, "بس عشان", "محدش يكلمك.", y=270, t2=4.3, t_out=6.1)
    else:
        k = ease((tt - END_T) / .35)
        img = BASE.copy(); d = ImageDraw.Draw(img); stars(d, tt)
        yl = YEL_GLOW.copy(); yl.putalpha(yl.getchannel("A").point(lambda v: int(v * (.6 + .3 * math.sin(tt * 3)))))
        img.alpha_composite(yl, (W // 2 - yl.width // 2, 1150 - yl.height // 2))
        paste_scaled(img, HP, W / 2, 1150 + 12 * math.sin(tt * 3), back((tt - END_T) / .4), k)
        caption(img, tt, END_T, "لو إنت كمان…", "اكتب «أنا» في الكومنتات.", y=700, t2=END_T + .2)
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


# metro: low rumble, rail clacks, brief chime of a neighbour talking (muffled)
rum = np.convolve(np.random.default_rng(41).standard_normal(n), np.ones(220) / 220, mode="same")
mix += rum * 6 * (.8 + .2 * np.sin(2 * np.pi * .7 * ta)) * np.clip((END_T + .2 - ta) / .4, 0, 1)
for k in range(9):
    tc = .35 + k * .68
    if tc < END_T: add(noise(.05, 60, False), tc, .35); add(noise(.05, 60, False), tc + .12, .25)
bed = np.convolve(np.random.default_rng(31).standard_normal(n), np.ones(60) / 60, mode="same"); mix += bed * .2
def pop(tp, g=.22):
    tq = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * (600 + 900 * tq / .12) * tq) * np.exp(-tq * 30), tp, g)
pop(3.55, .18); pop(4.6, .18)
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
