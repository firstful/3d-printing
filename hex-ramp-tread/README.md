# hex-ramp-tread — grip insert for the hex ramp

Three medium-fit hex pegs in one column of holes, joined by a tread bar that
spans across the ramp width. Four ribs on the bar give the robot vacuum's wheels
extra grip. The hex tops are flush with the bar base — only the ribs stand up.

## Fit

| | |
|---|---|
| hole | 15.86 mm across flats, vertical through-bore |
| peg | 15.56 mm AF → 0.15 mm/side (medium fit, same as the clip) |
| peg depth | 6.0 mm |
| holes spanned | 3 in one column, 22.86 mm apart along Z → 45.72 mm c-c |
| bar | 15 mm wide (X), 2.5 mm thick, follows the 7.45° ramp slope |
| ribs | 4 × 1.4 mm wide, 0.9 mm tall, 3.6 mm pitch |

Works on any of the 57-hole columns with three holes: x = −82.8, −43.2, −3.61
(10 holes each) or x = −63, −23.41, +16.19 (9 holes each). Use the ones with
enough plate thickness — −43.2 and −3.61 are best.

CSG check at three example columns: ≤ 0.013 mm³ intersection (numerical noise).

## Print

STL is exported in print orientation: peg tips flat on the bed, ribs up.

| | |
|---|---|
| supports | none (0 support moves) |
| mass / time | 3.89 g / 0.27 h on the hex-ramp P1S profile |
| mesh | watertight, 1 body, 0 degenerate tris |

## Rebuild

```bash
openscad -o stl/hex_ramp_tread.stl scad/hex_ramp_tread.scad
python tools/fitcheck.py
```

Tune `bar_w`, `bar_t`, `rib_h`, `rib_pitch`, `n_ribs` for grip; `peg_len` for
depth; `clearance` for a tighter/looser fit.

## Provenance

Ramp measured from `hex-ramp/ramp_half_hex.stl` (57-hole revision). The insert is
original. No third-party mesh committed.

## Safety

Small part — keep away from children who mouth objects. Not load-bearing.
