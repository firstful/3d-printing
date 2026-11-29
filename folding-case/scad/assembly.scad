use <final_case.scad>

angle = is_undef(angle) ? 0 : angle;

// Phone half (fixed)
shell_half(false);
translate([0,0,6]) shell_half(true);

// Hinge pin along Y
translate([3,20,3]) rotate([-90,0,0]) hinge_pin();

// Keyboard half (rotates 0..120 deg about Y)
rotate([0,angle,0]) {
  translate([0,0,0]) {
    shell_half(false);
    translate([0,0,6]) shell_half(true);
  }
}
