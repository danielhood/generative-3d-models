#!/usr/bin/env python3
"""Render preview.png: all 15 lumps on one sheet, shaded, drawn at a common scale.

    python3 make_preview.py        # needs numpy and matplotlib

Not part of the STL build; it only makes the picture in the README.
"""
import glob
import os
import sys

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "utilities"))
from stl_io import load_stl  # noqa: E402

files = sorted(glob.glob(os.path.join(here, "coal-*.stl")))
fig = plt.figure(figsize=(15, 9.6), facecolor="#1b1b1d")
light = np.array([-0.45, -0.6, 0.75])
light /= np.linalg.norm(light)
half = 27  # mm: every cell shows the same 54 mm cube, so sizes compare truthfully
for i, f in enumerate(files):
    T = np.array(load_stl(f), float)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    n /= np.linalg.norm(n, axis=1)[:, None]
    shade = 0.30 + 0.7 * np.clip(n @ light, 0, 1)
    colors = np.c_[shade * 0.62, shade * 0.62, shade * 0.68, np.ones(len(T))]
    ax = fig.add_subplot(3, 5, i + 1, projection="3d", facecolor="#1b1b1d")
    pc = Poly3DCollection(T, facecolors=colors, edgecolor=colors, linewidths=0.3)
    ax.add_collection3d(pc)
    c = (T.reshape(-1, 3).min(0) + T.reshape(-1, 3).max(0)) / 2
    ax.set_xlim(c[0] - half, c[0] + half)
    ax.set_ylim(c[1] - half, c[1] + half)
    ax.set_zlim(0, 2 * half)
    ax.set_box_aspect((1, 1, 1))
    ax.view_init(elev=24, azim=-58)
    ax.set_axis_off()
    s = np.ptp(T.reshape(-1, 3), axis=0)
    ax.set_title(f"{os.path.basename(f)[:-4]}   {s[0]:.0f} x {s[1]:.0f} x {s[2]:.0f} mm",
                 color="#d8d8dc", fontsize=10, y=0.96)
fig.subplots_adjust(left=0, right=1, top=1, bottom=0, wspace=0, hspace=-0.12)
fig.savefig(os.path.join(here, "preview.png"), dpi=110, facecolor=fig.get_facecolor())
