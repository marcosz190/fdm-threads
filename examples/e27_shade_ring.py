"""Shade ring for a plastic E27 lamp holder with an outer thread.

The holder thread was measured with calipers: 39.77 mm over the crests,
38.33 mm over the flats between them, 2.8 mm pitch. Measure yours first:
holders differ, and 2.7 or 2.9 mm pitch will not run on a 2.8 mm thread.
"""
import os

import manifold3d as mf

import fdm_threads as ft

OUT = os.path.join(os.path.dirname(__file__), "..", "out")
os.makedirs(OUT, exist_ok=True)

MAJOR = 39.77
MINOR = 38.33
PITCH = 2.8
OUTER_D, HEIGHT = 58.0, 8.0

ring = mf.Manifold.cylinder(HEIGHT, OUTER_D / 2, OUTER_D / 2, 180)
hole = ft.internal_thread(MAJOR, 0.0, HEIGHT, pitch=PITCH, depth=(MAJOR - MINOR) / 2,
                          clearance=0.3, minor_clearance=0.185, axial_clearance=0.08)
ring = ring - hole

ft.write_stl(ring, os.path.join(OUT, "e27_shade_ring.stl"))
print(f"ring {ring.volume() / 1000:.1f} cm3")
