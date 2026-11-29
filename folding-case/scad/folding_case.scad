// Folding case using reference STLs for contours.
$fn=40;

module phone_side() {
    import("../Orig/Pixel6a-phone-case.stl");
}

module kbd_side() {
    import("../Orig/rii.stl");
}

phone_side();
translate([120,0,0]) kbd_side();

// simple hinge block
translate([76,0,0]) cube([4, 155, 4]);