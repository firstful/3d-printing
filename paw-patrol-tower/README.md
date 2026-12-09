# Paw Patrol Tower — exact colour bisection (single-colour STLs) + dowel pegs

Source (not stored in this repo): `~/Downloads/Paw_Patrol_Turm_Tonie_zum_Schrauben_Bambu.3mf` (Bambu, multicolour/painted).

## What this is

The original is one model split across 8 plates with per-triangle paint. The painted
colour regions are *open surface patches* on single connected solids (not separable
bodies), so they cannot be exported as printable single-colour parts by simple splitting.

This build instead **bisects each solid by volume**: every interior point is assigned
to the colour of its nearest painted surface region, then one watertight solid is
extracted per colour (marching cubes). That preserves the **exact original painted
colouring** while making every printed piece a single filament/colour. The pieces are
then re-joined with drilled dowel holes ("cut a block, drill, dowel, glue").

Accent regions that were only painted patches become real single-colour solids in this
version (so colours are preserved exactly, unlike the earlier dominant-colour export).

## Colour / pieces

Original filaments: 1 = yellow `#FFFF00`, 2 = blue `#0078BF`, 3 = red `#C52C18`, 4 = blue
(paint value encodes extruder as value/4; unpainted faces use the object's base extruder).

| Part | Colour pieces (vol cm³) |
|---|---|
| K30 (base) | yellow 170.8, blue 152.1 |
| K31 | yellow 54.7, blue 123.6 |
| K32 | red 1083.1 |
| K33 | red 1104.1 |
| K24 | yellow 19.7, blue 274.6 |
| K6  | yellow 18.7, blue 250.2 |
| K27 (slide) | yellow 151.5, blue 229.6 |
| K26 | yellow 218.3, blue 756.0, red 28.9 |
| K28 | yellow 259.7, blue 627.9, red 25.1 |

**Totals:** 18 colour pieces, all watertight. Colour volumes (cm³): yellow 893.7, blue 2414.3, red 2241.3.

## Glue-up pegs / dowels

Dowels connect the two structural tower joints and the colour-cut interfaces so the
bisected pieces can be glued back together.

- **Structural pegs** (4): Ø4.2 mm hole, 10 mm deep each side, Ø3.8 mm × 16 mm dowel,
  0.2 mm radial clearance. Verified by boolean volume (≥~100–294 mm³ removed per side).
  - K28↔K26 at seam X≈−125.5: (Y,Z)=(-190,65) grip 11.0/10.0 mm; (-275,-45) grip 7.3/7.3 mm
  - K24↔K6  at seam X≈−125.5: (-245,300) and (-200,300) grip 9.0/8.9 mm
- **Colour-interface pegs** (11): Ø3.2 mm hole / Ø2.8 mm dowel, ~6 mm depth, placed only
  where a colour split has enough thickness; each kept hole removed real material (verified
  by intersection volume, >=35% of ideal). 11 of 11 colour interfaces accepted.

`dist/stls/dowels/Dowels.stl` contains 15 dowels total (4 structural + 11 colour-interface),
laid flat for printing. Print dowels in red (or any filament).

## Files

* `dist/stls/<colour>/<Part>_<colour>.stl` — one single-colour STL per piece, in
  original print orientation, centred with base at Z=0.
* `dist/stls/dowels/Dowels.stl` — all dowels.
* `dist/tower_color_preserved.png` — original (per-triangle paint) vs reassembled
  colour-bisected single-colour solids (colour-preservation proof).
* `dist/tower_multicolor_split.png` — the bisected pieces shown per part.
* `bisect_colors.py` / `bisect_all.py` — volume bisection (nearest painted region -> marching cubes).
* `finalize_split.py` / `peglib.py` — peg placement, hole validation, final STL export.
* `render_compare.py` / `render_split.py` / `verify_split.py` — renders and verification.
* `analysis.py` — canonical part/object mapping and source loader.

## Rebuild

Requires the source 3MF unzipped to `inspect/extracted/` (see `analysis.py`) and a venv
with `trimesh numpy scipy scikit-image manifold3d pillow`.

```sh
.venv/bin/python bisect_all.py      # -> build/bisect.pkl (volume bisection)
.venv/bin/python make_pegs.py       # structural peg locations -> build/drilled.pkl
prlimit --as=3221225472 --data=3221225472 .venv/bin/python finalize_split.py  # holes + STLs
.venv/bin/python verify_split.py
.venv/bin/python render_compare.py  # -> dist/tower_color_preserved.png
.venv/bin/python render_split.py    # -> dist/tower_multicolor_split.png
```

Note: run `finalize_split.py` with a ~3 GB RAM cap (`prlimit --as/--data=3G`) — the
boolean operations are memory-hungry and can OOM-kill the host otherwise.

## Notes / safety

- Units are millimetres.
- This is a child toy (Tonie tower). Glue joints fully and verify dowels are seated; keep
  small loose dowels away from children until glued. Printed plastic is not a certified toy
  material — use at your own discretion.
- The earlier dominant-colour (per-part) export is superseded by this bisection for exact
  colour preservation; it remains in git history (`0e8c973`).
- Provenance: derived from the "Paw Patrol Turm Tonie zum Schrauben Bambu" 3MF (source
  file noted above); only Reed-generated bisected meshes/STLs are committed here.
