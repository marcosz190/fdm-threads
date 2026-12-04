"""Thread geometry for FDM printing, built as manifold3d solids.

Sizes are in millimetres and Z is the thread axis. Threads are right-handed
unless left_hand=True. The thread phase is tied to absolute Z: a nut cut at
the same Z as its rod, or moved along Z by a whole number of pitches, is in mesh.
"""
from __future__ import annotations

import numpy as np
import manifold3d as mf

PITCH = 2.5
DEPTH = 1.0
CLEARANCE = 0.35          # radial gap between mating teeth
AXIAL_CLEARANCE = 0.05    # extra width per flank, as a fraction of the pitch

# trapezoidal tooth over one pitch, as fractions of the pitch
RISE = (0.20, 0.45)
FALL = (0.70, 0.95)

SEGMENTS = 180
DZ = 0.1


def tooth_profile(u, widen=0.0):
    """Tooth height at axial position u (in pitches): 0 at the root, 1 at the crest."""
    u = np.mod(u, 1.0)
    r0, r1 = RISE[0] - widen, RISE[1] - widen
    f0, f1 = FALL[0] + widen, FALL[1] + widen
    up = np.clip((u - r0) / (r1 - r0), 0, 1)
    down = np.clip((f1 - u) / (f1 - f0), 0, 1)
    return np.minimum(up, down)


def flank_angle(pitch=PITCH, depth=DEPTH):
    """Angle of the tooth flanks from the thread axis, in degrees."""
    return float(np.degrees(np.arctan2(depth, (RISE[1] - RISE[0]) * pitch)))


def thread_band(root_radius, z0, z1, inner_radius, pitch=PITCH, depth=DEPTH, widen=0.0,
                runout=1.5, left_hand=False, segments=SEGMENTS, dz=DZ):
    """Hollow tube whose outer wall carries the thread.

    The outer radius goes from root_radius (root) to root_radius + depth (crest).
    runout is the axial length over which the tooth fades in at each end; use 0
    for a full tooth up to the ends. Union the band with a body that covers
    inner_radius..root_radius, or subtract it together with a core to cut a nut.
    """
    if not 0 < inner_radius < root_radius:
        raise ValueError("inner_radius must be between 0 and root_radius")
    if z1 - z0 < 2 * dz:
        raise ValueError("thread is too short")
    th = np.linspace(0, 2 * np.pi, segments, endpoint=False)
    n = max(int(round((z1 - z0) / dz)), 2)
    zs = np.linspace(z0, z1, n + 1)
    Z, TH = np.meshgrid(zs, th, indexing="ij")
    turn = -TH if left_hand else TH
    u = (Z - pitch * turn / (2 * np.pi)) / pitch
    ramp = np.clip(np.minimum(Z - z0, z1 - Z) / runout, 0, 1) if runout > 0 else 1.0
    R = root_radius + depth * tooth_profile(u, widen) * ramp
    outer = np.stack([R * np.cos(TH), R * np.sin(TH), Z], -1)
    inner = np.stack([inner_radius * np.cos(TH), inner_radius * np.sin(TH), Z], -1)
    return _tube(outer, inner)


def external_thread(major_diameter, z0, z1, pitch=PITCH, depth=DEPTH, runout=1.5,
                    left_hand=False, segments=SEGMENTS):
    """Thread to union onto a body that is already solid up to the root radius."""
    root = major_diameter / 2 - depth
    return thread_band(root, z0, z1, root - min(0.8, root / 2), pitch, depth,
                       runout=runout, left_hand=left_hand, segments=segments)


def internal_thread(major_diameter, z0, z1, pitch=PITCH, depth=DEPTH, clearance=CLEARANCE,
                    minor_clearance=None, axial_clearance=AXIAL_CLEARANCE, chamfer_bottom=0.8,
                    chamfer_top=0.8, left_hand=False, segments=SEGMENTS):
    """Void to subtract from a part so that it takes an external thread.

    major_diameter and depth describe the mating external thread. clearance is
    the radial gap at its crest, minor_clearance at its root (defaults to
    clearance). The chamfers open the ends at 45 degrees so the thread starts
    easily; set them to 0 for a closed end.
    """
    if minor_clearance is None:
        minor_clearance = clearance
    r_void = major_diameter / 2 + clearance
    r_tooth = major_diameter / 2 - depth + minor_clearance
    if not 0 < r_tooth < r_void:
        raise ValueError("clearances leave no tooth")
    band = thread_band(r_tooth, z0, z1, r_tooth / 2, pitch, r_void - r_tooth,
                       widen=axial_clearance, runout=0, left_hand=left_hand, segments=segments)
    void = band + _cyl(r_tooth + 1e-3, z1 - z0, segments).translate((0, 0, z0))
    if chamfer_bottom > 0:
        r = r_void + chamfer_bottom
        void = void + _revolve([(0.0, z0 - 1.0), (r, z0 - 1.0), (r, z0), (r_tooth, z0 + r - r_tooth),
                                (0.0, z0 + r - r_tooth)], segments)
    if chamfer_top > 0:
        r = r_void + chamfer_top
        void = void + _revolve([(0.0, z1 - (r - r_tooth)), (r_tooth, z1 - (r - r_tooth)), (r, z1),
                                (r, z1 + 1.0), (0.0, z1 + 1.0)], segments)
    return void


def threaded_rod(major_diameter, length, pitch=PITCH, depth=DEPTH, runout=1.5, left_hand=False,
                 segments=SEGMENTS):
    """Solid threaded rod standing on z=0."""
    root = major_diameter / 2 - depth
    core = _cyl(root + 1e-3, length, segments)
    return core + external_thread(major_diameter, 0.0, length, pitch, depth, runout, left_hand, segments)


def nut(major_diameter, height, across_flats=None, pitch=PITCH, depth=DEPTH, clearance=CLEARANCE,
        axial_clearance=AXIAL_CLEARANCE, chamfer=0.8, left_hand=False, segments=SEGMENTS):
    """Hex nut standing on z=0 that fits threaded_rod(major_diameter, ...)."""
    if across_flats is None:
        across_flats = round(1.6 * major_diameter + 2.0, 1)
    body = _hex_prism(across_flats, height)
    hole = internal_thread(major_diameter, 0.0, height, pitch, depth, clearance,
                           axial_clearance=axial_clearance, chamfer_bottom=chamfer, chamfer_top=chamfer,
                           left_hand=left_hand, segments=segments)
    return body - hole


def bolt(major_diameter, length, head_height=None, across_flats=None, pitch=PITCH, depth=DEPTH,
         left_hand=False, segments=SEGMENTS):
    """Hex head bolt standing on its head, thread pointing up."""
    if head_height is None:
        head_height = round(0.6 * major_diameter, 1)
    if across_flats is None:
        across_flats = round(1.6 * major_diameter + 2.0, 1)
    head = _hex_prism(across_flats, head_height)
    shank = threaded_rod(major_diameter, length, pitch, depth, left_hand=left_hand,
                         segments=segments).translate((0, 0, head_height))
    return head + shank


# ---- helpers -------------------------------------------------------------------------------
def _cyl(r, h, n=SEGMENTS):
    return mf.Manifold.cylinder(h, r, r, n)


def _revolve(prof, n=SEGMENTS):
    return mf.Manifold.revolve(mf.CrossSection([prof], mf.FillRule.NonZero), n)


def _hex_prism(across_flats, h):
    r = across_flats / np.sqrt(3)
    pts = [(r * np.cos(a), r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 7)[:-1]]
    return mf.Manifold.extrude(mf.CrossSection([pts]), h)


def _from_mesh(verts, tris):
    verts = np.asarray(verts, np.float32)
    tris = np.asarray(tris, np.uint32)
    man = mf.Manifold(mf.Mesh(verts, tris))
    if man.status() != mf.Error.NoError or man.volume() < 0:
        man = mf.Manifold(mf.Mesh(verts, tris[:, ::-1].copy()))
    if man.status() != mf.Error.NoError:
        raise RuntimeError(f"mesh is not manifold: {man.status()}")
    return man


def _tube(outer, inner):
    """Closed tube from two grids of k rings by m points: outer wall, inner wall, end rings."""
    k, m = outer.shape[:2]
    vo, vi = outer.reshape(-1, 3), inner.reshape(-1, 3)
    off = len(vo)
    j = np.arange(m)

    def idx(i, jj):
        return i * m + (jj % m)

    tris = []
    for i in range(k - 1):
        a, b, c, e = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
        tris += [np.stack([a, e, c], 1), np.stack([a, c, b], 1)]
        tris += [np.stack([a + off, c + off, e + off], 1), np.stack([a + off, b + off, c + off], 1)]
    for i, flip in ((0, False), (k - 1, True)):
        a, e = idx(i, j), idx(i, j + 1)
        q1, q2 = np.stack([a, a + off, e + off], 1), np.stack([a, e + off, e], 1)
        if flip:
            q1, q2 = q1[:, ::-1], q2[:, ::-1]
        tris += [q1, q2]
    return _from_mesh(np.vstack([vo, vi]), np.vstack(tris))
