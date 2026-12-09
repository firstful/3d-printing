#!/usr/bin/env python3
"""Generic dowel-pegging between two solid pieces that abut along an interface.

Finds interface points, drills a blind hole into each side along the local
surface normal, verifies that real material is removed from BOTH pieces, and
returns the hole cylinders plus a dowel that spans them.
"""
import numpy as np, trimesh


def cyl(center, axis, length, radius, sections=40):
    axis = axis / np.linalg.norm(axis)
    c = trimesh.creation.cylinder(radius=radius, height=length, sections=sections)
    v = np.cross(np.array([0, 0, 1.0]), axis); s = np.linalg.norm(v)
    if s > 1e-9:
        c.apply_transform(trimesh.transformations.rotation_matrix(
            np.arctan2(s, axis @ np.array([0, 0, 1.0])), v / s))
    c.apply_translation(center)
    return c


def thickness(mesh, origin, direction, maxd=80):
    loc, _, _ = mesh.ray.intersects_location([origin + 1e-3 * direction], [direction],
                                             multiple_hits=True)
    if len(loc) == 0:
        return maxd
    return float(np.linalg.norm(loc - origin, axis=1).min())


def interface_seeds(A, B, tol=1.2, sep=25, max_cand=12):
    # Sample both surfaces; use KDTree to find near-interface points (avoids
    # trimesh.proximity.closest_point, which allocates a huge (n_faces*n_pts,3) array).
    rng = np.random.default_rng(0)
    n = 3000
    va = A.vertices
    vb = B.vertices
    if len(va) > n:
        va = va[rng.choice(len(va), n, replace=False)]
    if len(vb) > n:
        vb = vb[rng.choice(len(vb), n, replace=False)]
    from scipy.spatial import cKDTree
    tb = cKDTree(vb)
    dist, _ = tb.query(va, k=1, workers=1)
    idx = np.where(dist < dist.min() + tol)[0]
    P = va[idx]
    if len(P) < 8:
        return []
    t = cKDTree(P)
    dens = np.array([len(t.query_ball_point(p, 10.0)) for p in P])
    out = []
    for i in np.argsort(-dens):
        if all(np.linalg.norm(P[i] - s) > sep for s in out):
            out.append(P[i])
        if len(out) >= max_cand:
            break
    return out


def find_pegs(A, B, rh=1.6, rd=1.4, depth=6.0, min_grip=2.5, want=2, sep=25,
              verify=True):
    """Return list of dicts with holeA, holeB, dowel, grip."""
    seeds = interface_seeds(A, B, sep=sep)
    pegs = []
    accepted = []
    for seed in seeds:
        if len(pegs) >= want:
            break
        if any(np.linalg.norm(seed - a) < sep for a in accepted):
            continue
        cA, _, triA = trimesh.proximity.closest_point(A, seed[None, :]); cA = cA[0]
        cB, _, triB = trimesh.proximity.closest_point(B, cA[None, :]); cB = cB[0]
        if np.linalg.norm(cB - cA) > 3.0:
            continue
        n = A.face_normals[triA[0]].copy()
        if n @ (cB - cA) < 0:
            n = -n
        if np.linalg.norm(n) < 0.1:
            continue
        n /= np.linalg.norm(n)
        tA = thickness(A, cA, -n); tB = thickness(B, cB, n)
        dA = min(depth, tA - 1.5); dB = min(depth, tB - 1.5)
        if dA < min_grip or dB < min_grip:
            continue
        hA = cyl(cA - n * (dA / 2 - 0.5), n, dA + 1.0, rh)
        hB = cyl(cB + n * (dB / 2 - 0.5), n, dB + 1.0, rh)
        engA, engB = dA, dB
        if verify:
            try:
                rA = trimesh.boolean.intersection([A, hA], engine='manifold').volume
                rB = trimesh.boolean.intersection([B, hB], engine='manifold').volume
            except Exception:
                continue
            engA = rA / (np.pi * rh * rh); engB = rB / (np.pi * rh * rh)
            if engA < min_grip or engB < min_grip:
                continue
        # dowel spans 0.8*depth each side
        p1 = cA - n * 0.8 * dA
        p2 = cB + n * 0.8 * dB
        dow = cyl((p1 + p2) / 2, n, np.linalg.norm(p2 - p1), rd)
        pegs.append({'holeA': hA, 'holeB': hB, 'dowel': dow,
                     'gripA': engA, 'gripB': engB, 'axis': n,
                     'center': cA})
        accepted.append(seed)
    return pegs
