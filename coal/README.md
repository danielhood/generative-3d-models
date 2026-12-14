# Coal

Fifteen different irregular lumps of coal, 20 to 50 mm long, for filling a small
bag of coal. No two share a shape: each has its own seed, its own mix of cleaved
facets, and its own dents.

![The fifteen lumps, drawn at a common scale](preview.png)

## Files

| File | Longest (mm) | Size x, y, z (mm) | Volume (mm^3) | Triangles |
|---|---|---|---|---|
| `coal-01.stl` | 35.0 | 34.4 x 35.0 x 26.4 | 14,701 | 4,224 |
| `coal-02.stl` | 24.3 | 24.0 x 24.3 x 9.5 | 2,993 | 4,224 |
| `coal-03.stl` | 45.7 | 45.7 x 41.9 x 32.1 | 24,656 | 3,840 |
| `coal-04.stl` | 30.7 | 30.7 x 22.0 x 17.6 | 5,634 | 2,688 |
| `coal-05.stl` | 50.0 | 47.4 x 50.0 x 28.3 | 27,901 | 4,224 |
| `coal-06.stl` | 20.0 | 20.0 x 17.5 x 12.0 | 1,379 | 3,456 |
| `coal-07.stl` | 39.3 | 38.8 x 39.3 x 14.6 | 11,017 | 4,224 |
| `coal-08.stl` | 26.4 | 26.4 x 23.7 x 12.9 | 2,742 | 3,456 |
| `coal-09.stl` | 43.6 | 43.6 x 43.6 x 28.8 | 20,970 | 4,608 |
| `coal-10.stl` | 32.9 | 30.4 x 32.9 x 30.9 | 10,196 | 4,224 |
| `coal-11.stl` | 47.9 | 38.3 x 47.9 x 14.7 | 14,037 | 3,840 |
| `coal-12.stl` | 22.1 | 21.5 x 22.1 x 15.5 | 2,582 | 4,224 |
| `coal-13.stl` | 37.1 | 30.3 x 37.1 x 14.9 | 4,652 | 3,840 |
| `coal-14.stl` | 28.6 | 28.6 x 23.0 x 25.1 | 7,494 | 4,992 |
| `coal-15.stl` | 41.4 | 30.0 x 41.4 x 20.3 | 9,962 | 3,072 |

The longest dimension runs from 20.0 to 50.0 mm in 15 even steps (20, 22.1,
24.3 ... 50), handed out in a scrambled order so neighbours in the numbering are
not neighbours in size. The shapes are a mix of chunky pieces, flat slabs,
long shards and near-cubes (the thinnest is `coal-02`, 9.5 mm tall). Sizes and
volumes above are read back from the exported meshes.

## Regenerating

    python3 generate_coal.py     # writes coal-01.stl .. coal-15.stl in this folder
    python3 make_preview.py      # redraws preview.png (needs matplotlib too)

Needs Python 3 and numpy. Seeds are fixed, so a re-run reproduces the STLs
byte for byte (checked). It takes about 30 seconds, nearly all of it the
self-intersection test.

To change the set: `COUNT`, `MIN_SIZE`, `MAX_SIZE` and `SHAPE_ORDER` are at the
top of `generate_coal.py`. To get a different set of shapes at the same sizes,
change the seed formula in `make_lump` (`1000 + index * 7919`).

## How a lump is made

1. A box of random proportions (chunky, slab, long or near-cubic), randomly
   rotated.
2. Cleaved by 8 to 14 random planes that bite off corners and edges, giving an
   exact convex polyhedron with flat, irregular facets. Planes that would leave an
   edge shorter than about 3% of the lump are dropped, because those make sliver
   facets.
3. Each facet is split into small triangles (from its centre, then three rounds of
   quartering), and the whole lump is warped by a smooth vector field: broad
   undulation, fine unevenness, and two to four shallow dents. Edges stay sharp
   and faces go slightly uneven.
4. Laid on its largest stable face, which is flattened to the bed, centred on x/y,
   and scaled so the longest dimension hits the lump's target.

The warp moves every vertex by one smooth function of position instead of pushing
each along its own normal. The normal-push version was tried first and made the
surface pass through itself at sharp edges: a thin wedge pushed in from both faces
at once folds over. The generator therefore also tests every lump for
self-intersection and would ease the warp off if it ever found one; all fifteen
passed at full strength.

## Checks

Each STL was run through `../utilities/mesh_check.py`:

* every edge shared by exactly two triangles, winding consistent, outward normals;
* one shell each (no loose pieces);
* no triangle crosses any other (every edge tested against every triangle it does
  not touch: zero crossings in all fifteen);
* all lie on z = 0, with a flat base of 147 to 1,107 mm^2.

## Printing

Each lump sits on its flat base, so it prints without supports. For a bag of coal
the usual treatment is dark filament (black or very dark grey) or a coat of black
or graphite paint, which also hides layer lines. The smallest (`coal-06`, 20 mm)
has a 147 mm^2 base. Not yet printed.
