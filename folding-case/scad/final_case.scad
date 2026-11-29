$fn=64;
W=84; H=164; T=12; r=6;

module rounded_box(w,h,t,r) {
  hull() {
    for (x=[r,w-r], y=[r,h-r])
      translate([x,y,0]) cylinder(h=t,r=r);
  }
}

module shell_half(top=true) {
  difference() {
    rounded_box(W,H,6,r);
    // cavity
    translate([3,3, top?2: -1]) cube([W-6,H-6,5]);
    // hinge pin holes in leaves (axis along Y)
    for (y=[20,120]) translate([3,y+10,-1]) rotate([-90,0,0]) cylinder(h=8,r=2.6);
  }
  // hinge leaves
  for (y=[20,120]) translate([0,y,0]) cube([6,20,6]);
  // lock tab
  translate([W-12,10, top?6:0]) cube([10,4,3]);
  // 120 stop (top only)
  if (top) translate([W-6,60,6]) cube([4,40,3]);
}

module hinge_pin() { cylinder(h=H+12,r=2.4); }

if (part=="phone_top") shell_half(true);
else if (part=="phone_bottom") shell_half(false);
else if (part=="kbd_top") shell_half(true);
else if (part=="kbd_bottom") shell_half(false);
else if (part=="hinge_pin") hinge_pin();
