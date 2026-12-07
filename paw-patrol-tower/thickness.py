#!/usr/bin/env python3
"""Measure material thickness along the peg axis at candidate peg spots."""
import numpy as np, trimesh
from analysis import assembled

JOINTS=[('K26','K28'),('K24','K6'),('K31','K24')]

def thr(mesh, origin, direction, maxd=60):
    """distance to first exit from 'origin' going 'direction' (origin on surface)."""
    loc,idx,tri = mesh.ray.intersects_location([origin+1e-3*direction], [direction], multiple_hits=True)
    if len(loc)==0: return None
    dist=np.linalg.norm(loc-origin,axis=1)
    return dist.min()

for a,b in JOINTS:
    A,_=assembled(a,local=False); B,_=assembled(b,local=False)
    pts,d,tri=trimesh.proximity.closest_point(B,A.vertices)
    m=d.min(); P=A.vertices[d<m+1.2]
    Q=P-P.mean(0); w,v=np.linalg.eigh(Q.T@Q); n=v[:,0]
    if n@(B.centroid-A.centroid)<0: n=-n
    c=P.mean(0)
    print(f"\n{a}-{b} seam normal n={n.round(2)} center={c.round(1)}")
    # in-plane axes
    ip=v[:,1:]
    print(f"   in-plane extents: {[np.ptp(P@ip[:,i]) for i in range(2)]}")
    # test a few candidate centers along in-plane axis0
    for t in [-0.3,0.0,0.3]:
        cand=c + ip[:,0]*t*np.ptp(P@ip[:,0])
        # snap to A surface
        cp,cd,_=trimesh.proximity.closest_point(A,cand[None,:])
        cp=cp[0]
        ta=thr(A,cp,-n); tb=thr(B,cp,n)
        print(f"   t={t:+.1f} cand={cp.round(1)}  thickness A(-n)={ta}  B(+n)={tb}")
