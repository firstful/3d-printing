// ============================================================================
//  hex_ramp_tread — grip/tread insert for the hex ramp
//
//  Three medium-fit hex pegs in one column of holes, joined ONLY by sloped
//  tread planks running parallel to the line through the 3 hex centres
//  (along Z), spaced across X with open gaps. No solid/base plate below the
//  treads — the treads are the sole connection between pillars.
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
// Each tread is a sloped plank running PARALLEL to the line through the 3 hex
// centres (i.e. along Z), spaced across X. Open gaps between planks.
tread_h     = 2.2;      // tread thickness above the ramp surface
tread_w     = 2.4;      // plank width across X
tread_pitch = 3.9;      // centre-to-centre across X
n_treads    = 5;        // number of planks across width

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

// one sloped tread plank: runs along Z (parallel to the 3-hex-centre line),
// sits on the ramp surface, and extends up by tread_h. Planks are spaced
// across X with open gaps between them.
module tread(xc) {
    x0 = xc - tread_w/2;
    x1 = xc + tread_w/2;
    zlen = span + hole_af + 2; // cover all three holes with a little margin
    pts = [
        [x0, slope * x0],
        [x1, slope * x1],
        [x1, slope * x1 + tread_h],
        [x0, slope * x0 + tread_h],
    ];
    translate([0, 0, -zlen/2])
        linear_extrude(height = zlen) polygon(pts);
}

// -------------------------------- assembly ---------------------------------
module part() {
    union() {
        // three pillars (pegs)
        for (z = [-span/2, 0, span/2])
            translate([0, 0, z]) hex_peg(peg_af, peg_len);

        // treads are the sole connection between pillars: sloped planks running
        // parallel to the hex-centre line (along Z), spaced across X with gaps.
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