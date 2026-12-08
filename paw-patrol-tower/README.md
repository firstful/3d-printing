# Paw Patrol Tower — plate &amp; colour optimised, glue-up pegs

Source: `~/Downloads/Paw_Patrol_Turm_Tonie_zum_Schrauben_Bambu.3mf`

## What this project is

The original is one model split across 8 plates with per-triangle paint. One
plate (#3) mixed two different colours, so it could not be printed as a clean
single-colour plate without AMS colour changes on every layer. This build:

* assigns **one solid colour per part** (the part's dominant visible colour),
  strips the surface paint that can't be printed as separate geometry, so every
  plate prints in a **single filament** with no mid-print colour switching;
* splits the one mixed plate (the yellow base `K30` + blue `K31`) into two
  plates, giving **9 single-colour plates**;
* adds **4 glue-up dowels** at the two real structural joints;
* reuses the original print orientations and plate positions, so Bambu Studio
  opens it as a normal, sliceable multi-plate project.

Accent details (eyes, badges, etc.) were painted surface patches, not
separable solids — they are not preserved as colour here. This is the trade-off
required to keep every plate single-colour.

### How each part's colour was determined

The source stores colour two ways: a per-object *base* extruder plus a
per-triangle `paint_color`. The paint value encodes the filament as
`extruder = value / 4` (`4`→1 yellow, `8`→2 blue, `0C`→3 red); unpainted faces
use the object's base extruder. Because the coloured regions are open surface
patches (verified: every per-colour triangle set has open boundary edges), a
part cannot be split into printable single-colour solids — so each part prints
in the colour that dominates its original preview render (measured per plate
from `Metadata/plate_*.png`):

| Part | Original appearance | Print colour |
|---|---|---|
| K30 | yellow with blue accents | yellow |
| K31 | blue with yellow accents | blue |
| K32, K33 | solid red | red |
| K24, K6 | blue with yellow arch | blue |
| K26, K28 | blue with yellow/red accents | blue |
| K27 (slide) | yellow slide on blue skirt | yellow |

## Colour / filament assignment

| Filament slot | Colour | Parts |
|---|---|---|
| 1 | Yellow | K30 (base), K27 (slide) |
| 2 | Blue   | K31, K24, K6, K26, K28 |
| 3 | Red    | K32, K33, + Dowels |

## Plate plan (all single colour)

| Plate | Part(s) | Colour | Footprint (mm) |
|---|---|---|---|
| 1 | K32 + Dowels | Red | 191×128 |
| 2 | K6           | Blue | 169×158 |
| 3 | K30          | Yellow | 251×170 |
| 4 | K28          | Blue | 200×240 |
| 5 | K33          | Red | 213×128 |
| 6 | K24          | Blue | 193×158 |
| 7 | K26          | Blue | 200×249 |
| 8 | K27          | Yellow | 185×146 |
| 9 | K31          | Blue | 162×118 |

Plate 3 (K30) is 251 mm wide — fits a 256 mm bed with ~2.5 mm to spare each
side; keep the brim off or reduce it.

## Glue-up pegs

Four printed dowels connect the two structural seams. Each seam is a vertical
plane at X≈−125 mm; two blind holes are drilled into each side and a dowel
spans the 1–2 mm glue gap.

* **Hole:** Ø4.2 mm, 10 mm deep (each side)
* **Dowel:** Ø3.8 mm × 16 mm (0.2 mm radial clearance for glue)

| Joint | Peg | Position (assembly X,Y,Z) | Grip L / R |
|---|---|---|---|
| K28↔K26 | P1 | (−125.5, −190, 65) | 11.0 / 10.0 mm |
| K28↔K26 | P2 | (−125.0, −275, −45) | 7.3 / 7.3 mm |
| K24↔K6  | P3 | (−125.5, −245, 300) | 9.0 / 8.9 mm |
| K24↔K6  | P4 | (−125.5, −200, 300) | 9.0 / 8.9 mm |

Holes and dowels are verified by boolean volume (≈240–250 mm³ removed per
part), so each peg grips ≥7 mm of solid material on both sides.

### Assembly order

1. Print all 9 plates. The dowels print on plate 1 next to K32.
2. Dry-fit the two halves of each joint, then glue a dowel into one side of
   each hole pair.
3. Join K28 + K26 (tower base halves) and K24 + K6, then stack the remaining
   parts. The original model is designed to be screwed together; the dowels
   replace the screws at the two seams that carry the most load.

## Files

* `tower_final.3mf` — the finished multi-plate project (Bambu Studio 2.8.x).
* `stls/<colour>/<Part>.stl` — one single-colour STL per part, already in
  print orientation, centred with base at Z=0, for printer-independent slicers.
* `stls/red/Dowels.stl` — the four dowels as one printable strip.
* `tower_extracted.png` — source (multicolour) vs the 9 extracted single-colour
  parts, with the chosen print colour labelled on each.

## Rebuild

```
.venv/bin/python make_pegs.py      # drill holes + build dowels -> build/drilled.pkl
.venv/bin/python finalize.py       # -> build/tower_final.3mf
.venv/bin/python export_stls.py    # -> build/stls/<colour>/*.stl
.venv/bin/python verify.py         # mesh + plate/colour validation
.venv/bin/python render_extract.py # -> dist/tower_extracted.png
```

The source `.3mf` must be unzipped at `inspect/extracted/` (see `analysis.py`).
