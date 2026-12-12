"""Reel 02 - LIGHTS ON. The three folded crewnecks in the dark; window-blind light sweeps in and the room fills.
9 s. Usage: python3 reel_02_lights_on.py [preview]"""
import sys, numpy as np, cv2
from PIL import Image
from engine import *

DUR = 9.0
rng = np.random.default_rng(11)
TOP = 285
src = to_lin(np.array(Image.open(f'{ASSETS}/crewnecks_three.jpg').convert('RGB')))
base = place_4x5(src, TOP)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
d = np.array([0.78, 0.62], np.float32); d /= np.linalg.norm(d)
proj = xx * d[0] + yy * d[1]
WARM = np.array([1.0, 0.94, 0.84], np.float32)
FOCUS = (540.0, TOP + 640.0)   # centre of the stack

mark_w = 64; mm = logo_mask(mark_w)
mark = np.zeros((H, W, 4), np.float32)
mx, my = (W - mm.shape[1]) // 2, 150
mark[my:my + mm.shape[0], mx:mx + mm.shape[1], :3] = np.array(IVORY) / 255.0
mark[my:my + mm.shape[0], mx:mx + mm.shape[1], 3] = mm * 0.92
brand = text_layer([('COOPER WEAR', 'BodoniModa.ttf', 15, 500, 11, 0.55, IVORY, 238, 225)])
title = text_layer([('THE CREWNECK COLLECTION', 'BodoniModa.ttf', 36, 500, 28, 0.28, IVORY, 1478, 255)])
cols = text_layer([('BLACK  ·  ICE WHITE  ·  BABY BLUE', 'Jost.ttf', 16, 420, None, 0.42, TRAV, 1533, 255)])
price = text_layer([('750 EGP', 'Jost.ttf', 16, 420, None, 0.42, IVORY, 1578, 230)])
rules = rule_layer(1527, 282, 46)

def zoom(img, s, cx, cy):
    M = np.float32([[s, 0, cx * (1 - s)], [0, s, cy * (1 - s)]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

def frame(t):
    s = 1.10 - 0.08 * ease(t / DUR)              # slow pull-back
    img = zoom(base, s, *FOCUS)
    # blinds: 6 slits, travelling in from the upper left
    env_pos = -300 + 2600 * ease(t / 4.2)
    slits = 0.5 + 0.5 * np.cos(2 * np.pi * (proj - 40 * t) / 150.0)
    slits = np.clip((slits - 0.35) / 0.65, 0, 1) ** 1.6
    env = np.exp(-((proj - env_pos) / 520) ** 2)
    blinds = slits * env
    fill = ramp(t, 3.2, 5.6)
    keep = 0.35 * fill * (0.5 + 0.5 * np.clip(np.cos(2 * np.pi * (proj - 40 * t) / 150.0), -1, 1))  # blinds linger softly
    Ilight = 0.05 + 2.4 * blinds * (1 - fill) + fill * (0.78 + keep)
    lin = img * Ilight[..., None] * WARM
    lin = vignette(lin, 0.35)
    u8 = grain(to_u8(lin), rng, 2.4)
    a = ramp(t, 5.4, 6.6); b = ramp(t, 6.0, 7.2); c = ramp(t, 6.8, 7.8); m = ramp(t, 0.2, 1.4)
    u8 = over(u8, mark, m * 0.95)
    u8 = over(u8, brand, m)
    u8 = over(u8, title, a, dy=(1 - a) * 14, blur=(1 - a) * 4)
    u8 = over(u8, rules, b)
    u8 = over(u8, cols, b, dy=(1 - b) * 10)
    u8 = over(u8, price, c)
    fo = 1 - ramp(t, DUR - 0.35, DUR)
    return (u8 * fo).astype(np.uint8) if fo < 1 else u8

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'preview':
        for t in (0.0, 1.5, 3.0, 8.0):
            Image.fromarray(frame(t)).save(f'out/preview_02_{t:.1f}.jpg', quality=90)
    else:
        e = Encoder('final/reel_02_lights_on.mp4')
        for i in range(int(DUR * FPS)): e.write(frame(i / FPS))
        e.close(); print('done')
