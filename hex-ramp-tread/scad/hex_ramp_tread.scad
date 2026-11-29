// ============================================================================
//  hex_ramp_tread — grip/tread insert for the hex ramp
//
//  Three medium-fit hex pegs in one column of holes, joined by a tread bar
//  that spans across the ramp width.  The bar carries ribs for wheel grip.
//  Hex tops are flush with the bar's base — nothing proud except the ribs.
//
//  Measured reference (ramp_half_hex.stl, 57-hole revision)
//    hole            15.86 mm across flats, vertical through-bore
//    columns (x)     -82.8, -63, -43.2, -23.41, -3.61, +16.19
//    holes in column spaced 22.86 mm along z
//    top surface     plane y = 0.130691*x + 13.8003   (7.446 deg)
// ============================================================================

// ------------------------------ parameters ---------------------------------
hole_af   = 15.86;
clearance = 0.30;       // medium fit: 0.15 mm/side
peg_af    = hole_af - clearance;  // 15.56

slope     = 0.130691;
theta     = atan(slope);

peg_len   = 6.0;        // peg depth into the hole
hole_pitch= 22.86;      // hole spacing along z

bar_w     = 15.0;       // bar width along x
bar_t     = 2.5;        // bar thickness above the ramp surface
span      = hole_pitch * 2;  // 45.72 mm between outer hole centres

// tread ribs (perpendicular to travel, i.e. along z)
rib_h     = 0.9;
rib_w     = 1.4;
rib_pitch = 3.6;
n_ribs    = 4;

$fa = 2; $fs = 0.4;

// -------------------------------- helpers ----------------------------------
module hex2d(af) {
    R = af / sqrt(3);
    polygon([for (k = [0:5]) [R * cos(60 * k), R * sin(60 * k)]]);
}

// hex peg: hex in XZ plane, extruded down along -Y
module hex_peg(af, len) {
    translate([0, -len, 0]) rotate([-90, 0, 0])
        linear_extrude(height = len) hex2d(af);
}

// bar profile in XY (sloped top/bottom), extruded along Z
module bar(zlen) {
    w2 = bar_w / 2;
    pts = [
        [-w2, slope * -w2],
        [ w2, slope *  w2],
        [ w2, slope *  w2 + bar_t],
        [-w2, slope * -w2 + bar_t],
    ];
    translate([0, 0, -zlen/2]) linear_extrude(height = zlen) polygon(pts);
}

// one grip rib, sitting on the sloped bar top at x = x0
module rib(x0, zlen) {
    y0 = slope * x0 + bar_t + rib_h/2;
    translate([x0, y0, 0]) rotate([0, 0, theta])
        cube([rib_w, rib_h, zlen], center = true);
}

// -------------------------------- assembly ---------------------------------
module part() {
    zlen = span + hole_af + 2;  // cover the three holes with a little margin
    union() {
        for (z = [-span/2, 0, span/2])
            translate([0, 0, z]) hex_peg(peg_af, peg_len);
        bar(zlen);
        for (i = [0 : n_ribs-1])
            rib((i - (n_ribs-1)/2) * rib_pitch, zlen);
    }
}

// print: hex peg tips flat on the bed, ribs up
module part_print() {
    translate([0, peg_len, 0]) part();
}

mode = "print";
if (mode == "print") part_print();
if (mode == "use") part();