#!/usr/bin/env python3
"""Generate flower-pot.slvs: the flower pot as ONE revolved SolveSpace profile.

    python3 build_flower_pot_slvs.py     # writes flower-pot.slvs beside this file

The same part as flower-pot.scad, so the two can be compared (see README).

The pot is a body of revolution, so there is a single sketch -- the half
cross-section, drawn in the XZ plane with sketch-u = radius and sketch-v = height
-- and a single lathe about the Z axis.  The 10 mm drain hole needs no feature of
its own: the profile starts at r = 5, so the revolve leaves the hole behind.

Profile, anticlockwise from the hole wall at the bottom (r, z):

    A  hole edge, bottom            B  outer body, bottom
    C  outer body, under the lip    D  lip, bottom of the full-width band
    E..F  outer 1.5 mm round        F..G  flat top of the lip
    G..H  inner 1.5 mm round        I  inner wall, floor      J  hole edge, floor

Design intent is kept as dimensions rather than as derived coordinates:

  * inner wall: a line through I (r 21, z 3) and the virtual rim corner V
    (r 26, z 60).  V is a construction point; the rim's real corner is rounded
    away, so without V "52 mm at the rim" would have nothing to hang on.
  * body wall 3 mm and lip wall 5 mm: each is the HORIZONTAL distance from the
    inner wall, measured with a construction line from a point K on the inner
    wall; the outer lines are then PARALLEL to the inner wall.
  * heights are z of the points: floor 3, chamfer 42..44 (lip band 44..60), top 60.
  * both rim rounds: tangent to the wall and to the flat top, 3 mm diameter.

What SolveSpace needs that OpenSCAD did not: none of the "offset only a slice of
the lip" trick (the .scad's rounding had to dodge offset() erasing the 3 mm wall).
A tangent arc is a constraint, so the round cannot disturb anything else.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "utilities"))

from slvs_write import (Sketch, print_dof_report, REQ_DATUM_POINT,
                        ENT_ORIGIN, ENT_XY_WORKPLANE, ENT_YZ_WORKPLANE,
                        UNION, POINTS_COINCIDENT, HORIZONTAL, VERTICAL,
                        PT_PT_DISTANCE, PT_PLANE_DISTANCE, PT_IN_PLANE,
                        PT_ON_LINE, PARALLEL, ARC_LINE_TANGENT, EQUAL_RADIUS,
                        DIAMETER)

# ---- the brief ------------------------------------------------------------
D_TOP, D_BOT = 52.0, 42.0        # interior diameter at rim / floor
WALL, LIP_WALL = 3.0, 5.0        # body / lip wall (horizontal)
FLOOR = 3.0
HEIGHT = 60.0
LIP_H = 16.0                     # full-width band
CHAMFER_DZ = LIP_WALL - WALL     # the underside steps out over this height
EDGE_R = 1.5
HOLE_D = 10.0

R_TOP, R_BOT, HOLE_R = D_TOP / 2, D_BOT / 2, HOLE_D / 2
Z_LIP = HEIGHT - LIP_H           # 44
Z_CHAM = Z_LIP - CHAMFER_DZ      # 42


# ---- seed geometry: every param must already hold its solved value ---------
SLOPE = (R_TOP - R_BOT) / (HEIGHT - FLOOR)          # d(radius)/dz of the inner wall
S = math.sqrt(1 + SLOPE * SLOPE)


def r_in(z):
    return R_BOT + SLOPE * (z - FLOOR)


def seeds():
    p = {}
    p["A"] = (HOLE_R, 0.0)
    p["B"] = (r_in(0) + WALL, 0.0)
    p["C"] = (r_in(Z_CHAM) + WALL, Z_CHAM)
    p["D"] = (r_in(Z_LIP) + LIP_WALL, Z_LIP)
    # outer round: centre ER inside the lip wall (towards -r), ER below the top
    z0 = HEIGHT - EDGE_R - EDGE_R * SLOPE / S
    p["E"] = (r_in(z0) + LIP_WALL, z0)
    p["O1"] = (p["E"][0] - EDGE_R / S, HEIGHT - EDGE_R)
    p["F"] = (p["O1"][0], HEIGHT)
    # inner round: centre ER into the material (towards +r), ER below the top
    z1 = HEIGHT - EDGE_R + EDGE_R * SLOPE / S
    p["H"] = (r_in(z1), z1)
    p["O2"] = (p["H"][0] + EDGE_R / S, HEIGHT - EDGE_R)
    p["G"] = (p["O2"][0], HEIGHT)
    p["I"] = (R_BOT, FLOOR)
    p["J"] = (HOLE_R, FLOOR)
    p["V"] = (R_TOP, HEIGHT)
    p["KC"] = (r_in(Z_CHAM), Z_CHAM)
    p["KD"] = (r_in(Z_LIP), Z_LIP)
    return p


def build():
    P = seeds()
    sk = Sketch()
    g, wp = sk.workplane_group("pot-profile", ENT_ORIGIN, (1.0, 0.0, 0.0), (0.0, 0.0, 1.0))

    def line(a, b, construction=False):
        return sk.line(g, wp, P[a] if isinstance(a, str) else a,
                       P[b] if isinstance(b, str) else b, construction)

    def con(t, **kw):
        return sk.constraint(t, g, wp, **kw)

    # -- the profile (8 lines, 2 arcs), anticlockwise -----------------------
    L1 = line("A", "B")                 # bottom
    L2 = line("B", "C")                 # outer body wall
    L3 = line("C", "D")                 # chamfer under the lip
    L4 = line("D", "E")                 # lip outer wall
    A1 = sk.arc(g, wp, P["O1"], P["E"], P["F"])     # outer round
    L5 = line("F", "G")                 # flat top
    A2 = sk.arc(g, wp, P["O2"], P["G"], P["H"])     # inner round
    L6 = line("H", "I")                 # inner wall
    L7 = line("I", "J")                 # floor
    L8 = line("J", "A")                 # hole wall
    joints = [(L1[2], L2[1]), (L2[2], L3[1]), (L3[2], L4[1]), (L4[2], A1[2]),
              (A1[3], L5[1]), (L5[2], A2[2]), (A2[3], L6[1]), (L6[2], L7[1]),
              (L7[2], L8[1]), (L8[2], L1[1])]
    for a, b in joints:
        con(POINTS_COINCIDENT, ptA=a, ptB=b)

    # -- construction: axis, virtual rim corner, wall gauges ----------------
    axis = line((0.0, 0.0), (0.0, HEIGHT), construction=True)
    con(PT_IN_PLANE, ptA=axis[1], entityA=ENT_YZ_WORKPLANE)      # x = 0
    con(PT_IN_PLANE, ptA=axis[1], entityA=ENT_XY_WORKPLANE)      # z = 0
    con(VERTICAL, entityA=axis[0])
    con(PT_PLANE_DISTANCE, valA=HEIGHT, ptA=axis[2], entityA=ENT_XY_WORKPLANE)

    rv = sk._request(REQ_DATUM_POINT, g, wp, [P["V"]], construction=False)
    V = (rv << 16) | 0
    con(PT_PLANE_DISTANCE, valA=R_TOP, ptA=V, entityA=ENT_YZ_WORKPLANE)    # 52 mm rim
    con(PT_PLANE_DISTANCE, valA=HEIGHT, ptA=V, entityA=ENT_XY_WORKPLANE)

    def wall_gauge(corner, k, width):
        """Horizontal construction line from K (on the inner wall) to `corner`."""
        gl = line(k, corner, construction=True)
        con(POINTS_COINCIDENT, ptA=gl[2], ptB=corner_pt[corner])
        con(PT_ON_LINE, ptA=gl[1], entityA=L6[0])
        con(HORIZONTAL, entityA=gl[0])
        con(PT_PT_DISTANCE, valA=width, ptA=gl[1], ptB=gl[2])
        return gl

    corner_pt = {"C": L2[2], "D": L3[2]}

    # -- inner wall: through I and the virtual rim corner V -----------------
    con(PT_PLANE_DISTANCE, valA=R_BOT, ptA=L6[2], entityA=ENT_YZ_WORKPLANE)   # 42 mm floor
    con(PT_PLANE_DISTANCE, valA=FLOOR, ptA=L6[2], entityA=ENT_XY_WORKPLANE)
    con(PT_ON_LINE, ptA=V, entityA=L6[0])

    # -- floor and hole -----------------------------------------------------
    con(HORIZONTAL, entityA=L7[0])
    con(VERTICAL, entityA=L8[0])
    con(PT_PLANE_DISTANCE, valA=HOLE_R, ptA=L8[2], entityA=ENT_YZ_WORKPLANE)  # 10 mm hole
    con(HORIZONTAL, entityA=L1[0])
    con(PT_IN_PLANE, ptA=L1[2], entityA=ENT_XY_WORKPLANE)                     # bed face

    # -- outer walls --------------------------------------------------------
    con(PARALLEL, entityA=L2[0], entityB=L6[0])
    con(PARALLEL, entityA=L4[0], entityB=L6[0])
    con(PT_PLANE_DISTANCE, valA=Z_CHAM, ptA=L2[2], entityA=ENT_XY_WORKPLANE)
    con(PT_PLANE_DISTANCE, valA=Z_LIP, ptA=L3[2], entityA=ENT_XY_WORKPLANE)
    wall_gauge("C", "KC", WALL)
    wall_gauge("D", "KD", LIP_WALL)

    # -- top and the two rounds --------------------------------------------
    con(HORIZONTAL, entityA=L5[0])
    con(PT_PLANE_DISTANCE, valA=HEIGHT, ptA=L5[1], entityA=ENT_XY_WORKPLANE)
    con(ARC_LINE_TANGENT, entityA=A1[0], entityB=L4[0], other=False)
    con(ARC_LINE_TANGENT, entityA=A1[0], entityB=L5[0], other=True)
    con(ARC_LINE_TANGENT, entityA=A2[0], entityB=L5[0], other=False)
    con(ARC_LINE_TANGENT, entityA=A2[0], entityB=L6[0], other=True)
    con(DIAMETER, valA=2 * EDGE_R, entityA=A1[0], other=True)
    con(EQUAL_RADIUS, entityA=A1[0], entityB=A2[0])

    sk.lathe("flower-pot", g, axis[0], axis[1], combine=UNION)
    return sk


if __name__ == "__main__":
    sk = build()
    out = os.path.join(HERE, "flower-pot.slvs")
    sk.write(out)
    print("wrote", out)
    ok = print_dof_report(sk, sk.group_names)
    sys.exit(0 if ok else 1)
