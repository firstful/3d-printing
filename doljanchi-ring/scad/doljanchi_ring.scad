// =====================================================================
//  돌잔치반지  -  Korean doljanchi (first-birthday) ring
//
//  Style taken from the reference photos:
//    * BROAD front panel that tapers over a long smooth shoulder to a
//      THIN back band   ->  front_height : back_height = 11.6 : 2.4
//    * the panel holds its full height across a wide arc (flat_half_deg)
//      and then falls away, so the face reads as a panel, not a dome
//    * the panel top is a gentle ARCH (crown_frac), never a sphere
//    * the raised Hangul glyph stands proud of the face and is WRAPPED
//      on the panel's cylindrical surface, so it follows the curve of
//      the ring exactly like the reference
//    * rounded band edges (comfort) and a rolled top edge on the panel
//
//  Print upright (band flat side down on the plate).  No supports needed.
//  Units: millimetres.
// =====================================================================

character       = "킵";          // Hangul: "킵" = Kip
inner_diameter  = 16.0;          // toddler / 1st-birthday size
band_thickness  = 1.8;           // radial wall thickness
back_height     = 2.4;           // axial height of the THIN back band
front_height    = 11.6;          // axial height of the BROAD front panel

flat_half_deg   = 38;            // panel is at full height to +-38 deg
shoulder_deg    = 42;            // shoulder run  38 deg -> 80 deg
crown_frac      = 0.10;          // arch across the panel top (0 = flat)

edge_round      = 0.45;          // round on the bottom outer band edge
inner_round     = 0.35;          // comfort round on the bore edges
top_round_max   = 1.60;          // rolled round on the top edge of the panel

emboss_height   = 1.00;          // relief depth of the Hangul glyph
font_name       = "Noto Sans CJK KR:style=Bold";
font_size       = 7.1;           // -> glyph ~8.5 x 9.3 mm  (0.80 x face)
bold_amount     = 0.14;          // dilate the glyph so FDM strokes are solid
corner_round    = 0.35;          // round the stroke terminals (reference look)
char_widen      = 1.12;          // widen the glyph (reference glyphs are wide)
char_z          = 5.8;           // glyph centre height on the face

step_deg        = 4;             // angular resolution of the sweep
$fn = 120;

inner_r = inner_diameter / 2;
outer_r = inner_r + band_thickness;

// ---------------------------------------------------------------------
//  profile maths
// ---------------------------------------------------------------------
function clamp01(x) = min(max(x, 0), 1);
function sstep(x)   = x * x * (3 - 2 * x);

// angular distance from the front face (front is at a = +90 deg)
function ang_dist(a) = abs(a - 90);

// axial height of the band at angle a
function height_at(a) =
    let(d = ang_dist(a),
        // gentle arch across the flat top of the panel
        plateau = 1 - crown_frac * pow(min(d / flat_half_deg, 1), 2),
        // shoulder ramp down to the thin band
        t = clamp01((flat_half_deg + shoulder_deg - d) / shoulder_deg))
    back_height + (front_height - back_height) * sstep(t) * plateau;

// quarter-circle points
function arc(cx, cy, r, a0, a1, n) =
    [for (i = [0 : n - 1])
        [cx + r * cos(a0 + (a1 - a0) * i / n),
         cy + r * sin(a0 + (a1 - a0) * i / n)]];

// rounded meridian cross-section in (radius, axial) local coords
//   x: 0 (inner bore) .. ro (outer surface),  y: 0 (bottom) .. h (top)
//   rbo/rto = convex rounds (print cleanly)   rbi/rti = bore comfort rounds
function band_profile(ro, h) =
    let(rbo = min(edge_round,    0.20 * h, 0.45 * ro),
        rto = min(top_round_max, 0.22 * h, 0.45 * ro),
        rbi = min(inner_round,   0.30 * h, 0.45 * ro),
        rti = min(inner_round,   0.30 * h, 0.45 * ro))
    concat(
        arc(ro - rbo, rbo, rbo, -90,   0, 5),   // bottom outer round
        arc(ro - rto, h - rto, rto,   0,  90, 7), // top outer round (rolled edge)
        arc(rti, h - rti, rti,  90, 180, 4),   // top bore round (concave, prints)
        arc(rbi, rbi, rbi, 180, 270, 4)        // bottom bore round
    );

// ---------------------------------------------------------------------
//  geometry
// ---------------------------------------------------------------------
// One tangential slice of the band at angle a, built from the rounded
// meridian profile above.
module wedge(a) {
    ro = outer_r - inner_r;
    h  = height_at(a);
    sw = 2 * outer_r * sin(step_deg / 2) + 0.25;   // tangential slice width
    rotate([0, 0, a])
        translate([inner_r, sw / 2, 0])
            rotate([90, 0, 0])
                linear_extrude(height = sw)
                    polygon(band_profile(ro, h));
}

module ring_body() {
    difference() {
        union() {
            for (a = [-180 : step_deg : 180 - step_deg])
                hull() { wedge(a); wedge(a + step_deg); }
        }
        // exact circular bore
        translate([0, 0, -2]) cylinder(h = front_height + 4, r = inner_r);
    }
}

module embossed_char() {
    // The glyph is drawn flat on the XZ plane and then intersected with a
    // cylindrical shell centred on the ring axis, so the relief is wrapped
    // around the ring's circumference exactly like the reference photos.
    intersection() {
        // glyph prism, extruded inwards from just outside the face
        translate([0, outer_r + emboss_height + 0.8, char_z])
            rotate([90, 0, 0])
                linear_extrude(height = band_thickness + emboss_height + 2.0)
                    // erode+dilate rounds the convex stroke terminals,
                    // then offset(r=+) dilates -> solid FDM strokes
                    offset(r = bold_amount)
                        offset(r =  corner_round)
                            offset(r = -corner_round)
                                scale([char_widen, 1])
                                    mirror([1, 0, 0])   // horizontal mirror so it reads correctly from outside
                                        text(character, size = font_size, font = font_name,
                                             halign = "center", valign = "center");
        // cylindrical shell that follows the face radius
        difference() {
            cylinder(h = front_height + 2, r = outer_r + emboss_height);
            translate([0, 0, -1]) cylinder(h = front_height + 4, r = outer_r - 0.08);
        }
        // front half only
        translate([-outer_r, 0, -1]) cube([outer_r * 2, outer_r * 2, front_height + 4]);
    }
}

module doljanchi_ring() {
    union() {
        ring_body();
        embossed_char();
    }
}

doljanchi_ring();

echo(str("Inner diameter  : ", inner_diameter, " mm"));
echo(str("Outer diameter  : ", inner_diameter + 2 * band_thickness, " mm"));
echo(str("Front panel high: ", front_height, " mm  (", flat_half_deg * 2, " deg full height)"));
echo(str("Back band high  : ", back_height, " mm"));
echo(str("front : back    : ", front_height / back_height, " : 1"));
echo(str("Relief depth     : ", emboss_height, " mm"));
echo(str("Character        : ", character));
