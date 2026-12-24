// Free-standing 16th note, style C "flowing ribbon" (see concepts.png).
// Units are mm. x = right, y = depth, z = up; z = 0 is the table.

/* [Size] */
height = 100;          // table to the top of the stem

/* [Head] */
head_a = 15.5;         // semi-axis along the tilted long side
head_b = 11.5;         // semi-axis across it
head_depth = 22;       // front to back
head_tilt = 18;        // degrees
head_cut = 4.5;        // sliced off the bottom to make the flat
heel_x = 13;           // how far the flat reaches toward the stem side
heel_r = 5;            // roundness of that heel

/* [Stem and flags] */
stem_w = 4.5;
stem_t = 5;
flag_t = 3.5;
flag_drop = 17;        // spacing of the two flags

/* [Output] */
part = "all";          // [all, head, stem, flags]

$fn = 96;

head_half_h = norm([head_a * sin(head_tilt), head_b * cos(head_tilt)]);
head_half_w = norm([head_a * cos(head_tilt), head_b * sin(head_tilt)]);
head_z = head_half_h - head_cut;        // height of the head's centre
stem_right = head_half_w - 0.3;
stem_x = stem_right - stem_w / 2;       // stem axis
stem_top = height - stem_w / 2;         // centre of the rounded top

module head_body() {
    translate([0, 0, head_z])
        rotate([0, -head_tilt, 0])
            scale([head_a, head_depth / 2, head_b])
                sphere(1);
}

// The head, filled out toward the stem side so the flat sits under the weight
// of the flags, then cut off level.
module head() {
    difference() {
        hull() {
            head_body();
            translate([heel_x - heel_r, 0, 0]) cylinder(r = heel_r, h = 0.01);
        }
        translate([-50, -50, -50]) cube([100, 100, 50]);
    }
}

// Elliptical rod with a domed top.
module stem() {
    translate([stem_x, 0, 0])
        scale([1, stem_t / stem_w, 1]) {
            translate([0, 0, head_z])
                cylinder(d = stem_w, h = stem_top - head_z);
            translate([0, 0, stem_top]) sphere(d = stem_w);
        }
}

// Flag outline: cubic Beziers, x from the flag root, z down from its top.
flag_curves = [
    [[-1, 0],   [0, 0],    [1, 0],    [2, 0]],
    [[2, 0],    [6, -10],  [15, -8],  [19, -16]],
    [[19, -16], [23, -24], [19, -31], [23, -35]],
    [[23, -35], [13, -34], [18, -23], [12, -18]],
    [[12, -18], [8, -14],  [4, -13],  [-1, -11]],
];
steps = 40;

function bezier(p, t) =
    pow(1 - t, 3) * p[0] + 3 * pow(1 - t, 2) * t * p[1]
    + 3 * (1 - t) * t * t * p[2] + pow(t, 3) * p[3];

// The last point closes back to the root with a straight edge down the stem.
flag_outline = concat(
    [for (c = flag_curves, i = [0 : steps - 1]) bezier(c, i / steps)],
    [flag_curves[len(flag_curves) - 1][3]]);

module flags() {
    for (drop = [0, flag_drop])
        translate([stem_right - 1, flag_t / 2, stem_top - drop])
            rotate([90, 0, 0])
                linear_extrude(flag_t)
                    polygon(flag_outline);
}

if (part == "all" || part == "head") head();
if (part == "all" || part == "stem") stem();
if (part == "all" || part == "flags") flags();
