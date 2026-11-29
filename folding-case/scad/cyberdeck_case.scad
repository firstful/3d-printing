// Parametric cyberdeck folding case
$fn=48;

// Common outer dimensions
W=82;  // width (X)
H=162; // height (Y)
T=14;  // thickness (Z)

phone_import="../Orig/Pixel6a-phone-case.stl";

module round_box(w,h,t,r=4) {
    hull() {
        for (x=[r,w-r], y=[r,h-r])
            translate([x,y,0]) cylinder(h=t,r=r);
    }
}

module half_shell(device="phone", top=true) {
    difference() {
        round_box(W,H,T);
        // cavity
        translate([4,4, top ? 6 : 2]) cube([W-8,H-8,8]);
        // hinge barrel cutouts along Y at X=0? use side
    }
    // hinge leaves
    for (i=[0,1]) {
        translate([i*(W-6), 10 + i*0, 0]) cube([6, 20, T]);
    }
}

module hinge_pin() {
    cylinder(h=W+12, r=2.4);
}

// Parts
module phone_top() { half_shell("phone", true); }
module phone_bottom() { half_shell("phone", false); }
module kbd_top() { half_shell("keyboard", true); }
module kbd_bottom() { half_shell("keyboard", false); }

if (part=="phone_top") phone_top();
else if (part=="phone_bottom") phone_bottom();
else if (part=="kbd_top") kbd_top();
else if (part=="kbd_bottom") kbd_bottom();
else if (part=="hinge_pin") hinge_pin();
else phone_top();
