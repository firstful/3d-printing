# Bisect painted 3MF/STL meshes into single-colour solids

Workflow used for `paw-patrol-tower` to turn a multicolour (per-triangle painted) 3MF
into printable single-colour STLs while preserving the exact original colouring.

## When to use
- A 3MF has per-triangle `paint_color` (or per-face colour regions) on a single solid.
- The coloured regions are *open surface patches* (not separable bodies), so you can't
  just split by connected component / colour.
- You need one solid per colour that can be printed in a single filament.

## How it works
1. **Decode paint** (`analysis.py` in the project): for each face read `paint_color`;
   unpainted faces use the object's base `extruder`. In the Paw Patrol model the filament
   is `extruder = paint_value / 4` (`4`->1 yellow, `8`->2 blue, `0C`->3 red).
2. **Volume bisection** (`bisect_colors.py`): voxelise the solid, assign every interior
   voxel to the nearest painted surface point's colour (KDTree), then extract one
   watertight mesh per colour with marching cubes (`trimesh.voxel.ops.matrix_to_marching_cubes`).
   This follows the paint boundary through the volume, so pieces reassemble with no
   recolouring.
3. **Dowel/peg join** (`peglib.py`, `finalize_split.py`): find interface seed points
   between abutting colour pieces (KDTree nearest-vertex, memory-light), orient a dowel
   along the local surface normal, subtract a hole cylinder from both sides and keep it
   only if the boolean intersection confirms real material removal; export a matching dowel.
   Also add structural pegs at load-bearing joints.
4. **Export**: one STL per (part, colour) in print orientation, plus a dowels STL. Optionally
   pack into a single 3MF for plate assignment in the slicer.

## Notes / pitfalls
- **Do not decimate before drilling holes.** Decimation (and `pymeshfix` repair of the
  decimated result) can delete thin regions and make holes miss. Keep marching-cubes output
  watertight; simplify only for renders.
- **RAM-cap the finalize step** (`prlimit --as=3G --data=3G ...`) — manifold booleans on
  large meshes can OOM the host.
- **Verify** every hole by actual boolean-intersection volume removed, not just ray
  thickness. Confirm every exported piece is watertight and each colour folder contains
  only that colour.
- Units are millimetres.

## Files
- `bisect_colors.py` — voxel nearest-paint partition + marching cubes (core).
- `peglib.py` — memory-light interface seeding + peg/hole generation.
- `finalize_split.py` — project-specific driver (structural + colour-interface pegs, export).

These are the paw-patrol-tower reference implementation; copy/adapt the driver for a new model.
