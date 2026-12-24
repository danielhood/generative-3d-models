#!/usr/bin/env python3
"""Draw 2D style concepts for the 16th note. Writes concepts.png (needs pycairo).

Units are mm. x = right, z = up, z = 0 is the table.
"""
import math
from pathlib import Path
import cairo

HEIGHT = 100.0
HEAD_A, HEAD_B, HEAD_TILT = 15.5, 11.5, math.radians(18)   # 30 mm wide
HEAD_CUT = 4.5                                             # sliced off the bottom
HEAD_DEPTH = 22.0                                          # front to back
FLAG_DROP = 17.0                                           # spacing of the two flags

HEAD_HALF_H = math.hypot(HEAD_A * math.sin(HEAD_TILT), HEAD_B * math.cos(HEAD_TILT))
HEAD_HALF_W = math.hypot(HEAD_A * math.cos(HEAD_TILT), HEAD_B * math.sin(HEAD_TILT))
HEAD_Z = HEAD_HALF_H - HEAD_CUT


def bezier(p0, p1, p2, p3, n=40):
    return [tuple((1-t)**3*a + 3*(1-t)**2*t*b + 3*(1-t)*t*t*c + t**3*d
                  for a, b, c, d in zip(p0, p1, p2, p3))
            for t in (i / n for i in range(n + 1))]


def head(facets=240):
    pts = []
    for i in range(facets):
        t = 2 * math.pi * i / facets
        u, v = HEAD_A * math.cos(t), HEAD_B * math.sin(t)
        x = u * math.cos(HEAD_TILT) - v * math.sin(HEAD_TILT)
        z = HEAD_Z + u * math.sin(HEAD_TILT) + v * math.cos(HEAD_TILT)
        pts.append((x, max(z, 0.0)))
    return pts


def flag(segments, sx, top):
    """Closed outline from bezier segments given relative to (stem x, flag top)."""
    pts = []
    for seg in segments:
        pts += bezier(*[(sx + x, top + z) for x, z in seg])
    return pts


def line(a, b):
    return [a, a, b, b]


# stem_w, stem_t = stem width and thickness; flag_t = flag thickness
CONCEPTS = [
    dict(key="A", name="Classic engraved", note="Sheet-music look: swelling flags, fine tips",
         stem_w=4.5, stem_t=5.0, flag_t=4.0, round_top=False, facets=240,
         flag=[[(-1, 0), (1, 0), (1.5, 0), (2, 0)],
               [(2, 0), (3, -11), (19, -15), (18, -30)],
               [(18, -30), (18, -33), (17, -36), (15.5, -38)],
               [(15.5, -38), (19, -24), (9, -15), (-1, -13)],
               line((-1, -13), (-1, 0))]),
    dict(key="B", name="Soft & chunky", note="Thick rounded flags, sturdiest, toy-like",
         stem_w=7.0, stem_t=7.0, flag_t=5.0, round_top=True, facets=240,
         flag=[[(-1, 0), (2, 1), (3, 0), (4, -2)],
               [(4, -2), (8, -9), (18, -11), (18, -22)],
               [(18, -22), (18, -26), (17, -28), (15.5, -29)],
               [(15.5, -29), (12, -31), (10.5, -27), (12, -23)],
               [(12, -23), (12, -16), (6, -12), (-1, -11)],
               line((-1, -11), (-1, 0))]),
    dict(key="C", name="Flowing ribbon", note="Calligraphic S-curve flags, most decorative",
         stem_w=4.5, stem_t=5.0, flag_t=3.5, round_top=True, facets=240,
         flag=[[(-1, 0), (0, 0), (1, 0), (2, 0)],
               [(2, 0), (6, -10), (15, -8), (19, -16)],
               [(19, -16), (23, -24), (19, -31), (23, -35)],
               [(23, -35), (13, -34), (18, -23), (12, -18)],
               [(12, -18), (8, -14), (4, -13), (-1, -11)],
               line((-1, -11), (-1, 0))]),
    dict(key="D", name="Faceted modern", note="Straight angular flags, low-poly head",
         stem_w=5.0, stem_t=5.0, flag_t=5.0, round_top=False, facets=24, drop=19.0,
         flag=[line((-1, 0), (2.5, 0)), line((2.5, 0), (15.5, -15)),
               line((15.5, -15), (15.5, -31)), line((15.5, -31), (10.5, -26)),
               line((10.5, -26), (10.5, -18)), line((10.5, -18), (-1, -10)),
               line((-1, -10), (-1, 0))]),
]


def area_centroid(pts):
    a = cx = 0.0
    for (x0, z0), (x1, z1) in zip(pts, pts[1:] + pts[:1]):
        c = x0 * z1 - x1 * z0
        a += c
        cx += (x0 + x1) * c
    return abs(a) / 2, cx / (3 * a)


def geometry(c):
    h = head(c["facets"])
    flat = [x for x, z in h if z <= 1e-9]
    if c["facets"] < 50:       # coarse polygon: scale so height and flat stay true
        low = min(z for _, z in h)
        assert low >= 0
    right = max(x for x, _ in h) - 0.3
    sx = right - c["stem_w"]                      # left edge of stem
    top = HEIGHT - (c["stem_w"] / 2 if c["round_top"] else 0)
    stem = [(sx, HEAD_Z), (right, HEAD_Z), (right, top), (sx, top)]
    flags = [flag(c["flag"], right - 1.0, top - d) for d in (0, c.get("drop", FLAG_DROP))]
    # rough centre of mass in x (flags treated as separate plates)
    parts = []
    ha, hx = area_centroid(h)
    parts.append((ha * HEAD_DEPTH * 0.75, hx))
    parts.append((c["stem_w"] * (top - HEAD_Z - 9) * c["stem_t"], sx + c["stem_w"] / 2))
    for f in flags:
        fa, fx = area_centroid(f)
        parts.append((fa * c["flag_t"], fx))
    com = sum(v * x for v, x in parts) / sum(v for v, _ in parts)
    allx = [x for p in [h, stem] + flags for x, _ in p]
    return dict(head=h, stem=stem, flags=flags, sx=sx, right=right, top=top,
                flat=(min(flat), max(flat)) if flat else (0, 0), com=com,
                xmin=min(allx), xmax=max(allx))


def poly(cr, pts):
    cr.move_to(*pts[0])
    for p in pts[1:]:
        cr.line_to(*p)
    cr.close_path()


def text(cr, x, y, s, size, bold=False, centre=False, grey=0.1):
    cr.select_font_face("Sans", 0, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size)
    cr.set_source_rgb(grey, grey, grey)
    if centre:
        x -= cr.text_extents(s).width / 2
    cr.move_to(x, y)
    cr.show_text(s)


def dim(cr, x0, y0, x1, y1):
    cr.set_source_rgb(0.75, 0.25, 0.1)
    cr.set_line_width(1.2)
    cr.move_to(x0, y0); cr.line_to(x1, y1); cr.stroke()
    dx, dy = (0, 5) if y0 == y1 else (5, 0)
    for x, y in ((x0, y0), (x1, y1)):
        cr.move_to(x - dx, y - dy); cr.line_to(x + dx, y + dy); cr.stroke()


PW, PH, S = 520, 700, 5.0     # panel size in px, px per mm
W, H = PW * 4, PH + 70
surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
cr = cairo.Context(surf)
cr.set_source_rgb(0.97, 0.96, 0.94); cr.paint()
text(cr, W / 2, 42, "16th note, 100 mm tall: style concepts (front and side views)", 28, True, True)

for i, c in enumerate(CONCEPTS):
    g = geometry(c)
    ox, base = i * PW + 140, 70 + 600
    X = lambda x: ox + x * S
    Z = lambda z: base - z * S
    cr.set_source_rgb(1, 1, 1); cr.rectangle(i * PW + 10, 60, PW - 20, PH); cr.fill()
    text(cr, i * PW + PW / 2, 92, f'{c["key"]}.  {c["name"]}', 24, True, True)
    text(cr, i * PW + PW / 2, 116, c["note"], 16, False, True, 0.4)

    # table line
    cr.set_source_rgb(0.7, 0.7, 0.7); cr.set_line_width(1.5)
    cr.move_to(i * PW + 30, base); cr.line_to(i * PW + PW - 30, base); cr.stroke()

    # front view
    cr.set_source_rgb(0.12, 0.12, 0.14)
    for pts in [g["head"], g["stem"]] + g["flags"]:
        poly(cr, [(X(x), Z(z)) for x, z in pts]); cr.fill()
    if c["round_top"]:
        r = c["stem_w"] / 2
        cr.arc(X(g["sx"] + r), Z(g["top"]), r * S, 0, 2 * math.pi); cr.fill()

    # side view: head is an ellipsoid cut flat, stem and flags are slabs
    sc = i * PW + 430
    head_top = HEAD_Z + HEAD_HALF_H
    side = []
    for k in range(c["facets"]):
        t = 2 * math.pi * k / c["facets"]
        side.append((sc + HEAD_DEPTH / 2 * math.cos(t) * S,
                     Z(max(HEAD_Z + HEAD_HALF_H * math.sin(t), 0))))
    cr.set_source_rgb(0.35, 0.35, 0.38)
    poly(cr, side); cr.fill()
    st = c["stem_t"]
    cr.rectangle(sc - st / 2 * S, Z(HEIGHT), st * S, (HEIGHT - HEAD_Z) * S); cr.fill()
    ft = c["flag_t"]
    fz = [z for f in g["flags"] for _, z in f]
    cr.set_source_rgb(0.5, 0.5, 0.53)
    cr.rectangle(sc - ft / 2 * S, Z(min(max(fz), HEIGHT)), ft * S, (min(max(fz), HEIGHT) - min(fz)) * S); cr.fill()
    text(cr, sc, base + 22, "side", 15, False, True, 0.45)
    text(cr, X(0), base + 22, "front", 15, False, True, 0.45)

    # dimensions
    hx = i * PW + 44
    dim(cr, hx, Z(0), hx, Z(HEIGHT))
    cr.save(); cr.translate(hx - 8, Z(50)); cr.rotate(-math.pi / 2)
    text(cr, 0, 0, "100 mm", 15, False, True); cr.restore()
    dim(cr, X(-HEAD_HALF_W), base + 40, X(HEAD_HALF_W), base + 40)
    text(cr, X(0), base + 60, f"head {2 * HEAD_HALF_W:.0f} mm, {HEAD_DEPTH:.0f} deep", 14, False, True)
    f0, f1 = g["flat"]
    cr.set_source_rgb(0.9, 0.35, 0.1); cr.set_line_width(4)
    cr.move_to(X(f0), base); cr.line_to(X(f1), base); cr.stroke()
    text(cr, sc, base + 44, f"flat {f1 - f0:.0f} x {HEAD_DEPTH * math.sqrt(1 - (HEAD_Z / HEAD_HALF_H) ** 2):.0f} mm", 14, False, True, 0.3)
    text(cr, sc, base + 62, "(orange)", 14, False, True, 0.45)

    print(f'{c["key"]}: width {g["xmax"] - g["xmin"]:.1f}  flat {f0:.1f}..{f1:.1f}  '
          f'centre of mass x {g["com"]:.1f}  margin {f1 - g["com"]:.1f}')

out = Path(__file__).with_name("concepts.png")
surf.write_to_png(str(out))
print(out)
