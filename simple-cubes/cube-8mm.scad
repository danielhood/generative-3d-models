// 8 mm cube
//
// The simplest part in the repo: a solid cube, 8 mm on every side, with one
// corner at the origin so it sits on the bed with its faces on the axes.
//
//     openscad -o cube-8mm.stl cube-8mm.scad

/* [Cube] */
size = 8;   // edge length, mm

cube(size);
