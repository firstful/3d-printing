#!/usr/bin/env python3
"""Bisect a part into single-colour solids by volume partition.

Each part is a solid with per-triangle painted colours. We voxelise the solid,
assign every interior point to the colour of its nearest painted surface
region (so the split follows exactly where the paint starts/stops), then
extract one watertight mesh per colour with marching cubes.
"""
import numpy as np, trimesh
from trimesh.voxel import ops
from analysis import BYNAME, load_mesh

PAD = 2


def part_color_faces(name):
    _, fname, ext, off = BYNAME[name]
    V, F, P = load_mesh(fname)
    cols = np.array([int(p, 16) >> 2 if p != '-' else ext for p in P], int)
    return V.astype(float), F.astype(int), cols


def solid_mesh(name):
    """Watertight solid for occupancy tests (colours are separate)."""
    V, F, C = part_color_faces(name)
    m = trimesh.Trimesh(V, F, process=False)
    if m.is_watertight and m.is_volume:
        return m
    comps = m.split(only_watertight=False)
    keep = [c for c in comps if c.is_watertight and abs(c.volume) > 1.0]
    if keep:
        m2 = trimesh.util.concatenate(keep)
        if m2.is_watertight:
            return m2
    import pymeshfix
    mf = pymeshfix.MeshFix(m.vertices, m.faces)
    mf.repair()
    return trimesh.Trimesh(mf.points, mf.faces, process=True)


def color_points(V, F, C, pitch):
    """Representative surface points weighted by triangle area."""
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    n = np.clip(np.rint(area / (pitch * pitch)).astype(int), 1, 60)
    cent = (a + b + c) / 3.0
    return np.repeat(cent, n, axis=0), np.repeat(C, n)


def bisect(name, pitch=1.0, min_vol=300.0):
    V, F, C = part_color_faces(name)
    colnames = np.unique(C)
    print(f"  {name}: {len(F)} faces, colours {colnames.tolist()}")
    sm = solid_mesh(name)
    vg = sm.voxelized(pitch).fill()
    mask = vg.matrix
    origin = vg.bounds[0]
    indices = np.column_stack(np.nonzero(mask))
    centers = origin + (indices + 0.5) * pitch
    print(f"    grid {mask.shape} inside={len(centers)} ({len(centers)*pitch**3/1000:.1f}cm3)")

    S, Sc = color_points(V, F, C, pitch)
    from scipy.spatial import cKDTree
    _, idx = cKDTree(S).query(centers, k=1, workers=-1)
    vcol = Sc[idx]

    out = {}
    for c in np.unique(vcol):
        cm = np.zeros_like(mask)
        cm[indices[:, 0], indices[:, 1], indices[:, 2]] = (vcol == c)
        mesh = ops.matrix_to_marching_cubes(np.pad(cm, PAD), pitch=pitch)
        mesh.apply_translation(origin - PAD * pitch)
        mesh.fix_normals()
        if mesh.volume < 0:
            mesh.invert()
        comps = [x for x in mesh.split(only_watertight=False) if x.volume > min_vol]
        if not comps:
            continue
        mesh = trimesh.util.concatenate(comps)
        out[int(c)] = mesh
        print(f"    ext{c}: vol={mesh.volume/1000:7.1f}cm3 tris={len(mesh.faces)} "
              f"watertight={mesh.is_watertight} bodies={len(comps)}")
    tot = sum(m.volume for m in out.values()) / 1000
    print(f"    total {tot:.1f}cm3  (solid {sm.volume/1000:.1f}cm3)")
    return out


if __name__ == '__main__':
    import sys, time
    for name in sys.argv[1:] or ['K27']:
        t = time.time()
        bisect(name)
        print(f"  {name} done in {time.time()-t:.1f}s")
