# stanley-quencher-thread — male thread on tumbler neck

Measured from a Stanley Quencher lid/tumbler neck (male thread). All
dimensions in millimetres.

## Measurements

- Major (outer) diameter: 88.5 mm
- Threaded height: 12.0 mm
- Thread depth (radial): 1.1 mm
- Pitch (center-to-center): 4.5 mm (measured 4–5)
- Thread profile: trapezoidal, crest 2.0 mm → root 3.5 mm
  ("outer-to-outer" 7 mm / "inner-to-inner" 2 mm interpreted as profile widths)

## Files

- `stanley-quencher-thread.scad` — parametric OpenSCAD source (all dims are variables)
- `stanley-quencher-thread.stl` — watertight mesh (0 bad edges), ASCII STL
- `iso.png` — preview render

## Rebuild

```bash
openscad -o stanley-quencher-thread.stl stanley-quencher-thread.scad
```

Adjust the parameters at the top of the `.scad` to retune pitch, depth,
or profile widths.
