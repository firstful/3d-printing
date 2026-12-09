// ============================================================================
//  hex_ramp_tread — grip/tread insert for the hex ramp
//
//  Three medium-fit hex pegs in one column of holes, joined ONLY by sloped
//  tread planks that span across the ramp width (open gaps between planks).
//  No solid/base plate below the treads — the treads are the sole connection
//  between pillars. Peg tops sit at the ramp surface; treads stand above.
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

peg_len   = 2.5;        // peg depth into hole (kept short so it fits the thinnest ramp columns)
hole_pitch= 22.86;      // hole spacing along z

// width across ramp (X). Adjacent columns are 19.8 mm apart; 19.5 mm leaves
// ~0.3 mm total clearance so inserts in adjacent slots just barely don't touch.
bar_w     = 19.5;
span      = hole_pitch * 2;  // 45.72 mm between outer hole centres

// treads: the SOLE connection between the three pillars (no solid base plate).
// Each tread is a sloped plank spanning the full width, with open gaps between.
tread_h   = 2.2;        // tread thickness above the ramp surface
tread_w   = 2.0;        // tread width along z (travel direction)
tread_pitch = 5.715;    // centre-to-centre along z (= span/8, lands on all 3 peg centres)
n_treads  = 9;          // covers the full span; gaps between are open

$fa = 2; $fs = 0.4;

// -------------------------------- helpers ----------------------------------
module hex2d(af) {
    R = af / sqrt(3);
    polygon([for (k = [0:5]) [R * cos(60 * k), R * sin(60 * k)]]);
}

// hex peg (pillar): flat bottom at -len, sloped top mating the ramp surface.
// No flat base plate - the peg just rises to the slope; treads sit on top.
module hex_peg(af, len) {
    w = af;
    difference() {
        translate([0, -len, 0]) rotate([-90, 0, 0])
            linear_extrude(height = len + 10) hex2d(af);
        // cut top to ramp slope (+0.2mm overlap into treads for clean union)
        translate([-w, 0.2, -w])
            linear_extrude(height = 2*w)
            polygon([[-1,-20],[2*w+1,-20],[2*w+1, slope*(2*w+1)],[-1, slope*(-1)]]);
    }
}

// one sloped tread plank: spans full bar_w in X, sits on the ramp surface,
// and extends up by tread_h. This is the only structure between pillars.
module tread(zc) {
    w2 = bar_w / 2;
    pts = [
        [-w2, slope * -w2],
        [ w2, slope *  w2],
        [ w2, slope *  w2 + tread_h],
        [-w2, slope * -w2 + tread_h],
    ];
    translate([0, 0, zc - tread_w/2])
        linear_extrude(height = tread_w) polygon(pts);
}

// -------------------------------- assembly ---------------------------------
module part() {
    union() {
        // three pillars (pegs)
        for (z = [-span/2, 0, span/2])
            translate([0, 0, z]) hex_peg(peg_af, peg_len);

        // treads are the sole connection between pillars: a row of sloped planks
        // with open gaps between them. No continuous base plate.
        total = (n_treads - 1) * tread_pitch;
        for (i = [0 : n_treads-1])
            tread(-total/2 + i * tread_pitch);
    }
}

// print: hex peg tips flat on the bed, ribs up
module part_print() {
    translate([0, peg_len, 0]) part();
}

mode = "print";
if (mode == "print") part_print();
if (mode == "use") part();