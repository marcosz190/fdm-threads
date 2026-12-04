"""Short rod and five nuts with different radial clearance, to tune a printer.

Each nut has one to five notches on a flat: 1 = 0.20 mm ... 5 = 0.40 mm.
Pick the loosest nut that still runs without wobble and pass its clearance on.
"""
import os

import manifold3d as mf

import fdm_threads as ft

OUT = os.path.join(os.path.dirname(__file__), "..", "out", "clearance")
os.makedirs(OUT, exist_ok=True)

D, H, AF = 20, 8, 30
CLEARANCES = (0.20, 0.25, 0.30, 0.35, 0.40)

ft.write_stl(ft.bolt(D, length=20), os.path.join(OUT, "rod.stl"))

for i, clr in enumerate(CLEARANCES, 1):
    body = ft.nut(D, H, across_flats=AF, clearance=clr)
    notch = mf.Manifold.cube((1.2, 1.2, H + 2)).translate((-0.6, AF / 2 - 0.6, -1))
    marks = [notch.translate(((k - (i - 1) / 2) * 2.6, 0, 0)) for k in range(i)]
    body = body - mf.Manifold.batch_boolean(marks, mf.OpType.Add)
    name = f"nut_{int(round(clr * 100)):02d}.stl"
    ft.write_stl(body, os.path.join(OUT, name))
    print(f"{name}: clearance {clr:.2f} mm, {i} notch(es)")
