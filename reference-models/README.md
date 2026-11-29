# Third-party reference models (not committed)

Per [AGENTS.md](../AGENTS.md), downloaded/vendor meshes are **not** stored in
this repo. They are kept in Reed's working copy at
`~/opencode-sessions/3d-references/`, catalogued there and indexed here so
provenance is not lost. Derived meshes Reed generated may be committed in the
relevant project directory.

| Model | Local working copy | Provenance / licence |
|---|---|---|
| MultiBoard 8×8 octagon plate | `3d-references/duplicates/8x8 MU - MultiBoard Octagon Plate.stl` (+ `.zip`) | Third-party MultiBoard plate; also `multiboard-mm/Orig/` (excluded). MD5 `379c14cf3d222c5cdc9a12f2daa25f92` |
| Rocket Display Shelf | `3d-references/rocket-shelf/Rocket_Shelf_System_AssembleableForBiggerSize.3mf` | Copenhagen Crafter, "Rocket Display Shelf – Wall & Tabletop", Standard Digital File License. Extracted parts committed in `rocket-shelf/stl/` |
| Rii K06 keyboard case | `3d-references/rii-k06-keyboard/rii-k06.3mf` | Vendor 3MF (objects `body390`, `case`); extracted mesh used in `folding-case/Orig/` (excluded) |
| Pixel 6a phone case | `3d-references/pixel6a-phone-case/Pixel6a-phone-case.stl` | Third-party case mesh; reference input in `folding-case/Orig/` (excluded) |
| Delta Gravity Car Phone Holder | `3d-references/henrylab-phone-holder/Single_Plate_Improved_Arms.3mf` | HenryLab, MakerWorld profile 896939883; no project uses it yet |
| Card holder with money clip | `3d-references/card-holder/Card Holder PrintInPlace with money clip.STL` | Source unknown; 9,044-tri watertight mesh |
| Centre Pole & Extenders | `3d-references/centre-pole-extenders/Centre Pole and Extenders_stls.zip` | 4 STLs (base, 25/50/75 mm); source unknown |
| Hole cutter 2× #8 countersunk | `3d-references/hole-cutter/hole_cutter.stl` | Source unknown |
| Inverse A caliper gauge | `3d-references/inverse-a-caliper/inverse_A_caliper_exact.stl` | Source unknown; three numbered copies were byte-identical |

## Superseded files

The following are retained only in the working copy, not committed:
`i_beam_top_half.stl` (old revision, still in git history), `ramp_half.3mf` and
`ramp_half_hex.3mf` (intermediate slices; final is `hex-ramp/ramp_half_hex.3mf`)
and the numbered duplicate caliper STLs. Exact duplicates of committed finals
(`hex_ramp_insert.stl`, `ramp_half_hex.stl`, `ramp_half.stl`, `i_beam_half_a.stl`)
are in `3d-references/duplicates/`.
