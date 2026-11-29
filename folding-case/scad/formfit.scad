phone="../Orig/Pixel6a-phone-case.stl";
r=2;
module outer() {
  minkowski() {
    import(phone);
    sphere(r=r);
  }
}
module inner() {
  scale([1.02,1.02,1.02]) import(phone);
}
difference() {
  outer();
  inner();
}
