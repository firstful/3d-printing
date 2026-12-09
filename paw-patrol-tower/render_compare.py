#!/usr/bin/env python3
"""Proof render: original multicolour vs. reassembled colour-bisected pieces."""
import pickle, numpy as np, trimesh
from PIL import Image, ImageDraw, ImageFont
from analysis import BYNAME, load_mesh

FIL = {1: (255, 221, 21), 2: (0, 120, 191), 3: (197, 44, 24), 4: (0, 120, 191)}
NAMES = ['K30', 'K31', 'K32', 'K33', 'K24', 'K6', 'K27', 'K26', 'K28']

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


def draw(draw, V, F, cols, s, o):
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
        c = tuple(int(np.clip(cols[i][k] * sh[i], 0, 255)) for k in range(3))
        draw.polygon([tuple(xy[F[i, 0]]), tuple(xy[F[i, 1]]), tuple(xy[F[i, 2]])], fill=c)


def _simp(V, F, n=22000):
    try:
        m = trimesh.Trimesh(V, F, process=False).simplify_quadric_decimation(face_count=n)
        return m.vertices, m.faces
    except Exception:
        return V, F


def original():
    tris = []
    for name in NAMES:
        _, fname, ext, off = BYNAME[name]
        V, F, P = load_mesh(fname)
        Vw = V + np.array(off)
        cols = np.array([FIL[int(p, 16) >> 2] if p != '-' else FIL[ext] for p in P], float)
        tris.append((Vw, F, cols))
    return tris


def bisected(store):
    tris = []
    for name in NAMES:
        off = np.array(BYNAME[name][3])
        for c, dd in store[name].items():
            Vs, Fs = _simp(np.array(dd['V']) + off, np.array(dd['F']))
            tris.append((Vs, Fs, np.tile(np.array(FIL[int(c)], float), (len(Fs), 1))))
    return tris


def main():
    store = pickle.load(open('build/bisect.pkl', 'rb'))
    A = original(); B = bisected(store)
    W, H = 2200, 1150
    img = Image.new('RGB', (W, H), (250, 250, 250))
    d = ImageDraw.Draw(img)
    d.text((30, 20), "Original (per-triangle paint)", fill=(20, 20, 20), font=font(30))
    d.text((W // 2 + 30, 20), "Reassembled from colour-bisected single-colour solids",
           fill=(20, 20, 20), font=font(30))
    half = W // 2
    allv = np.vstack([t[0] for t in A])
    p = (R @ allv.T).T
    mn, mx = p[:, :2].min(0), p[:, :2].max(0)
    span = np.maximum(mx - mn, 1e-6)
    s = min((half - 80) / span[0], (H - 100) / span[1])
    ccx, ccy = (mn + mx) / 2
    for xoff, tris in [(0, A), (half, B)]:
        o = np.array([xoff + half / 2 - ccx * s, H / 2 + 20 + ccy * s])
        for V, F, cols in tris:
            draw(d, V, F, cols, s, o)
    d.line([(half, 40), (half, H - 20)], fill=(200, 200, 200), width=2)
    img.save('dist/tower_color_preserved.png')
    print('wrote dist/tower_color_preserved.png')


if __name__ == '__main__':
    main()
