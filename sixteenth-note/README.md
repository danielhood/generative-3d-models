# 16th note

A free-standing sixteenth note, 100 mm tall, that stands on a flat cut into the
bottom of the note head. Style C, "flowing ribbon", from `concepts.png`.

![preview](preview.png)

## Size (read back from the exported mesh)

| | |
|---|---|
| Overall (x, y, z) | 52.0 x 22.0 x 100.0 mm |
| Note head | about 30 mm wide, 22 mm deep |
| Flat | 26.3 mm side to side, 17.2 mm front to back at its widest |
| Volume | 10.6 cm^3 (about 13 g of PLA, solid) |

`mesh_check.py`: manifold, consistent winding, one shell.

## Printing

* **Print it solid (100% infill).** The flags pull the weight toward one side.
  Solid, it has to tip about 16 degrees to fall; with 15% infill the head is
  light and that drops to about 5 degrees. These are estimates from the mesh,
  not a test print.
* Print it standing on its flat. **Supports are needed** under the flags.
* The flags are 3.5 mm thick and the stem is 4.5 x 5 mm, so handle gently when
  removing supports.

Not yet printed.

## Regenerating

    openscad -o sixteenth_note.stl sixteenth_note.scad
    python3 make_concepts.py    # redraws the 2D concepts (needs pycairo)

All dimensions are named at the top of `sixteenth_note.scad`.

## Differences from the concept drawing

The bottom of the head is filled out slightly toward the stem side (`heel_x`,
`heel_r`), so that the flat reaches further under the flags. The tip of the upper
flag meets the lower flag, as drawn, which also braces the two.
