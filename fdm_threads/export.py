"""Mesh export without extra dependencies."""
from __future__ import annotations

import numpy as np


def to_arrays(man):
    """Vertices (n, 3) and triangles (m, 3) of a manifold3d solid."""
    mesh = man.to_mesh()
    return np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)


def write_stl(man, path, name="fdm-threads"):
    """Write a binary STL."""
    v, f = to_arrays(man)
    tri = v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(f), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n, tri
    with open(path, "wb") as fh:
        fh.write(name.encode("ascii", "replace")[:80].ljust(80, b" "))
        fh.write(np.uint32(len(f)).tobytes())
        fh.write(rec.tobytes())


def on_bed(man):
    """Move a solid so it is centred on X/Y and rests on z=0."""
    bb = man.bounding_box()
    return man.translate((-(bb[0] + bb[3]) / 2, -(bb[1] + bb[4]) / 2, -bb[2]))
