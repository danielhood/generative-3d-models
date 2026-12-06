# Simple cubes

Solid cubes, one corner at the origin (extending to +size on each axis),
sitting flat on the bed with their faces on the axes. Each `.scad` is the
source for the STL of the same name:

    openscad -o cube-8mm.stl   cube-8mm.scad
    openscad -o cube-7.5mm.stl cube-7.5mm.scad
    openscad -o cube-7.8mm.stl cube-7.8mm.scad

Files are named `cube-<size>mm.<ext>`. To add another size, copy a `.scad`,
change `size` and the name, and export.

## Sizes (as verified in the exported meshes)

| File | Size | Volume |
|---|---|---|
| `cube-8mm.stl` | 8.0 x 8.0 x 8.0 mm | 512.000 mm^3 |
| `cube-7.8mm.stl` | 7.8 x 7.8 x 7.8 mm | 474.552 mm^3 |
| `cube-7.5mm.stl` | 7.5 x 7.5 x 7.5 mm | 421.875 mm^3 |

Each is a single watertight shell (12 triangles), checked with
`../utilities/mesh_check.py`.

## Printing

Flat on the bed, no supports. The three sizes are close together on purpose:
printing them and measuring with calipers is a quick check of the printer's
dimensional error, and of how it scales between nearby sizes.
