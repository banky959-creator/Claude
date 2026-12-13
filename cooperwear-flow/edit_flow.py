"""Edit Google Flow clips into finished COOPER WEAR reels.
Works at any input resolution (all positions are defined on a 360x640 grid and scaled).
Usage: python3 edit_flow.py A <clip.mp4> <out.mp4>   (backlit crewneck)
       python3 edit_flow.py B <clip.mp4> <out.mp4>   (built heavy, real logo replaces the AI one)"""
import sys, os, io, subprocess
import numpy as np, cv2, cairosvg
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cooperwear-reels'))
from engine import text_layer, rule_layer, over, IVORY, TRAV, ASSETS, ramp

OW, OH = 1080, 1920


def read(path):
    c = cv2.VideoCapture(path); fps = c.get(cv2.CAP_PROP_FPS); fr = []
    while True:
        ok, f = c.read()
        if not ok: break
        fr.append(f)
    return fr, fps


class Enc:
    def __init__(self, path, fps):
        self.p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                                   '-s', f'{OW}x{OH}', '-r', f'{fps}', '-i', '-', '-c:v', 'libx264', '-preset', 'slow',
                                   '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path], stdin=subprocess.PIPE)
    def write(self, rgb): self.p.stdin.write(np.ascontiguousarray(rgb).tobytes())
    def close(self): self.p.stdin.close(); self.p.wait()


def grade(bgr, rng):
    """Warm highlights, deep blacks, gentle S-curve, fine grain. Returns RGB uint8 at output size."""
    up = cv2.resize(bgr, (OW, OH), interpolation=cv2.INTER_LANCZOS4)
    x = cv2.cvtColor(up, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    x = np.clip((x - 0.02) / 0.98, 0, 1)
    x = x + 0.10 * (x - x * x) * (2 * x - 1)          # mild S-curve
    lum = x.mean(axis=2, keepdims=True)
    x = x * (1 + 0.06 * lum * np.array([1.0, 0.0, -1.2], np.float32))   # warm the highs
    n = rng.normal(0, 2.2, (OH // 2, OW // 2, 1)).astype(np.float32)
    n = cv2.resize(n, (OW, OH))[..., None]
    return np.clip(x * 255 + n, 0, 255).astype(np.uint8)


def logo_mask(width):
    svg = open(os.path.join(ASSETS, 'cw_logo.svg'), 'rb').read()
    big = np.array(Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg, output_width=max(8, width) * 8))).convert('RGBA'))[..., 3]
    m = cv2.resize(big, (width, max(1, big.shape[0] // 8)), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.
    return np.pad(m, 4)


def emboss(img, m, cx, cy):
    """Tonal black embroidery: raised thread catching light from the upper left."""
    h, w = m.shape; X, Y = int(round(cx - w / 2)), int(round(cy - h / 2))
    if X < 0 or Y < 0 or X + w > img.shape[1] or Y + h > img.shape[0]: return img
    reg = img[Y:Y + h, X:X + w].astype(np.float32)
    hi = np.clip(np.roll(np.roll(m, -1, 0), -1, 1) - m, 0, 1)[..., None]
    sh = np.clip(np.roll(np.roll(m, 2, 0), 2, 1) - m, 0, 1)[..., None]
    base = reg.mean((0, 1), keepdims=True)
    M = m[..., None]
    out = reg + M * (0.22 * base + 5) + hi * (0.7 * base + 18) - sh * (0.3 * base + 4)
    img[Y:Y + h, X:X + w] = np.clip(out, 0, 255).astype(np.uint8)
    return img


# ---------------------------------------------------------------- B: built heavy
def edit_B(src, dst):
    fr, fps = read(src); H0, W0 = fr[0].shape[:2]; k = W0 / 360.0
    start = int(round(28 * fps / 24))                         # old text has faded out by here
    fr = fr[start:]
    # track the AI logo: multi-scale template match around a predicted path, then smooth
    t0 = fr[0][int(358 * k):int(388 * k), int(272 * k):int(320 * k)]
    tg = cv2.cvtColor(t0, cv2.COLOR_BGR2GRAY)
    cx0, cy0, w0 = 296 * k, 373 * k, 41 * k
    track = []
    px, py, ps = cx0, cy0, 1.0
    for f in fr:
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY); best = (-1, px, py, ps)
        for s in np.arange(ps - 0.03, ps + 0.035, 0.01):
            t = cv2.resize(tg, None, fx=s, fy=s, interpolation=cv2.INTER_LINEAR)
            th, tw = t.shape
            x0 = int(max(0, px - tw / 2 - 14 * k)); y0 = int(max(0, py - th / 2 - 14 * k))
            win = g[y0:int(py + th / 2 + 14 * k), x0:int(px + tw / 2 + 14 * k)]
            if win.shape[0] < th or win.shape[1] < tw: continue
            r = cv2.matchTemplate(win, t, cv2.TM_CCOEFF_NORMED); _, v, _, loc = cv2.minMaxLoc(r)
            if v > best[0]: best = (v, x0 + loc[0] + tw / 2, y0 + loc[1] + th / 2, s)
        _, px, py, ps = best; track.append((px, py, ps))
    T = np.array(track); n = np.arange(len(T))
    smooth = np.stack([np.polyval(np.polyfit(n, T[:, j], 3), n) for j in range(3)], 1)
    rng = np.random.default_rng(3)
    l1 = text_layer([('BUILT HEAVY.', 'BodoniModa.ttf', 66, 500, 28, 0.16, IVORY, 300, 255)])
    l2 = text_layer([('WORN DAILY.', 'BodoniModa.ttf', 66, 500, 28, 0.16, IVORY, 390, 255)])
    l3 = text_layer([('COOPER WEAR  ·  BLACK  ·  750 EGP', 'Jost.ttf', 18, 420, None, 0.42, TRAV, 462, 255)])
    e = Enc(dst, fps); N = len(fr)
    for i, f in enumerate(fr):
        cx, cy, s = smooth[i]; w = w0 * s
        f = f.copy()
        mask = np.zeros(f.shape[:2], np.uint8)
        cv2.rectangle(mask, (int(cx - w * 0.62), int(cy - w * 0.42)), (int(cx + w * 0.62), int(cy + w * 0.42)), 255, -1)
        # cover the AI logo with real fabric cloned from just left of it, brightness-matched and feathered
        bx0, by0 = int(cx - w * 0.66), int(cy - w * 0.46); bx1, by1 = int(cx + w * 0.66), int(cy + w * 0.46)
        dx = -int(w * 1.5)
        ff = f.astype(np.float32)
        patch = ff[by0:by1, bx0 + dx:bx1 + dx]
        pad = max(2, int(3 * k))
        ring = lambda X0, Y0: np.concatenate([ff[Y0 - pad:Y0, X0:X0 + (bx1 - bx0)].reshape(-1, 3), ff[Y0 + (by1 - by0):Y0 + (by1 - by0) + pad, X0:X0 + (bx1 - bx0)].reshape(-1, 3)])
        patch = patch + (ring(bx0, by0).mean(0) - ring(bx0 + dx, by0).mean(0))
        fm = np.zeros((by1 - by0, bx1 - bx0), np.float32)
        e_ = max(2, int(3 * k)); fm[e_:-e_, e_:-e_] = 1; fm = cv2.GaussianBlur(fm, (0, 0), 1.5 * k)[..., None]
        ff[by0:by1, bx0:bx1] = ff[by0:by1, bx0:bx1] * (1 - fm) + patch * fm
        f = np.clip(ff, 0, 255).astype(np.uint8)
        # real logo, rendered at output resolution for crisp edges
        rgb = grade(f, rng)
        sc = OW / W0
        m = logo_mask(int(round(w * 1.04 * sc)))
        rgb = emboss(rgb, m, cx * sc, cy * sc)
        t = i / fps
        a = ramp(t, 0.1, 0.8); b = ramp(t, 0.9, 1.6); c = ramp(t, N / fps - 2.2, N / fps - 1.4)
        rgb = over(rgb, l1, a, dy=(1 - a) * 18, blur=(1 - a) * 5)
        rgb = over(rgb, l2, b, dy=(1 - b) * 18, blur=(1 - b) * 5)
        rgb = over(rgb, l3, c)
        fo = 1 - ramp(t, N / fps - 0.3, N / fps)
        e.write((rgb * fo).astype(np.uint8) if fo < 1 else rgb)
    e.close()
    return smooth


# ---------------------------------------------------------------- A: backlit crewneck
def edit_A(src, dst):
    fr, fps = read(src); H0, W0 = fr[0].shape[:2]; k = W0 / 360.0
    fr = fr[2:]                                              # frame 0 is the reference photo
    N = len(fr)
    # neck label path (keyframes measured on the 360x640 grid, indices after the cut)
    keys = np.array([[34, 190, 218], [118, 189, 203], [237, 188, 176]], np.float32)
    rng = np.random.default_rng(9)
    yy = np.arange(H0, dtype=np.float32)[:, None, None]
    mark_w = 64; mm = logo_mask(mark_w)[4:-4, 4:-4]
    mark = np.zeros((OH, OW, 4), np.float32)
    mx, my = (OW - mm.shape[1]) // 2, 150
    mark[my:my + mm.shape[0], mx:mx + mm.shape[1], :3] = np.array(IVORY) / 255.0
    mark[my:my + mm.shape[0], mx:mx + mm.shape[1], 3] = mm * 0.92
    brand = text_layer([('COOPER WEAR', 'BodoniModa.ttf', 15, 500, 11, 0.55, IVORY, 238, 225)])
    title = text_layer([('THE CREWNECK.', 'BodoniModa.ttf', 54, 500, 28, 0.18, IVORY, 1430, 255)])
    sub = text_layer([('BLACK  ·  ICE WHITE  ·  BABY BLUE', 'Jost.ttf', 17, 420, None, 0.42, TRAV, 1490, 255)])
    price = text_layer([('750 EGP', 'Jost.ttf', 17, 420, None, 0.42, IVORY, 1535, 230)])
    e = Enc(dst, fps)
    for i, f in enumerate(fr):
        f = f.copy()
        # 1) neck label: find the bright blob near its path and paint it out
        lx = np.interp(i, keys[:, 0], keys[:, 1]) * k; ly = np.interp(i, keys[:, 0], keys[:, 2]) * k
        r = int(22 * k)
        x0, y0 = int(max(0, lx - r)), int(max(0, ly - r))
        win = cv2.cvtColor(f[y0:int(ly + r), x0:int(lx + r)], cv2.COLOR_BGR2GRAY)
        blob = (win > 110).astype(np.uint8)
        if blob.any():
            ncc, lab, st, _ = cv2.connectedComponentsWithStats(blob)
            mask = np.zeros(f.shape[:2], np.uint8)
            for j in range(1, ncc):
                if st[j, cv2.CC_STAT_AREA] < 500 * k * k:
                    mask[y0:y0 + win.shape[0], x0:x0 + win.shape[1]][lab == j] = 255
            if mask.any():
                mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=max(2, int(2 * k)))
                f = cv2.inpaint(f, mask, int(5 * k), cv2.INPAINT_TELEA)
        # 2) light stand under the hem: fade the floor to black below a line that drops as the camera pushes in
        ycut = (520 + 120 * i / (N - 1)) * k
        fade = np.clip((yy - ycut) / (40 * k), 0, 1)
        f = (f.astype(np.float32) * (1 - 0.92 * fade)).astype(np.uint8)
        rgb = grade(f, rng)
        t = i / fps; T = N / fps
        m = ramp(t, 1.0, 2.2); a = ramp(t, T - 3.4, T - 2.4); b = ramp(t, T - 2.8, T - 1.9)
        rgb = over(rgb, mark, m * 0.95); rgb = over(rgb, brand, m)
        rgb = over(rgb, title, a, dy=(1 - a) * 14, blur=(1 - a) * 4)
        rgb = over(rgb, sub, b, dy=(1 - b) * 10); rgb = over(rgb, price, b)
        fo = 1 - ramp(t, T - 0.3, T)
        e.write((rgb * fo).astype(np.uint8) if fo < 1 else rgb)
    e.close()


if __name__ == '__main__':
    which, src, dst = sys.argv[1:4]
    (edit_A if which == 'A' else edit_B)(src, dst)
    print('done', dst)
