#!/usr/bin/env python3
"""Peg drilling for the two validated structural joints of the tower.

The joints are vertical seams: two thick slabs meeting at X ~ -125 with a
1-2 mm glue gap. We scan the seam for spots where BOTH parts have solid
material at least ~8 mm deep, pick two well-separated spots per joint, drill
blind holes, and verify (by boolean volume) that material is really removed.

  K26-K28 : K28 on -X side, K26 on +X side
  K24-K6  : K24 on -X side, K6  on +X side
"""
import numpy as np, trimesh, pickle, pymeshfix
from analysis import assembled

RH = 2.1       # hole radius
RD = 1.9       # dowel radius (0.2 mm radial clearance for glue)
DEPTH = 10.0   # blind-hole depth each side (from seam plane)
MIN_ENGAGE = 6.0   # require >= this much real solid grip per side (mm)
PEG_SEP = 45.0     # min distance between two pegs of a joint (mm)

# (left part on -X, right part on +X, Y range, Z range,
#  X scan window for run analysis)
JOINTS = [
    ('K28', 'K26', (-300, -160), (-50, 150), (-165, -85)),
    ('K24', 'K6',  (-250, -160), (275, 433), (-165, -75)),
]


def repair(m):
    if m.is_volume:
        return m
    mf = pymeshfix.MeshFix(m.vertices, m.faces)
    mf.repair()
    return trimesh.Trimesh(mf.points, mf.faces, process=True)


def x_runs(mesh, Y, Z, x0, x1, step=1.0):
    xs = np.arange(x0, x1, step)
    pts = np.stack([xs, np.full_like(xs, Y), np.full_like(xs, Z)], 1)
    ins = mesh.contains(pts)
    out, s = [], None
    for i, v in enumerate(ins):
        if v and s is None:
            s = xs[i]
        if not v and s is not None:
            out.append((s, xs[i - 1])); s = None
    if s is not None:
        out.append((s, xs[-1]))
    return out


def cyl_x(center, length, radius, sections=64):
    c = trimesh.creation.cylinder(radius=radius, height=length, sections=sections)
    c.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
    c.apply_translation(center)
    return c


def find_spots(nL, nR, yr, zr, win, step=5):
    spots = []  # (engagement, Y, Z, seam_x)
    for Y in range(yr[0], yr[1], step):
        for Z in range(zr[0], zr[1], step):
            rl = x_runs(nL, Y, Z, *win)
            rr = x_runs(nR, Y, Z, *win)
            for (l0, l1) in rl:
                for (r0, r1) in rr:
                    gap = r0 - l1
                    if -1.0 <= gap <= 3.0 and (l1 - l0) >= 8 and (r1 - r0) >= 8:
                        eng = min(l1 - l0, r1 - r0)
                        spots.append((eng, Y, Z, (l1 + r0) / 2.0))
    return spots


def pick_two(spots):
    """Greedily pick up to two well-separated, highly-engaged spots."""
    spots = sorted(spots, key=lambda s: -s[0])
    chosen = []
    for s in spots:
        if all((s[1] - c[1]) ** 2 + (s[2] - c[2]) ** 2 >= PEG_SEP ** 2 for c in chosen):
            chosen.append(s)
        if len(chosen) == 2:
            break
    return chosen


def main():
    names = ['K28', 'K26', 'K24', 'K6']
    parts = {n: repair(assembled(n, local=False)[0]) for n in names}
    for n, m in parts.items():
        print(f"{n}: is_volume={m.is_volume} vol={m.volume/1000:.2f}cm3 watertight={m.is_watertight}")

    holes, dowels, report = {}, [], []
    for L, R, yr, zr, win in JOINTS:
        nL, nR = parts[L], parts[R]
        spots = find_spots(nL, nR, yr, zr, win)
        print(f"\n{L}-{R}: {len(spots)} candidate spots")
        accepted = []
        for (eng, Y, Z, seam) in sorted(spots, key=lambda s: -s[0]):
            if len(accepted) == 2:
                break
            if any((Y - a[0]) ** 2 + (Z - a[1]) ** 2 < PEG_SEP ** 2 for a in accepted):
                continue
            hL = cyl_x((seam - DEPTH / 2.0, Y, Z), DEPTH + 1.0, RH)
            hR = cyl_x((seam + DEPTH / 2.0, Y, Z), DEPTH + 1.0, RH)
            remL = trimesh.boolean.intersection([nL, hL], engine='manifold').volume
            remR = trimesh.boolean.intersection([nR, hR], engine='manifold').volume
            engL = remL / (np.pi * RH * RH)
            engR = remR / (np.pi * RH * RH)
            ok = engL >= MIN_ENGAGE and engR >= MIN_ENGAGE
            print(f"  Y={Y} Z={Z} seam={seam:.1f}: grip {L} {engL:.1f}mm  "
                  f"{R} {engR:.1f}mm  {'OK' if ok else 'reject'}")
            if not ok:
                continue
            accepted.append((Y, Z, seam))
            holes.setdefault(L, []).append(hL)
            holes.setdefault(R, []).append(hR)
            # dowel spans 0.8*DEPTH into each part
            p1 = seam - 0.8 * DEPTH
            p2 = seam + 0.8 * DEPTH
            dowels.append(cyl_x(((p1 + p2) / 2.0, Y, Z), (p2 - p1), RD))
            report.append((L, R, (Y, Z), round(seam, 2)))
        print(f"  accepted {len(accepted)} peg(s) for {L}-{R}")

    drilled = {}
    for n, m in parts.items():
        out = (trimesh.boolean.difference([m] + holes[n], engine='manifold')
               if holes.get(n) else m)
        print(f"{n}: holes={len(holes.get(n, []))} watertight={out.is_watertight} "
              f"vol={out.volume/1000:.2f}")
        drilled[n] = out

    pickle.dump({'drilled': drilled, 'dowels': dowels, 'rh': RH, 'rd': RD,
                 'report': report, 'base_vol': {n: parts[n].volume for n in parts}},
                open('build/drilled.pkl', 'wb'))
    print(f"\nPEGS: {len(report)}  DOWELS: {len(dowels)}")


if __name__ == '__main__':
    main()
