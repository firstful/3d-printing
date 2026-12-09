#!/usr/bin/env python3
"""Bisect every part into single-colour solids and cache the result."""
import pickle, numpy as np, trimesh, time, os
from bisect_colors import bisect, part_color_faces

PARTS = ['K30', 'K31', 'K32', 'K33', 'K24', 'K6', 'K27', 'K26', 'K28']
TARGET = 10**9   # no decimation: decimation broke watertightness / thin hole regions


def pitch_for(name):
    V, F, C = part_color_faces(name)
    span = float((V.max(0) - V.min(0)).max())
    return max(0.85, round(span / 210.0, 2))


def decimate(m, target=TARGET):
    if len(m.faces) <= target:
        return m
    d = m.simplify_quadric_decimation(face_count=target)
    d.fix_normals()
    if d.volume < 0:
        d.invert()
    return d


def main():
    store = {}
    for name in PARTS:
        t = time.time()
        p = pitch_for(name)
        print(f"=== {name} pitch={p} ===", flush=True)
        res = bisect(name, pitch=p)
        store[name] = {}
        for c, m in res.items():
            md = decimate(m)
            store[name][int(c)] = {'V': md.vertices, 'F': md.faces,
                                   'vol': float(m.volume)}
            print(f"    ext{c}: {len(m.faces)} -> {len(md.faces)} faces", flush=True)
        os.makedirs('build', exist_ok=True)
        with open('build/bisect.pkl', 'wb') as f:
            pickle.dump(store, f)
        print(f"  {name} done {time.time()-t:.0f}s", flush=True)
    print("ALL DONE")


if __name__ == '__main__':
    main()
