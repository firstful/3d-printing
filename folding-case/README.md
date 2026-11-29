# Folding case (Pixel 6a + Rii K06 mini) — archived R&D

**Status: abandoned experiment. Not a validated, production-ready design.**

Cyberdeck-style clamshell intended to hold a Pixel 6a phone in one half and a
Rii K06 mini keyboard in the other, folding 0–120° about a printed hinge pin.
Work ran 2026-10-31 → 2026-11-01 and was stopped: the generated shells were
voxel-derived approximations that did not match the supplied device meshes,
and the hinge/lock geometry was never accepted. The files are kept here for
design intent and reference, not as print-ready parts.

## Source

- `scad/final_case.scad` — last parametric shell/hinge revision (84 × 164 × 12 mm
  envelope, r=6 corners, 2.6 mm pin bores), with `part=` selection
- `scad/assembly.scad` — `use <final_case.scad>`; renders the 0–120° clamshell
  motion via `angle=`
- `scad/cyberdeck_case.scad` — earlier simpler parametric revision
- `scad/folding_case.scad` — reference-mesh contour experiment
- `scad/formfit.scad` — Minkowski/shrink-wrap experiment around the phone case
- `docs/folding_case_requirements.md` — original requirements (PLA, rigid
  snap/lock halves, 120° hard stop, flush closed edges, separately printable
  parts)

## Mesh exports

`stl/` holds the **last exported experimental meshes only**:
`phone_top_smooth.stl`, `phone_bottom_smooth.stl`, `kbd_top_smooth.stl`,
`kbd_bottom_smooth.stl`, `hinge_pin.stl`. The smooth shells came from a voxel
shell with Laplacian smoothing; they are not dimensionally validated. Earlier
box-approximation, unsplit, and test meshes are in `iterations/` in the working
copy and are deliberately not published.

## Print notes (design intent, unverified)

- Material: PLA; rigid snap/lock features rather than living hinges.
- Device halves split into top/bottom shells; print flat on the build plate,
  no supports expected for the shallow shell profiles.
- Hinge pin: 1.75 mm filament-compatible bore in the last experiment
  (`final_case.scad` uses a 2.4 mm radius pin / 2.6 mm holes — check before use).
- Do not print these files expecting a fitted case: verify against the actual
  devices first.

## Rebuild

```sh
cd scad
for p in phone_top phone_bottom kbd_top kbd_bottom hinge_pin; do
  openscad -o "../stl/${p}_smooth.stl" -D "part=\"$p\"" final_case.scad
done
openscad -o ../preview/assembly.png --imgsize=800,600 -D angle=60 assembly.scad
```

## Provenance

`Orig/Pixel6a-phone-case.stl` is a third-party Pixel 6a case mesh;
`Orig/rii.stl` was extracted from the third-party `rii-k06.3mf`. Both are
reference inputs only and are excluded from the published repo per repo rules.
The shells derived from them in `stl/` are experimental derivatives, not
independently authored production geometry.

## Safety

Not load-bearing, child-related, plumbing, or electrical. No product safety
claim is made; the geometry is untested.
