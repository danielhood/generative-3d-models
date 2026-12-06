// Small tapered flower pot
//
// Printed upright, open end up, no supports. A single revolved profile:
//
//   * interior tapers from 42 mm (floor) to 52 mm (rim)
//   * 3 mm wall (measured horizontally) and 3 mm floor
//   * the top 16 mm is a lip with a 5 mm wall, i.e. 2 mm proud of the body;
//     a short chamfer under the lip (z 42 to 44, ~43 degrees) keeps it printable without supports
//   * the inner and outer edges of the lip's top are rounded (1.5 mm radius)
//   * one 10 mm drain hole through the centre of the floor
//
//     openscad -o flower-pot.stl flower-pot.scad

/* [Interior] */
d_top    = 52;   // interior diameter at the rim, mm
d_bottom = 42;   // interior diameter at the floor, mm

/* [Walls] */
wall      = 3;   // body wall, mm (horizontal)
floor_t   = 3;   // floor thickness, mm   (ASSUMED - not in the brief)
lip_wall  = 5;   // wall width in the lip, mm
lip_h     = 16;  // height of the lip at full width, mm

/* [Overall] */
height = 60;     // total height, mm

/* [Rim] */
edge_r = 1.5;    // radius on the lip's inner and outer top edges, mm

/* [Drain] */
hole_d = 10;     // single central hole, mm

$fn = 180;

lip_step = lip_wall - wall;           // 2 mm: how far the lip stands proud
function r_in(z) = d_bottom/2 + (d_top - d_bottom)/2 * (z - floor_t) / (height - floor_t);
z_lip    = height - lip_h;            // bottom of the full-width lip
z_cham   = z_lip - lip_step;          // chamfer start (steps out 2.175 over 2 mm of height)

// Outer profile (r, z), going up the outside, then down the inside.
// Floor is flat across the whole base; hole is subtracted afterwards.
outer = [
    [r_in(0) + wall,           0],
    [r_in(z_cham) + wall,      z_cham],
    [r_in(z_lip) + lip_wall,   z_lip],
    [r_in(height) + lip_wall,  height]
];
inner = [
    [r_in(height),             height],
    [r_in(floor_t),            floor_t]
];

module profile() polygon(concat([[0, 0]], outer, inner, [[0, floor_t]]));

// Round only the two convex corners at the rim. Offsetting the whole profile
// would erase the 3 mm wall, so offset just a slice of the lip (>= 2*edge_r
// wide), and splice that slice's rounded top onto the untouched profile above
// z_cut. z_lip + 3 is clear of the artificial corners the slice's own cut
// creates (they are rounded too, but only within edge_r of z_lip).
z_cut = z_lip + 3;
module profile_rounded() {
    union() {
        intersection() {
            profile();
            translate([0, -1]) square([100, z_cut + 1]);
        }
        intersection() {
            offset(r = edge_r, $fn = 24) offset(delta = -edge_r)
                intersection() {
                    profile();
                    translate([0, z_lip]) square([100, lip_h + 1]);
                }
            translate([0, z_cut]) square([100, height]);
        }
    }
}

difference() {
    rotate_extrude() profile_rounded();
    translate([0, 0, -1]) cylinder(d = hole_d, h = floor_t + 2);
}
