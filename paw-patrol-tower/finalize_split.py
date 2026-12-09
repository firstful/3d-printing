#!/usr/bin/env python3
"""Finalise the colour-bisected model.

- loads build/bisect.pkl (one watertight solid per painted colour, local coords)
- adds dowel pegs across the structural tower joints AND across the colour
  split interfaces (the "cut a block, drill, dowel" step)
- keeps only holes that actually remove material from each piece
- exports every piece as a single-colour STL (grouped by colour) + dowels
"""
import os, shutil, pickle, numpy as np, trimesh
from collections import defaultdict
from analysis import BYNAME
from peglib import find_pegs

RH = 2.1; RD = 1.9; DEPTH = 10.0          # structural pegs
CRH = 1.6; CRD = 1.4; CDEPTH = 6.0        # colour-interface pegs
OUT = 'dist/stls'
CNAME = {1: 'yellow', 2: 'blue', 3: 'red', 4: 'blue'}
OBJID = {'K28': 18, 'K26': 16, 'K27': 14, 'K33': 8, 'K31': 4, 'K24': 10,
         'K32': 6, 'K6': 12, 'K30': 2}


def cyl_x(center, length, radius, sections=40):
    c = trimesh.creation.cylinder(radius=radius, height=length, sections=sections)
    c.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
    c.apply_translation(center)
    return c


def load_transform():
    import xml.etree.ElementTree as ET
    NS = '{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}'
    root = ET.parse(os.path.join('inspect/extracted', '3D/3dmodel.model')).getroot()
    rot = {}
    for it in root.find(NS + 'build'):
        oid = int(it.get('objectid'))
        m = [float(x) for x in it.get('transform').split()]
        T = np.eye(4)
        T[:3, 0] = m[0:3]; T[:3, 1] = m[3:6]; T[:3, 2] = m[6:9]; T[:3, 3] = m[9:12]
        rot[oid] = T[:3, :3].copy()
    return {n: rot[i] for n, i in OBJID.items()}


def main():
    store = pickle.load(open('build/bisect.pkl', 'rb'))
    dr = pickle.load(open('build/drilled.pkl', 'rb'))
    report = dr['report']; struct_dowels = dr['dowels']
    ROT = load_transform()

    # piece meshes in assembly coords
    pieces = {}
    for name, cols in store.items():
        off = np.array(BYNAME[name][3])
        for c, dd in cols.items():
            pieces[(name, int(c))] = trimesh.Trimesh(np.array(dd['V']) + off,
                                                     np.array(dd['F']), process=True)

    cand = defaultdict(list)     # (name,c) -> list of (hole, ideal, key)
    dowels = {}                  # key -> mesh

    # 1) structural holes, offered to every piece of that part (filtered later)
    for k, (L, R, (Y, Z), seam) in enumerate(report):
        hL = cyl_x((seam - DEPTH / 2.0, Y, Z), DEPTH + 1.0, RH)
        hR = cyl_x((seam + DEPTH / 2.0, Y, Z), DEPTH + 1.0, RH)
        for (nm, c) in pieces:
            if nm == L:
                cand[(nm, c)].append((hL, np.pi * RH * RH * DEPTH, f's{k}L'))
            if nm == R:
                cand[(nm, c)].append((hR, np.pi * RH * RH * DEPTH, f's{k}R'))
        dowels[f's{k}'] = struct_dowels[k]

    # 2) colour-interface pegs between pieces of the same part
    by_part = defaultdict(list)
    for (nm, c) in pieces:
        by_part[nm].append(c)
    npg = 0
    for name, cs in by_part.items():
        cs = sorted(cs)
        for i in range(len(cs)):
            for j in range(i + 1, len(cs)):
                A = pieces[(name, cs[i])]; B = pieces[(name, cs[j])]
                for p, peg in enumerate(find_pegs(A, B, rh=CRH, rd=CRD, depth=CDEPTH,
                                                  min_grip=2.5, want=1, sep=28,
                                                  verify=False)):
                    key = f'c{name}{cs[i]}{cs[j]}{p}'
                    cand[(name, cs[i])].append((peg['holeA'],
                                               np.pi * CRH * CRH * CDEPTH, key + 'A'))
                    cand[(name, cs[j])].append((peg['holeB'],
                                               np.pi * CRH * CRH * CDEPTH, key + 'B'))
                    dowels[key] = peg['dowel']
                    npg += 1
    print(f"colour-interface peg candidates: {npg}")

    # 3) validate holes per piece, then subtract
    kept_keys = set()
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    summary = []
    for (name, c), m in pieces.items():
        keep = []
        for (h, ideal, key) in cand.get((name, c), []):
            try:
                v = trimesh.boolean.intersection([m, h], engine='manifold').volume
            except Exception:
                v = 0.0
            if v >= 0.35 * ideal:
                keep.append(h); kept_keys.add(key)
        out = trimesh.boolean.difference([m] + keep, engine='manifold') if keep else m
        removed = m.volume - out.volume
        # print orientation + centre on bed
        T = np.eye(4); T[:3, :3] = ROT[name]
        out.apply_transform(T)
        out.apply_translation([-out.centroid[0], -out.centroid[1], -out.bounds[0, 2]])
        folder = os.path.join(OUT, CNAME[c]); os.makedirs(folder, exist_ok=True)
        fn = os.path.join(folder, f'{name}_{CNAME[c]}.stl')
        out.export(fn)
        summary.append((name, c, CNAME[c], len(out.faces), out.volume / 1000,
                        out.is_watertight, removed, len(keep)))
        print(f"  {fn:40s} tris={len(out.faces):7d} vol={out.volume/1000:7.1f} "
              f"wt={out.is_watertight} holes={len(keep)} removed={removed:.0f}mm3")

    # 4) dowels (only pegs whose holes were kept get exported)
    ds = []
    for key, dw in dowels.items():
        if key.startswith('s'):
            ds.append(dw)
        else:
            base = key[:-1]
            if (base + 'A') in kept_keys and (base + 'B') in kept_keys:
                ds.append(dw)
    folder = os.path.join(OUT, 'dowels'); os.makedirs(folder, exist_ok=True)
    # separate dowel cylinders, laid in a row
    x = 0.0
    for cy in ds:
        L = float(cy.extents.max())
        # orient longest axis to Z for printing
        ax = int(cy.extents.argmax())
        T = np.eye(4)
        if ax == 0:
            T[:3, :3] = trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0])
        elif ax == 1:
            T[:3, :3] = trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])
        cy.apply_transform(T)
        L = float(cy.extents.max())
        cy.apply_translation([x, 0, L / 2]); x += 2 * RD + 4
    combo = trimesh.util.concatenate(ds) if ds else None
    if combo is not None:
        combo.apply_translation([-(combo.bounds[0, 0] + combo.bounds[1, 0]) / 2,
                                -(combo.bounds[0, 1] + combo.bounds[1, 1]) / 2, -combo.bounds[0, 2]])
        combo.export(os.path.join(folder, 'Dowels.stl'))
        print(f"  dowels: {len(ds)} exported")
    pickle.dump(summary, open('build/split_summary.pkl', 'wb'))
    pickle.dump({'kept': kept_keys}, open('build/peg_keys.pkl', 'wb'))


if __name__ == '__main__':
    main()
