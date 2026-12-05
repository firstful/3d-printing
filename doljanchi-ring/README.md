# 돌잔치반지 — Doljanchi ring (Korean first-birthday ring)

A toddler-sized signet-style ring with the raised Hangul character **킵** ("Kip")
embossed on a broad front panel that tapers to a thin back band.

![iso](preview/iso.png)

---

## 1. What the reference photos actually show

Three reference photos were supplied (`refs/`). They are three *different* rings,
and reading them together is what fixed the design:

| Ref | What it shows |
|---|---|
| 1 | Shield-shaped signet, flat face, deeply **embossed** `킵` |
| 2 | **Tapered strap band** — wide at the front, narrowing to a thin blade at the back, characters **engraved** |
| 3 | Broad front panel, arched top, character in **raised matte** relief on a polished field, with applied flower motifs at the sides |

(The three reference photographs are user-supplied and are not redistributed
with this repository.)

### The inferred target style

Reading the three together, the requested style is a **hybrid**:

1. **Broad front panel, thin back.** A wide "hat" of metal over the front of the
   finger that falls away over a long, smooth shoulder into a slim band at the
   back (ref 3 for the panel, ref 2 for the thin back).
2. **The panel is a true cylinder, not a bulge.** The face's outer surface is
   cylindrical, so the character is *wrapped around the circumference* but stays
   flat vertically. This is what "the embossing must follow the curve of the
   ring" means.
3. **The panel top is a broad arch**, flat-ish across the middle third and
   falling smoothly to the shoulders — **not** a dome and not a cone.
4. **The character is raised, not engraved** (ref 3). Each stroke stands proud
   of the field with a visible side wall and casts its own shadow; the field is
   polished, the strokes matte.
5. **The character is big.** Measured off ref 3, the glyph is ≈ 80 % of the
   panel height and ≈ 47 % of the ring's visible width, with wide, heavy
   strokes and rounded terminals.
6. **All band edges are rounded**, and the panel's top edge is rolled.

### What the previous model got wrong

| Symptom | Cause in the old SCAD |
|---|---|
| Front view read as a smooth **dome / bowl**, not a broad front | Height law `back + (front-back)*pow(cos(i),1.6)` was a monotone ramp over the *entire* front half — profile was 3.2 → 5.3 → 8.0 → 9.0 mm at 0°/30°/60°/90°, i.e. a quarter ellipse |
| Front panel only as tall as it was wide | `front_height` 9.0 mm on a 20.1 mm outer diameter = 0.45 |
| Character rendered as a **faint scratch** | `font_size = 6.0` gave a 6.5 × **8.0 mm** glyph on a 9.0 mm face (89 % of it), running down to z = 0.75 — below the 3.2 mm band top, so most of the glyph was buried in the panel |
| No distinct face plate | The plaque was only `band_thickness` (1.8 mm) thick radially — a fin |
| Strokes too thin to print | Noto Serif Bold; ~0.9 mm strokes, no dilation |

---

## 2. Concrete design adjustments applied

Every number below is in the parametric source `scad/doljanchi_ring.scad`.

### 2.1 Ring envelope

| Parameter | Before | **After** | Reason |
|---|---|---|---|
| `inner_diameter` | 16.5 | **16.0** | toddler finger; slightly tighter bore so the wide panel does not spin |
| `band_thickness` | 1.8 | **1.8** | unchanged — the taller panel needs the same radial stock |
| `front_height` | 9.0 | **11.6** | ref 3's panel is ≈ 0.60 × outer diameter; 0.45 read as a dome. Now 11.6/19.6 = **0.59** |
| `back_height` | 3.2 | **2.4** | "thin back" — front:back goes from 2.8 : 1 to **4.8 : 1** |
| `step_deg` | 2 (per hull) | **4** | coarser sweep, no visible faceting on the shoulder |

### 2.2 The height law — this is the core fix

The old law was one monotone curve over 180°. It is replaced by
**plateau + crowned arch + smoothstep shoulder**:

```
h(a) = back_height + (front_height - back_height) * sstep(t) * plateau

d        = |a - 90|                          angle from the front face
plateau  = 1 - crown_frac * (d/flat_half_deg)^2      arch across the panel top
t        = clamp01((flat_half_deg + shoulder_deg - d) / shoulder_deg)
```

| Parameter | Value | Effect |
|---|---|---|
| `flat_half_deg` | **38** | the panel holds **full height across 76° of arc** — a broad front, not a point |
| `shoulder_deg` | **42** | the panel then falls smoothly to the thin band over 42° (ref 2's long taper) |
| `crown_frac` | **0.10** | the panel top is a gentle **arch** — 1.16 mm of crown across the plateau, never a sphere |

Resulting profile of the band top (evaluated from the design law, true angle,
90° = front):

```
 30°: 6.24   40°: 9.04   50°: 10.63   60°: 11.03   70°: 11.35
 80°: 11.54   90°: 11.60  100°: 11.54  110°: 11.35  120°: 11.03
130°: 10.63  140°: 9.04   150°: 6.24    160°: 3.60    170°: 2.40  … thin back band
```

The panel is within 5 % of full height across **60° of arc** and only starts to
fall away beyond ±38°, then tapers all the way down to the 2.4 mm back band at
±80°. That is the "broad front, thin back" read of the reference photos.

### 2.3 Face plate / band edges

| Parameter | Value | Effect |
|---|---|---|
| `top_round_max` | **1.6** | rolled round on the panel's top edge (reference edges are soft) |
| `edge_round` | **0.45** | round on the bottom outer band edge |
| `inner_round` | **0.35** | comfort round on both bore edges (was a hard chamfer) |
| cross-section | rounded **meridian profile swept around the ring** | the old model built radial bars, which cannot produce a rounded top edge |

### 2.4 The character

| Parameter | Before | **After** | Reason |
|---|---|---|---|
| `font_name` | Noto Serif CJK KR Bold | **Noto Sans CJK KR Bold** | ref strokes are heavy and uniform; Serif's thin/thick contrast disappears in matte relief |
| `font_size` | 6.0 | **7.1** | glyph is now 8.5 × 9.3 mm — **80 %** of the 11.6 mm panel (ref ≈ 83 %) |
| `bold_amount` | — | **0.14** | `offset(r=+)` dilates the 2D glyph so strokes print solid |
| `corner_round` | — | **0.35** | erode-then-dilate rounds the convex stroke terminals (ref terminals are rounded) |
| `char_widen` | — | **1.12** | reference glyph is wide (arc width ≈ 0.93 × height); natural Hangul is 0.82 |
| `emboss_height` | 0.7 | **1.00** | ref 3 shows a clearly proud relief with its own shadow and side wall |
| `char_z` | 4.68 (`0.52 × front_height`) | **5.8** (centred on the panel) | ref margins are ≈ 9 % top and bottom |
| wrap mechanism | cylindrical shell intersection | **unchanged** | the shell intersect was already correct; the failures were size and placement |

**Resulting measured relief:** 8.54 mm wide × 9.31 mm tall, spanning **±23.3°
of arc** — i.e. **44 % of the ring's visible width** (reference ≈ 47 %), standing
**1.00 mm** proud of the cylindrical face.

### 2.5 Resulting dimensions

| | Value |
|---|---|
| Inner diameter | 16.0 mm |
| Outer diameter | 19.6 mm |
| Front panel height | 11.6 mm (76° of arc at full height) |
| Back band height | 2.4 mm |
| Front : back | 4.8 : 1 |
| Relief depth | 1.00 mm |
| Bounding box | 19.62 × 20.61 × 11.60 mm |
| Volume / PLA mass | 0.583 cm³ / ≈ 0.72 g |
| Triangles | 16 400, watertight, 1 body, 0 degenerate |

---

## 3. Printing

* **Orientation** — upright: the band lies flat on the plate, the finger axis
  vertical, the character panel facing sideways. Nothing needs supports.
* **Material** — PLA or PETG. Use matte filament (or lightly sand the panel)
  to mimic the reference's polished-field / matte-relief contrast.
* **Supports** — none. The only overhang is the 1 mm shelf under the raised
  stroke bottoms (≈ 2 mm² of the total surface); that bridges without support.
* **Layer height** ≤ 0.2 mm so the 1 mm relief keeps clean side walls.
* Print with the **character facing up in the slicer's preview** so the relief
  is on the outer wall, not on the bed.

---

## 4. Rebuilding

```sh
openscad -o stl/doljanchi_ring.stl scad/doljanchi_ring.scad
```

`scad/doljanchi_ring.scad` is the source of truth; the STL is an export.
Useful knobs:

* `inner_diameter` — finger size. Change this first.
* `front_height` — panel height. Keep `front_height / back_height` above ~3.5
  or the panel stops reading as a distinct broad front.
* `font_size` — scale the character. Keep the glyph ≤ 0.85 × `front_height`
  and ≤ 0.5 × outer diameter, or it will run off the panel.
* `emboss_height` — relief depth. Below ~0.7 mm the strokes start to vanish
  on a coarse printer.

Geometry notes: the front face is at **+Y**, the finger axis is **Z**, and the
glyph's vertical axis runs along Z. The relief is a straight glyph prism
intersected with a cylindrical shell, so the wrap follows the ring exactly.

---

## 5. Provenance

Original design and reference-matching work done in this repository
(`~/opencode-sessions/doljanchi-ring`). The reference photographs are
user-supplied and are **not** redistributed here. The Hangul glyph is rendered
from the system font **Noto Sans CJK KR Bold** (SIL Open Font License 1.1).

---

## 6. Safety

This is **jewellery intended for a small child**.

* It is a **child-sized** ring: 16 mm bore. Check the finger size before
  printing — a ring that is too loose is a choking hazard, and one that is too
  tight will not come off if it swells.
* **Not** a toy. Inspect before every wear for cracks, sharp edges around the
  1 mm relief, or a layer-split part.
* Plain PLA/PETG is **not** a skin-contact-grade material. If it will be worn
  for long periods, use a skin-safe filament (e.g. a certified biocompatible
  one) or have it cast in metal.
* Keep it away from hot water and dishwashers; the relief will soften.
