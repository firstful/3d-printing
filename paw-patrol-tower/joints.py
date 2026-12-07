#!/usr/bin/env python3
import numpy as np, trimesh
from analysis import assembled

JOINTS=[('K26','K28'),('K24','K6'),('K31','K24'),('K30','K6')]

def contact(A,B,rast=1.2):
    pts,d,tri = trimesh.proximity.closest_point(B, A.vertices)   # pts on B, d dist
    m=d.min()
    idx=np.where(d < m+rast)[0]
    P=A.vertices[idx]                       # contact points on A (assembly coords)
    # best-fit plane normal of contact patch = smallest PCA axis
    Q=P-P.mean(0)
    w,v=np.linalg.eigh(Q.T@Q)
    normal=v[:,0]
    return m,P,normal

for a,b in JOINTS:
    A,_=assembled(a,local=False); B,_=assembled(b,local=False)
    m,P,n=contact(A,B)
    dirAB=B.centroid-A.centroid; dirAB/=np.linalg.norm(dirAB)
    if n@dirAB<0: n=-n
    print(f"\n{a}-{b}: surface_min={m:.3f}  contact_pts={len(P)}")
    print(f"   centroid={P.mean(0).round(1)}")
    print(f"   extents X[{P[:,0].min():.0f},{P[:,0].max():.0f}] Y[{P[:,1].min():.0f},{P[:,1].max():.0f}] Z[{P[:,2].min():.0f},{P[:,2].max():.0f}]")
    print(f"   patch_normal={n.round(2)}  dirAB={dirAB.round(2)}  dot={n@dirAB:.2f}")
    print(f"   A bbox {A.bounds[0].round(0)}..{A.bounds[1].round(0)}")
    print(f"   B bbox {B.bounds[0].round(0)}..{B.bounds[1].round(0)}")
