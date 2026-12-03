// Stanley Quencher — MALE thread (external) on tumbler neck
// Measured male thread dimensions:
//   8.85 cm diameter (interpreted as major/outer diameter incl. thread crests)
//   1.2 cm length (threaded height)
//   thread depth 1.1 mm (radial, ridge protrudes outward)
//   profile: "outer to outer" 7 mm, "inner to inner" 2 mm (profile widths)
//   pitch (center-to-center) 4-5 mm -> default 4.5
// All params adjustable.

// ---- parameters ----
major_diam       = 88.5;   // mm outer diameter (crest-to-crest) of male thread
thread_height    = 12.0;   // mm
thread_depth     = 1.1;    // mm radial depth (ridge protrudes outward)
pitch            = 4.5;    // mm center-to-center
thread_crest_w   = 2.0;    // mm tangential width at crest (outer tip)
thread_root_w    = 3.5;    // mm tangential width at root (base cylinder) (< pitch)
$fn = 96;

root_r   = major_diam/2 - thread_depth;   // base cylinder radius
major_r  = major_diam/2;                  // crest radius
turns    = thread_height / pitch;
slices   = round(turns * 90);

module base_cylinder() {
    cylinder(h = thread_height, r = root_r);
}

// external helical thread ridge (trapezoidal profile, wider at root) via twisted extrusion
module thread_ridge() {
    linear_extrude(height = thread_height, twist = -360*turns, slices = slices, center = false) {
        translate([root_r, 0])
            polygon(points = [
                [-0.2, -thread_root_w/2],
                [-0.2,  thread_root_w/2],
                [thread_depth,  thread_crest_w/2],
                [thread_depth, -thread_crest_w/2]
            ]);
    }
}

union() {
    base_cylinder();
    thread_ridge();
}
