#!/usr/bin/env python3
"""Generate a set of irregular lumps of coal as STLs (units: mm).

    python3 generate_coal.py            # writes coal-01.stl .. coal-15.stl here

Each lump is built the way a real piece breaks:

 1. Start from an anisotropic box (chunky, slab-like or elongated), randomly
    rotated.
 2. Cleave it: intersect with 8-14 random half-spaces that bite off corners
    and edges. The result is an exact convex polyhedron with flat, irregular
    facets (no external geometry library; the planes are intersected directly).
 3. Subdivide every triangle three times (keeps the facets flat and the mesh
    closed), then warp space with a smooth vector field: broad undulation, fine
    unevenness and a few shallow dents. Edges stay sharp, faces get gently
    uneven, the way coal does. Because the warp is smooth the surface cannot
    fold through itself; an intersection test confirms it for every lump.
 4. Lay the lump on its largest stable face, flatten that face to z = 0 so it
    prints without supports, centre it on x/y, and scale so the longest
    dimension equals the lump's target size.

Every lump has its own fixed seed, so the STLs regenerate byte-for-byte.
Target longest dimensions run from 20 mm to 50 mm in 15 steps.

Needs: Python 3 and numpy.
"""
import math
import os
import struct
import sys

import numpy as np

COUNT = 15
MIN_SIZE = 20.0  # mm, longest dimension of the smallest lump
MAX_SIZE = 50.0  # mm, longest dimension of the largest lump
SUBDIVISIONS = 3

# (name, semi-axes range for the starting box). Axis lengths are drawn
# uniformly from these ranges, then sorted so a >= b >= c.
SHAPES = {
    "chunk": ((1.0, 1.0), (0.75, 0.95), (0.55, 0.85)),
    "slab": ((1.0, 1.0), (0.70, 0.90), (0.28, 0.40)),
    "long": ((1.0, 1.0), (0.42, 0.58), (0.38, 0.55)),
    "block": ((1.0, 1.0), (0.88, 1.0), (0.70, 0.90)),
}
# A mix: mostly chunks, a few slabs, long shards and near-cubes.
SHAPE_ORDER = [
    "chunk", "slab", "block", "long", "chunk",
    "chunk", "slab", "long", "block", "chunk",
    "slab", "chunk", "long", "block", "chunk",
]


def random_rotation(rng):
    q = rng.normal(size=4)
    q /= np.linalg.norm(q)
    w, x, y, z = q
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])


MIN_EDGE = 0.07  # in starting-box units (the box is about 2 across): no tiny facets


def polyhedron_from_planes(N, d):
    """Intersect half-spaces n.x <= d. Returns (vertices, faces, face_plane),
    faces as CCW (seen from outside) index loops."""
    m = len(d)
    pts = []
    for i in range(m):
        for j in range(i + 1, m):
            for k in range(j + 1, m):
                A = N[[i, j, k]]
                if abs(np.linalg.det(A)) < 1e-9:
                    continue
                p = np.linalg.solve(A, d[[i, j, k]])
                if np.all(N @ p <= d + 1e-9):
                    pts.append(p)
    keyed = {}
    for p in pts:
        keyed.setdefault(tuple(np.round(p, 4)), p)
    verts = np.array(list(keyed.values()))

    faces, face_plane = [], []
    for pi, (n, dd) in enumerate(zip(N, d)):
        on = np.where(np.abs(verts @ n - dd) < 1e-4)[0]
        if len(on) < 3:
            continue
        c = verts[on].mean(axis=0)
        u = verts[on[0]] - c
        u /= np.linalg.norm(u)
        v = np.cross(n, u)
        ang = [math.atan2(np.dot(verts[i] - c, v), np.dot(verts[i] - c, u)) for i in on]
        faces.append([int(on[i]) for i in np.argsort(ang)])  # CCW about n
        face_plane.append(pi)
    return verts, faces, face_plane


def face_area(verts, f):
    P = verts[f]
    return sum(0.5 * np.linalg.norm(np.cross(P[a] - P[0], P[a + 1] - P[0]))
               for a in range(1, len(f) - 1))


def cleaved_polyhedron(rng, shape):
    """Return (vertices (n,3), faces) of a convex polyhedron, faces as CCW
    (seen from outside) index loops."""
    ranges = SHAPES[shape]
    ext = np.sort([rng.uniform(*r) for r in ranges])[::-1]

    normals, offsets = [], []
    for axis in range(3):
        for sign in (1, -1):
            n = np.zeros(3)
            n[axis] = sign
            normals.append(n)
            offsets.append(ext[axis])
    for _ in range(int(rng.integers(8, 15))):
        n = rng.normal(size=3)
        n /= np.linalg.norm(n)
        support = math.sqrt(float(np.sum((ext * n) ** 2)))  # ellipsoid reach
        normals.append(n)
        offsets.append(support * rng.uniform(0.62, 0.90))
    R = random_rotation(rng)
    N = np.array(normals) @ R.T
    d = np.array(offsets)

    # Drop cleave planes (never the six box planes) that leave a very short
    # edge: those make sliver facets that fold over when the surface is roughened.
    alive = list(range(len(d)))
    while True:
        verts, faces, face_plane = polyhedron_from_planes(N[alive], d[alive])
        worst = None  # (edge length, plane index to drop)
        for fi, f in enumerate(faces):
            for a in range(len(f)):
                length = np.linalg.norm(verts[f[a]] - verts[f[(a + 1) % len(f)]])
                if length < MIN_EDGE and (worst is None or length < worst[0]):
                    owner = alive[face_plane[fi]]
                    # the neighbouring face across this edge
                    others = [alive[face_plane[fj]] for fj, g in enumerate(faces)
                              if fj != fi and f[a] in g and f[(a + 1) % len(f)] in g]
                    candidates = [p for p in [owner] + others if p >= 6]
                    if candidates:
                        worst = (length, candidates[0] if len(candidates) == 1 else
                                 min(candidates, key=lambda p: face_area(
                                     verts, faces[face_plane.index(alive.index(p))])))
        if worst is None:
            return verts, faces
        alive.remove(worst[1])


def stable_base(verts, faces):
    """Index of the largest face the centre of mass rests over."""
    centroid = verts.mean(axis=0)
    best, best_area = None, -1.0
    for fi, f in enumerate(faces):
        P = verts[f]
        n = np.cross(P[1] - P[0], P[2] - P[0])
        n /= np.linalg.norm(n)
        area = 0.0
        for a in range(1, len(f) - 1):
            area += 0.5 * np.linalg.norm(np.cross(P[a] - P[0], P[a + 1] - P[0]))
        q = centroid - np.dot(centroid - P[0], n) * n  # drop onto the face plane
        inside = all(
            np.dot(np.cross(P[(a + 1) % len(f)] - P[a], q - P[a]), n) > 0.02
            for a in range(len(f))
        )
        if inside and area > best_area:
            best, best_area = fi, area
    return best if best is not None else 0


def rotate_to_down(n):
    """Rotation taking unit vector n onto -z."""
    t = np.array([0.0, 0.0, -1.0])
    v = np.cross(n, t)
    s = np.linalg.norm(v)
    c = float(np.dot(n, t))
    if s < 1e-12:
        return np.eye(3) if c > 0 else np.diag([1.0, -1.0, -1.0])
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K * ((1 - c) / s ** 2)


def subdivide(verts, tris):
    """Midpoint-split every triangle in four (shared edge midpoints)."""
    verts = [tuple(v) for v in verts]
    mid = {}

    def midpoint(a, b):
        key = (a, b) if a < b else (b, a)
        if key not in mid:
            va, vb = np.array(verts[a]), np.array(verts[b])
            verts.append(tuple((va + vb) / 2))
            mid[key] = len(verts) - 1
        return mid[key]

    out = []
    for a, b, c in tris:
        ab, bc, ca = midpoint(a, b), midpoint(b, c), midpoint(c, a)
        out += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
    return np.array(verts), out


def edge_triangle_crossings(verts, tris):
    """Number of (edge, triangle) crossings between triangles that do not share
    a vertex: zero means the surface does not pass through itself."""
    F = np.array(tris)
    A, B, C = verts[F[:, 0]], verts[F[:, 1]], verts[F[:, 2]]
    e1, e2 = B - A, C - A
    edges = sorted({(min(u, v), max(u, v)) for a, b, c in tris
                    for u, v in ((a, b), (b, c), (c, a))})
    edges = np.array(edges)
    eps, hits = 1e-6, 0
    for s in range(0, len(edges), 200):
        E = edges[s:s + 200]
        P0 = verts[E[:, 0]][:, None, :]
        D = (verts[E[:, 1]] - verts[E[:, 0]])[:, None, :]
        h = np.cross(D, e2[None])
        a = np.einsum("ijk,jk->ij", h, e1)
        ok = np.abs(a) > 1e-12
        f = np.where(ok, 1.0 / np.where(ok, a, 1.0), 0.0)
        sv = P0 - A[None]
        u = f * np.einsum("ijk,ijk->ij", sv, h)
        q = np.cross(sv, e1[None])
        v = f * np.einsum("ijk,ijk->ij", np.broadcast_to(D, q.shape), q)
        t = f * np.einsum("jk,ijk->ij", e2, q)
        cross = ok & (u > eps) & (v > eps) & (u + v < 1 - eps) & (t > eps) & (t < 1 - eps)
        shares = np.zeros_like(cross)
        for col in range(3):
            shares |= (F[None, :, col] == E[:, 0, None]) | (F[None, :, col] == E[:, 1, None])
        hits += int((cross & ~shares).sum())
    return hits


def make_lump(index, target_size):
    seed = 1000 + index * 7919
    rng = np.random.default_rng(seed)
    shape = SHAPE_ORDER[index - 1]

    verts, faces = cleaved_polyhedron(rng, shape)

    # lay it on its best face
    base = faces[stable_base(verts, faces)]
    P = verts[base]
    nb = np.cross(P[1] - P[0], P[2] - P[0])
    nb /= np.linalg.norm(nb)
    R = rotate_to_down(nb)
    verts = verts @ R.T
    verts[:, 2] -= verts[base, 2].mean()  # base face now at z = 0

    # triangulate each polygon from its centroid (still CCW from outside)
    tris = []
    verts = list(verts)
    for f in faces:
        verts.append(np.mean([verts[i] for i in f], axis=0))  # centroid
        ci = len(verts) - 1
        for a in range(len(f)):
            tris.append((ci, f[a], f[(a + 1) % len(f)]))
    verts = np.array(verts)
    for _ in range(SUBDIVISIONS):
        verts, tris = subdivide(verts, tris)

    on_base = np.abs(verts[:, 2]) < 1e-9
    centre = verts.mean(axis=0)
    extent = np.ptp(verts, axis=0).max()

    # Roughen by warping space, not by pushing each vertex along its own
    # normal: every vertex moves by U(x), one smooth vector field. A slowly
    # varying field cannot fold the surface through itself (a thin wedge pushed
    # in from both faces at once is what went wrong with per-vertex normals).
    U = np.zeros_like(verts)
    for _ in range(4):  # broad undulation
        k = rng.normal(size=3)
        k *= rng.uniform(2.0, 5.0) * 2 * math.pi / extent / np.linalg.norm(k)
        u = rng.normal(size=3)
        u *= rng.uniform(0.010, 0.020) * extent / np.linalg.norm(u)
        U += np.outer(np.sin(verts @ k + rng.uniform(0, 2 * math.pi)), u)
    for _ in range(4):  # fine unevenness
        k = rng.normal(size=3)
        k *= rng.uniform(8.0, 14.0) * 2 * math.pi / extent / np.linalg.norm(k)
        u = rng.normal(size=3)
        u *= rng.uniform(0.002, 0.004) * extent / np.linalg.norm(u)
        U += np.outer(np.sin(verts @ k + rng.uniform(0, 2 * math.pi)), u)
    # a few shallow dents where a chip came away: a smooth push, along one
    # fixed direction, centred on the lump's surface
    for _ in range(int(rng.integers(2, 5))):
        d = rng.normal(size=3)
        d /= np.linalg.norm(d)
        radius = rng.uniform(0.16, 0.30) * extent
        depth = rng.uniform(0.025, 0.06) * extent
        reach = np.max((verts - centre) @ d)  # supporting point in direction d
        dist = np.linalg.norm(verts - (centre + d * reach), axis=1)
        w = np.clip(1 - dist / radius, 0, 1)
        U -= np.outer(depth * (0.5 - 0.5 * np.cos(math.pi * w)), d)
    # Ease the roughening in over the lowest fifth of the lump: the flat base
    # stays flat and nothing near the bed is pushed down through it.
    t = np.clip(verts[:, 2] / (0.20 * extent), 0.0, 1.0)
    U *= (t * t * (3 - 2 * t))[:, None]

    # Take the full warp only if the result does not pass through itself;
    # otherwise ease it off until it does (it normally passes first time).
    base_verts = verts
    amplitude = 1.0
    for _ in range(16):
        verts = base_verts + U * amplitude
        verts[:, 2] = np.maximum(verts[:, 2], 0.0)  # nothing dips below the bed
        if edge_triangle_crossings(verts, tris) == 0:
            break
        amplitude *= 0.8
    else:
        raise RuntimeError(f"lump {index}: no self-intersection-free amplitude found")
    print(f"  lump {index:02d}: roughening kept at {amplitude:.0%}", file=sys.stderr)

    # centre on x/y, scale so the longest dimension is the target
    lo, hi = verts.min(axis=0), verts.max(axis=0)
    verts[:, 0] -= (lo[0] + hi[0]) / 2
    verts[:, 1] -= (lo[1] + hi[1]) / 2
    verts *= target_size / np.ptp(verts, axis=0).max()
    return verts, tris, shape


def write_binary_stl(path, verts, tris, name):
    header = f"coal lump {name}".encode().ljust(80, b" ")
    with open(path, "wb") as fh:
        fh.write(header)
        fh.write(struct.pack("<I", len(tris)))
        for a, b, c in tris:
            p, q, s = verts[a], verts[b], verts[c]
            n = np.cross(q - p, s - p)
            ln = np.linalg.norm(n)
            n = n / ln if ln > 0 else n
            fh.write(struct.pack("<12fH", *n, *p, *q, *s, 0))


def main(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    sizes = np.linspace(MIN_SIZE, MAX_SIZE, COUNT)
    # Interleave so neighbours in the numbering are not neighbours in size.
    order = [7, 2, 12, 5, 14, 0, 9, 3, 11, 6, 13, 1, 8, 4, 10]
    for i in range(1, COUNT + 1):
        verts, tris, shape = make_lump(i, float(sizes[order[i - 1]]))
        path = os.path.join(out_dir, f"coal-{i:02d}.stl")
        write_binary_stl(path, verts, tris, f"{i:02d}")
        sx, sy, sz = np.ptp(verts, axis=0)
        print(f"coal-{i:02d}.stl  {shape:6s} {sx:5.1f} x {sy:5.1f} x {sz:5.1f} mm  {len(tris)} triangles")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)))
