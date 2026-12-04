"""Printable screw threads for FDM, as manifold3d solids."""
from .core import (AXIAL_CLEARANCE, CLEARANCE, DEPTH, PITCH, bolt, external_thread, flank_angle,
                   internal_thread, nut, thread_band, threaded_rod, tooth_profile)
from .export import on_bed, to_arrays, write_stl

__version__ = "0.1.0"

__all__ = [
    "PITCH", "DEPTH", "CLEARANCE", "AXIAL_CLEARANCE",
    "tooth_profile", "flank_angle", "thread_band", "external_thread", "internal_thread",
    "threaded_rod", "nut", "bolt", "write_stl", "to_arrays", "on_bed",
]
