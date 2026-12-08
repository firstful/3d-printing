#!/usr/bin/env python3
"""Render how the multicolour source tower was split into single-colour parts.

Left  : assembled model with its ORIGINAL per-triangle colours
Right : the 9 extracted parts, each collapsed to its single print colour
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from analysis import BYNAME, load_mesh

FIL = {1: (255, 221, 21), 2: (0, 120, 191), 3: (197, 44, 24), 4: (0, 120, 191)}
PRINT = {'K30': 1, 'K31': 2, 'K32': 3, 'K33': 3, 'K24': 2, 'K6': 2,
         'K27': 1, 'K26': 2, 'K28': 2}
NAMES = ['K30', 'K31', 'K32', 'K33', 'K24', 'K6', 'K27', 'K26', 'K28']
PRETTY = {'K30': 'K30 (base)', 'K31': 'K31', 'K32': 'K32', 'K33': 'K33',
          'K24': 'K24', 'K6': 'K6', 'K27': 'K27 (slide)', 'K26': 'K26', 'K28': 'K28'}
CNAME = {1: 'yellow', 2: 'blue', 3: 'red', 4: 'blue'}

az, el = np.deg2rad(-35), np.deg2rad(22)
Rz = np.array([[np.cos(az), -np.sin(az), 0], [np.sin(az), np.cos(az), 0], [0, 0, 1]])
Rx = np.array([[1, 0, 0], [0, np.cos(el), -np.sin(el)], [0, np.sin(el), np.cos(el)]])
R = Rx @ Rz
LIGHT = np.array([0.35, -0.2, 0.9]); LIGHT /= np.linalg.norm(LIGHT)


def font(sz):
    try:
        return ImageFont.load_default(size=sz)
    except Exception:
        return ImageFont.load_default()


def part_faces(name, color_mode):
    """Return (Vw, F, face_rgb) in world coords, with optional per-face colours."""
    _, fname, ext, off = BYNAME[name]
    V, F, P = load_mesh(fname)
    Vw = V + np.array(off)
    if color_mode == 'original':
        cols = np.array([FIL[int(p, 16) >> 2] if p != '-' else FIL[ext] for p in P], float)
    else:
        cols = np.tile(np.array(FIL[PRINT[name]], float), (len(F), 1))
    return Vw, F, cols


def draw_mesh(draw, Vw, F, cols, R, scale, off2d):
    p = (R @ Vw.T).T
    v0, v1, v2 = p[F[:, 0]], p[F[:, 1]], p[F[:, 2]]
    n = np.cross(v1 - v0, v2 - v0)
    nl = np.linalg.norm(n, axis=1); nl[nl == 0] = 1
    n = n / nl[:, None]
    shade = 0.45 + 0.55 * np.clip(n @ LIGHT, 0, 1)
    xy = p[:, :2].copy(); xy[:, 1] *= -1
    xy = xy * scale + off2d
    zc = (p[F[:, 0], 2] + p[F[:, 1], 2] + p[F[:, 2], 2]) / 3
    order = np.argsort(zc)
    for i in order:
        c = tuple(int(np.clip(cols[i][k] * shade[i], 0, 255)) for k in range(3))
        draw.polygon([tuple(xy[F[i, 0]]), tuple(xy[F[i, 1]]), tuple(xy[F[i, 2]])], fill=c)


def fit(V_list, w, h, margin=40):
    allv = np.vstack(V_list)
    p = (R @ allv.T).T
    mn, mx = p[:, :2].min(0), p[:, :2].max(0)
    span = np.maximum(mx - mn, 1e-6)
    s = min((w - 2 * margin) / span[0], (h - 2 * margin) / span[1])
    cx, cy = (mn + mx) / 2
    off2d = np.array([w / 2 - cx * s, h / 2 + cy * s])
    return s, off2d


def main():
    W, H = 2400, 1250
    img = Image.new('RGB', (W, H), (250, 250, 250))
    d = ImageDraw.Draw(img)
    d.text((30, 22), "Source (multicolour, per-triangle paint)", fill=(20, 20, 20), font=font(30))

    # ---- left: original assembled ----
    LW = 1120
    parts = {n: part_faces(n, 'original') for n in NAMES}
    s, o = fit([p[0] for p in parts.values()], LW, H - 120, margin=50)
    o = o + np.array([0, 40])
    for n in NAMES:
        Vw, F, c = parts[n]
        draw_mesh(d, Vw, F, c, R, s, o)

    # divider
    d.line([(LW + 20, 40), (LW + 20, H - 20)], fill=(200, 200, 200), width=2)
    d.text((LW + 50, 22), "Extracted: one solid colour per part (one filament per plate)",
           fill=(20, 20, 20), font=font(30))

    # ---- right: 3x3 parts tray ----
    x0, y0 = LW + 45, 80
    cw, ch = (W - x0 - 20) / 3.0, (H - y0 - 20) / 3.0
    for idx, n in enumerate(NAMES):
        r, c = divmod(idx, 3)
        cx0, cy0 = x0 + c * cw, y0 + r * ch
        Vw, F, cols = part_faces(n, 'print')
        # per-cell fit
        p = (R @ Vw.T).T
        mn, mx = p[:, :2].min(0), p[:, :2].max(0)
        span = np.maximum(mx - mn, 1e-6)
        cell_w, cell_h = cw - 20, ch - 60
        s2 = min(cell_w / span[0], cell_h / span[1]) * 0.9
        ccx, ccy = (mn + mx) / 2
        o2 = np.array([cx0 + cw / 2 - ccx * s2, cy0 + (ch - 40) / 2 + ccy * s2])
        draw_mesh(d, Vw, F, cols, R, s2, o2)
        label = f"{PRETTY[n]}  -  {CNAME[PRINT[n]]}"
        d.text((cx0 + 14, cy0 + ch - 34), label, fill=(30, 30, 30), font=font(24))

    img.save('dist/tower_extracted.png')
    print('wrote dist/tower_extracted.png', img.size)


if __name__ == '__main__':
    main()
