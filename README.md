# fdm-threads

Screw threads for FDM printing, generated in Python as watertight [manifold3d](https://github.com/elalish/manifold) solids.

![Bolt and nuts generated with fdm-threads](docs/hero.jpg)

## Why

Threads modelled for machining (ISO metric, 60 degree V profile, sharp root) print badly: the teeth are thin, the overhangs sag and the parts either jam or wobble. This library uses a short trapezoidal tooth with a flat crest and root, a radial and axial clearance built into the internal thread, teeth that fade in at the ends of the rod and 45 degree entry chamfers, so the parts print without supports and screw together straight off the printer.

The defaults (2.5 mm pitch, 1.0 mm tooth depth, 0.35 mm radial clearance) come from a printed lamp. A 32 mm and a 50 mm thread made with them ran smoothly and without play on the first print. The same code also cut an internal thread to fit a plastic E27 lamp holder measured with calipers, 2.8 mm pitch: a 2.7 mm test was too loose and 2.9 mm jammed after two or three turns, 2.8 mm fitted.

![Section of a nut on a rod, showing the clearance](docs/section.jpg)

## Install

```bash
pip install git+https://github.com/marcosz190/fdm-threads
```

Python 3.10 or newer. The only dependencies are numpy and manifold3d.

## Example

```python
import fdm_threads as ft

bolt = ft.bolt(20, length=30)          # 20 mm major diameter, hex head
nut = ft.nut(20, height=10)

ft.write_stl(bolt, "bolt.stl")
ft.write_stl(nut, "nut.stl")
```

All sizes are in millimetres and the parts stand on z=0 with the thread axis along Z, ready to slice.

To put a thread on your own part, union an external thread onto a body that is solid up to the root radius, or subtract an internal thread:

```python
import manifold3d as mf
import fdm_threads as ft

# cap that screws onto a 40 mm neck
cap = mf.Manifold.cylinder(14, 24, 24, 180)
cap = cap - ft.internal_thread(40, 0, 12, chamfer_top=0)
```

`internal_thread` can also fit a thread you measured on an existing part: pass its crest diameter, the tooth depth `(crest - root) / 2` and its pitch. See [examples/e27_shade_ring.py](examples/e27_shade_ring.py).

## Functions

| Function | What it makes |
| --- | --- |
| `threaded_rod(major_diameter, length, ...)` | Solid rod with an external thread |
| `bolt(major_diameter, length, ...)` | Rod with a hex head |
| `nut(major_diameter, height, ...)` | Hex nut that fits the rod |
| `external_thread(major_diameter, z0, z1, ...)` | Thread to union onto your own body |
| `internal_thread(major_diameter, z0, z1, ...)` | Void to subtract from your own body |
| `thread_band(...)` | The low level threaded tube the others are built from |
| `write_stl(solid, path)` | Binary STL, no extra dependencies |

Common options: `pitch`, `depth`, `clearance` (radial), `axial_clearance` (per flank, as a fraction of the pitch), `left_hand`, `segments`.

## Tuning the fit

Printers differ. [examples/clearance_test.py](examples/clearance_test.py) writes a short bolt and five small nuts with 0.20 to 0.40 mm clearance, marked with one to five notches. Print them, keep the loosest nut that still runs without wobble and use its clearance.

![Clearance test set](docs/clearance.jpg)

## Examples

```bash
python examples/bolt_and_nut.py
python examples/clearance_test.py
python examples/e27_shade_ring.py
```

The STL files go to `out/`.

## Limits

- The profile is not ISO metric: these parts do not mate with metal bolts and nuts.
- Only threads of 32 to 50 mm diameter have been printed so far. The 20 mm parts in the examples use the same profile but have not been printed yet. Small threads (M3 to M10 sizes) are untested and probably need a finer pitch and depth.
- The thread phase is tied to absolute Z. A nut screws on at any position, but to place a rod and a nut in one assembly without overlap, move the nut along Z by a whole number of pitches.
- Meshes are dense (0.1 mm steps along the axis by default), so STL files of a few MB are normal.

## Tests

```bash
pip install -e .
python -m unittest -v
```

The tests check that every part is a closed manifold, that the diameters and clearances are the requested ones, and that a nut sits on its rod without overlapping it.

## License

MIT
