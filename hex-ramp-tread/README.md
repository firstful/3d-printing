# hex-ramp-tread — grip insert for the hex ramp

Three medium-fit hex pegs in one column of holes, joined **only** by sloped
tread planks that run **parallel to the line through the 3 hex centres** (along
Z), spaced across X with open gaps. There is no solid base plate under the
treads — the planks are the sole connection between pillars.

## Fit

| | |
|---|---|
| hole | 15.86 mm across flats, vertical through-bore |
| peg | 15.56 mm AF → 0.15 mm/side (medium fit, same as the clip) |
| peg depth | 1.6 mm constant (top and bottom both parallel to ramp slope) |
| holes spanned | 3 in one column, 22.86 mm apart along Z → 45.72 mm c-c |
| width | 19.5 mm (X) — adjacent columns are 19.8 mm apart, leaving ~0.3 mm total clearance so adjacent inserts just barely don't touch |
| treads | 5 planks, 2.2 mm tall, 3.9 mm pitch across X, running parallel to the hex-centre line (along Z); slight trapezoid (2.4 mm bottom / 1.6 mm top); open gaps; sloped to match 7.45° |

### Pillar length / "works in all holes?"

Yes. The ramp top surface is `y = 0.130691*x + 13.8003` (bottom at `y=0`), so
plate thickness varies by column:

| column x (mm) | ramp thickness (mm, center) | peg margin min (downhill corner, mm) |
|---:|---:|---:|
| -82.8 | 2.98 | 0.21 |
| -63.0 | 5.57 | 2.79 |
| -43.2 | 8.15 | 5.38 |
| -23.41 | 10.74 | 7.97 |
| -3.61 | 13.33 | 10.55 |
| +16.19 | 15.92 | 13.14 |

The thinnest column (-82.8) still has ~0.21 mm clearance at the downhill peg corner
and the ramp bottom. Peg depth was set to 1.6 mm (constant, bottom parallel to top) specifically
so it fits the shallowest columns.

## Print

STL is exported in print orientation: rotated so the sloped peg bottoms sit flat on the bed, treads up.

| | |
|---|---|
| supports | none expected (open tread gaps; peg tips on bed) |
| mesh | manifold, 1 body, 168 triangles (OpenSCAD/Manifold) |

## Rebuild

```bash
openscad --backend Manifold -D 'mode="print"' -o stl/hex_ramp_tread.stl scad/hex_ramp_tread.scad
openscad --backend Manifold -D 'mode="print"' -O export-3mf/material-type=color --export-format 3mf -o stl/hex_ramp_tread.3mf scad/hex_ramp_tread.scad
```

Tune `bar_w`, `tread_h`, `tread_w`, `tread_pitch`, `n_treads` for grip/spacing;
`peg_len` for depth (keep <= ~2.5 mm to preserve all-hole fit); `clearance` for
a tighter/looser fit.

## Provenance

Ramp measured from `hex-ramp/ramp_half_hex.stl` (57-hole revision). The insert is
original. No third-party mesh committed.

## Safety

Small part — keep away from children who mouth objects. Not load-bearing.
