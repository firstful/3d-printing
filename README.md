# 3D Printing

OpenSCAD-first repository for 3D-printable designs. Source of truth is `.scad`;
STL/3MF files are build artifacts.

## Projects

| Project | Status / scope |
|---|---|
| `adaptive-highchair/` | Parametric adaptive high-chair research + drill jig |
| `doljanchi-ring/` | Korean doljanchi (first-birthday) ring — broad front panel, thin back band, wrapped raised Hangul |
| `fan-adapter-80-to-72x28/` | 80 mm to 72×28 mm fan adapter |
| `fan-adapter-to-rook/` | Fan adapter for Rook |
| `fishtank-gantry/` | Fish tank filling gantry (concept v0.2) |
| `folding-case/` | Pixel 6a + Rii K06 clamshell — **archived, unvalidated R&D** |
| `hex-ramp/` | Tileable hex-lightened ramp half |
| `hex-ramp-clip/` | Seam clip joining two ramp halves |
| `hex-ramp-insert/` | Screw-down anchor / registration insert |
| `hex-ramp-tread/` | Three-peg ramp grip insert: sloped tread planks only (no base plate), 19.5mm wide for adjacent-slot use |
| `i-beam-joiner/` | 6 in I-beam split and screwed together |
| `multiboard-mm/` | MultiBoard stacked multi-material process doc |
| `paw-patrol-tower/` | Multi-plate single-colour tower (9 plates) + glue-up pegs |
| `rocket-shelf/` | Rocket shelf |
| `rocket-toniebox-holder/` | Toniebox holder |
| `siphon-strainer/` | Threaded tubing adapter (draft) |

`templates/` holds starter `.scad` files; `scripts/` holds repo maintenance
tools. Third-party reference meshes stay out of the repo — their provenance is
indexed in [reference-models/](reference-models/README.md), see also
[AGENTS.md](AGENTS.md).

## Conventions

- All geometry is defined in **millimetres** in `.scad` source.
- One top-level `.scad` per part or assembly; shared dimensions live in a
  `params.scad` alongside it.
- Parameters use `snake_case`; named constants use `UPPER_SNAKE_CASE`.
- Export STLs only after the design renders cleanly (`F6`). Do not hand-edit
  STLs.
- Safety-critical projects carry a prominent scope/disclaimer note in their
  README. A rendered model is not a tested product.

## Tooling

- [OpenSCAD](https://openscad.org/) (stable or snapshot)
- Optional: `openscad -o part.stl part.scad` for headless export
