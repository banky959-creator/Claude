"""COOPER WEAR reel engine: frame-by-frame motion graphics rendered with numpy, encoded with ffmpeg.
No AI, no paid services. 1080x1920, 30 fps, H.264, silent (add a trending sound in the Instagram app)."""
import io, os, subprocess
import numpy as np, cv2, cairosvg
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, 'assets')
W, H, FPS = 1080, 1920, 30
IVORY = (237, 230, 218); TRAV = (168, 151, 127); ONYX = (15, 14, 13)


def ease(t):  # smoothstep on [0,1]
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def ramp(t, a, b):
    return float(ease((t - a) / (b - a)))


def to_lin(u8): return (u8.astype(np.float32) / 255.0) ** 2.2
def to_u8(lin): return (np.clip(lin, 0, 1) ** (1 / 2.2) * 255 + 0.5).astype(np.uint8)


def logo_mask(width):
    svg = open(os.path.join(ASSETS, 'cw_logo.svg'), 'rb').read()
    big = np.array(Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg, output_width=width * 4))).convert('RGBA'))[..., 3]
    return cv2.resize(big, (width, big.shape[0] // 4), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0


def font(name, size, wght, opsz=None):
    f = ImageFont.truetype(os.path.join(ASSETS, name), size)
    axes = []
    for a in f.get_variation_axes():
        n = a['name'] if isinstance(a['name'], str) else a['name'].decode()
        n = n.lower()
        axes.append(opsz if (n.startswith('optical') and opsz) else wght if n.startswith('weight') else a['default'])
    f.set_variation_by_axes(axes); return f


def text_layer(lines, K=2):
    """lines: list of (text, fontfile, size, wght, opsz, tracking, rgb, y_baseline, alpha255).
    Returns a premultiplied-ready float RGBA layer (H,W,4) in sRGB 0..1."""
    ov = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for text, ff, size, wght, opsz, track, rgb, y, a in lines:
        f = font(ff, size * K, wght, opsz)
        ws = [d.textlength(c, font=f) for c in text]; sp = track * f.size
        tot = sum(ws) + sp * (len(text) - 1); x = W * K / 2 - tot / 2
        for c, wd in zip(text, ws):
            d.text((x, y * K), c, font=f, fill=tuple(rgb) + (a,), anchor='ls'); x += wd + sp
    ov = ov.resize((W, H), Image.LANCZOS)
    return np.array(ov).astype(np.float32) / 255.0


def rule_layer(y, half_gap, length, rgb=TRAV, alpha=0.8):
    lay = np.zeros((H, W, 4), np.float32)
    for side in (-1, 1):
        x0 = int(W / 2 + side * half_gap); x1 = int(x0 + side * length)
        lay[y:y + 1, min(x0, x1):max(x0, x1), :3] = np.array(rgb) / 255.0
        lay[y:y + 1, min(x0, x1):max(x0, x1), 3] = alpha
    return lay


def over(base_u8, layer, opacity=1.0, dy=0, blur=0.0):
    """Composite a text layer onto a uint8 frame with opacity, vertical drift and blur-in."""
    if opacity <= 0.001: return base_u8
    lay = layer
    if dy: lay = np.roll(lay, int(round(dy)), axis=0)
    if blur > 0.3:
        lay = cv2.GaussianBlur(lay, (0, 0), blur)
    a = lay[..., 3:4] * opacity
    out = base_u8.astype(np.float32) / 255.0 * (1 - a) + lay[..., :3] * a
    return (out * 255 + 0.5).astype(np.uint8)


def grain(u8, rng, amt=3.0):
    n = rng.normal(0, amt, (H // 2, W // 2, 1)).astype(np.float32)
    n = cv2.resize(n, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    return np.clip(u8.astype(np.float32) + n, 0, 255).astype(np.uint8)


VIG = None
def vignette(lin, strength=0.35):
    global VIG
    if VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
        VIG = (1 - strength * np.clip(r, 0, 1.4) ** 2)[..., None].astype(np.float32)
    return lin * VIG


class Encoder:
    def __init__(self, path):
        self.p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                                   '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'slow',
                                   '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path],
                                  stdin=subprocess.PIPE)
    def write(self, u8): self.p.stdin.write(np.ascontiguousarray(u8).tobytes())
    def close(self): self.p.stdin.close(); self.p.wait()


def place_4x5(img_lin, top=285):
    """Put a 1080x1350 image on a 9:16 canvas, feathering its top and bottom into onyx."""
    canvas = np.empty((H, W, 3), np.float32)
    on = to_lin(np.array(ONYX, np.uint8))
    canvas[:] = on
    h = img_lin.shape[0]
    canvas[top:top + h] = img_lin
    f = 140
    for i in range(f):
        a = ease(i / f)
        canvas[top + i] = img_lin[i] * a + on * (1 - a)
        canvas[top + h - 1 - i] = img_lin[h - 1 - i] * a + on * (1 - a)
    return canvas
