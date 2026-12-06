# Flower pot

Small tapered flower pot. `flower-pot.scad` is the source for `flower-pot.stl`:

    openscad -o flower-pot.stl flower-pot.scad

## Dimensions (as verified in the exported mesh)

| | |
|---|---|
| Interior diameter | 42 mm at the floor, 52 mm at the rim (straight taper) |
| Wall | 3 mm (horizontal) |
| Lip | top 16 mm, 5 mm wall (2 mm proud of the body), outer 61.7 mm just below the rounding |
| Rim edges | inner and outer top edges of the lip rounded, 1.5 mm radius (2 mm flat left on top) |
| Under the lip | 45 degree chamfer, z = 42 to 44 mm, so it prints without supports |
| Floor | 3 mm |
| Drain | one 10 mm hole through the centre of the floor |
| Overall | 61.7 x 61.7 x 60 mm |
| Volume | 38.05 cm^3 |

Single watertight shell, checked with `../utilities/mesh_check.py`.

## Choices

Height (`height`, 60 mm), floor thickness (`floor_t`, 3 mm, same as the wall) and rim rounding (`edge_r`, 1.5 mm)
are parameters at the top of the `.scad`. "Width of the upper lip 5 mm" is read
as the wall width in the lip band, so the lip stands 2 mm proud of the 3 mm
body wall.

## Printing

Upright, open end up, no supports.
