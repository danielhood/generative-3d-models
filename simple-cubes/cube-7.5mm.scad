// 7.5 mm cube
//
// The simplest part in the repo: a solid cube, 7.5 mm on every side, with one
// corner at the origin so it sits on the bed with its faces on the axes.
//
//     openscad -o cube-7.5mm.stl cube-7.5mm.scad

/* [Cube] */
size = 7.5;  // edge length, mm

cube(size);
