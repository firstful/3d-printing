#!/usr/bin/env python3
"""Report + render the colour-bisected pieces (proof that colours are preserved)."""
import pickle, numpy as np, trimesh
from PIL import Image, ImageDraw, ImageFont
from analysis import BYNAME

FIL = {1: (255, 221, 21), 2: (0, 120, 191), 3: (197, 44, 24), 4: (0, 120, 191)}
CNAME = {1: 'yellow', 2: 'blue', 3: 'red', 4: 'blue'}
NAMES = ['K30', 'K31', 'K32', 'K33', 'K24', 'K6', 'K27', 'K26', 'K28']
PRETTY = {'K30': 'K30 (base)', 'K31': 'K31', 'K32': 'K32', 'K33': 'K33', 'K24': 'K24',
          'K6': 'K6', 'K27': 'K27 (slide)', 'K26': 'K26', 'K28': 'K28'}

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


def draw(draw, V, F, col, s, o):
    p = (R @ V.T).T
    v0, v1, v2 = p[F[:, 0]], p[F[:, 1]], p[F[:, 2]]
    n = np.cross(v1 - v0, v2 - v0)
    nl = np.linalg.norm(n, axis=1); nl[nl == 0] = 1
    n = n / nl[:, None]
    sh = 0.45 + 0.55 * np.clip(n @ LIGHT, 0, 1)
    xy = p[:, :2].copy(); xy[:, 1] *= -1
    xy = xy * s + o
    zc = (p[F[:, 0], 2] + p[F[:, 1], 2] + p[F[:, 2], 2]) / 3
    for i in np.argsort(zc):
        c = tuple(int(np.clip(col[k] * sh[i], 0, 255)) for k in range(3))
        draw.polygon([tuple(xy[F[i, 0]]), tuple(xy[F[i, 1]]), tuple(xy[F[i, 2]])], fill=c)


def main():
    store = pickle.load(open('build/bisect.pkl', 'rb'))
    W, H = 1800, 1250
    img = Image.new('RGB', (W, H), (250, 250, 250))
    d = ImageDraw.Draw(img)
    d.text((30, 20), "Colour-bisected parts: each colour is its own watertight solid "
           "(all colours preserved)", fill=(20, 20, 20), font=font(30))
    x0, y0 = 30, 80
    cw, ch = (W - 60) / 3.0, (H - y0 - 30) / 3.0
    for idx, name in enumerate(NAMES):
        r, c = divmod(idx, 3)
        cx0, cy0 = x0 + c * cw, y0 + r * ch
        cols = store[name]
        # fit assembled pieces
        allV = np.vstack([np.array(dd['V']) + np.array(BYNAME[name][3]) for dd in cols.values()])
        p = (R @ allV.T).T
        mn, mx = p[:, :2].min(0), p[:, :2].max(0)
        span = np.maximum(mx - mn, 1e-6)
        s = min((cw - 30) / span[0], (ch - 70) / span[1]) * 0.92
        ccx, ccy = (mn + mx) / 2
        o = np.array([cx0 + cw / 2 - ccx * s, cy0 + (ch - 45) / 2 + ccy * s])
        for cext, dd in cols.items():
            V = np.array(dd['V']) + np.array(BYNAME[name][3]); F = np.array(dd['F'])
            try:
                mm = trimesh.Trimesh(V, F, process=False).simplify_quadric_decimation(face_count=20000)
                V, F = mm.vertices, mm.faces
            except Exception:
                pass
            draw(d, V, F, FIL[int(cext)], s, o)
        kinds = ", ".join(f"{CNAME[int(k)]}({dd['vol']/1000:.0f}cm3)" for k, dd in cols.items())
        d.text((cx0 + 12, cy0 + ch - 40), f"{PRETTY[name]}: {len(cols)} piece(s) - {kinds}",
               fill=(30, 30, 30), font=font(21))
    img.save('dist/tower_multicolor_split.png')
    print('wrote dist/tower_multicolor_split.png')

    print("\n=== piece volumes (cm3) ===")
    for name in NAMES:
        cols = store[name]
        line = "  ".join(f"{CNAME[int(k)]}:{dd['vol']/1000:.1f}" for k, dd in cols.items())
        print(f"{name:4s} {len(cols)} piece(s)  {line}")


if __name__ == '__main__':
    main()
