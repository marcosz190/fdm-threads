"""20 mm bolt and nut, default 2.5 mm pitch. Writes out/bolt_20.stl and out/nut_20.stl."""
import os

import fdm_threads as ft

OUT = os.path.join(os.path.dirname(__file__), "..", "out")
os.makedirs(OUT, exist_ok=True)

bolt = ft.bolt(20, length=30)
nut = ft.nut(20, height=10)

ft.write_stl(bolt, os.path.join(OUT, "bolt_20.stl"))
ft.write_stl(nut, os.path.join(OUT, "nut_20.stl"))
print(f"bolt {bolt.volume() / 1000:.1f} cm3, nut {nut.volume() / 1000:.1f} cm3")
