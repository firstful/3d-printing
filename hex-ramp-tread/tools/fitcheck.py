"""CSG fit of the tread pegs against the real ramp mesh, at 3-hole columns."""
import numpy as np, trimesh, subprocess, os

proj = "/home/reed/opencode-sessions/hex-ramp-tread"
O = os.path.expanduser("~/opencode-sessions/siphon-strainer/OpenSCAD.AppImage")
subprocess.run([O, "--backend", "Manifold", "-D", 'mode="use"',
                "-o", f"{proj}/build/tread_use.stl",
                f"{proj}/scad/hex_ramp_tread.scad"], check=True, capture_output=True)

ramp = trimesh.load("/home/reed/opencode-sessions/ramp-half-hex/ramp_half_hex.stl")
ins = trimesh.load(f"{proj}/build/tread_use.stl")
print("tread bbox", np.round(ins.bounds, 2).tolist())

SLOPE, IC = 0.130691, 13.8003
for x0, zmid in ((-43.20, 34.29), (-3.61, 34.29), (-63.0, 45.72)):
    pos = trimesh.transformations.translation_matrix([x0, SLOPE*x0 + IC, zmid])
    c = ins.copy(); c.apply_transform(pos)
    inter = trimesh.boolean.intersection([ramp, c], engine="manifold")
    v = inter.volume if inter is not None else 0
    print(f"column x={x0}, middle z={zmid}: intersection {v:.4f} mm3")
