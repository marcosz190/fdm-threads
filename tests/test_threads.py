import os
import tempfile
import unittest

import manifold3d as mf
import numpy as np

import fdm_threads as ft

D, P = 20.0, 2.5


def ring(r_in, r_out, z0, z1):
    outer = mf.Manifold.cylinder(z1 - z0, r_out, r_out, 180)
    inner = mf.Manifold.cylinder(z1 - z0 + 2, r_in, r_in, 180).translate((0, 0, -1))
    return (outer - inner).translate((0, 0, z0))


class ProfileTest(unittest.TestCase):
    def test_range(self):
        u = np.linspace(-2, 2, 4001)
        p = ft.tooth_profile(u)
        self.assertAlmostEqual(p.min(), 0.0)
        self.assertAlmostEqual(p.max(), 1.0)

    def test_periodic(self):
        u = np.linspace(0, 1, 101)
        np.testing.assert_allclose(ft.tooth_profile(u), ft.tooth_profile(u + 3), atol=1e-9)

    def test_flank_angle(self):
        self.assertAlmostEqual(ft.flank_angle(2.5, 1.0), 58.0, delta=0.1)


class RodTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rod = ft.threaded_rod(D, 25)

    def test_manifold(self):
        self.assertEqual(self.rod.status(), mf.Error.NoError)
        self.assertEqual(self.rod.genus(), 0)
        self.assertEqual(len(self.rod.decompose()), 1)

    def test_size(self):
        x0, y0, z0, x1, y1, z1 = self.rod.bounding_box()
        self.assertAlmostEqual(x1 - x0, D, delta=0.02)
        self.assertAlmostEqual(y1 - y0, D, delta=0.02)
        self.assertAlmostEqual(z0, 0.0, places=6)
        self.assertAlmostEqual(z1, 25.0, places=6)

    def test_root(self):
        # solid at the root radius, nothing past the crest
        root = D / 2 - ft.DEPTH
        core = mf.Manifold.cylinder(25, root - 0.01, root - 0.01, 180)
        self.assertAlmostEqual((core - self.rod).volume(), 0.0, places=3)
        self.assertAlmostEqual((self.rod ^ ring(D / 2 + 0.01, D, -1, 26)).volume(), 0.0, places=6)

    def test_runout(self):
        # the tooth fades out at the ends
        root = D / 2 - ft.DEPTH
        end = self.rod ^ ring(root + 0.05, D, -1, 0.05)
        self.assertLess(end.volume(), 0.05)


class NutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rod = ft.threaded_rod(D, 25)
        cls.nut = ft.nut(D, 10, across_flats=32)

    def test_manifold(self):
        self.assertEqual(self.nut.status(), mf.Error.NoError)
        self.assertEqual(self.nut.genus(), 1)

    def test_size(self):
        x0, y0, z0, x1, y1, z1 = self.nut.bounding_box()
        self.assertAlmostEqual(y1 - y0, 32.0, delta=0.01)
        self.assertAlmostEqual(z1 - z0, 10.0, places=6)

    def test_clearance(self):
        # teeth of the nut stop at root + clearance
        r_tooth = D / 2 - ft.DEPTH + ft.CLEARANCE
        self.assertAlmostEqual((self.nut ^ ring(0.1, r_tooth - 0.01, 2, 8)).volume(), 0.0, places=6)
        self.assertGreater((self.nut ^ ring(0.1, r_tooth + 0.05, 2, 8)).volume(), 1.0)

    def test_fits_rod(self):
        for turns in (2, 3, 4):
            placed = self.nut.translate((0, 0, turns * P))
            self.assertAlmostEqual((self.rod ^ placed).volume(), 0.0, places=6)

    def test_out_of_phase_collides(self):
        placed = self.nut.translate((0, 0, 3 * P + 0.4 * P))
        self.assertGreater((self.rod ^ placed).volume(), 1.0)

    def test_hand(self):
        left_rod = ft.threaded_rod(D, 25, left_hand=True)
        left_nut = ft.nut(D, 10, across_flats=32, left_hand=True).translate((0, 0, 3 * P))
        self.assertAlmostEqual((left_rod ^ left_nut).volume(), 0.0, places=6)
        self.assertGreater((left_rod ^ self.nut.translate((0, 0, 3 * P))).volume(), 1.0)


class InternalThreadTest(unittest.TestCase):
    def test_foreign_thread(self):
        # E27 holder from examples/e27_shade_ring.py: teeth at R 19.35, void to R 20.185
        major, minor = 39.77, 38.33
        void = ft.internal_thread(major, 0, 8, pitch=2.8, depth=(major - minor) / 2, clearance=0.3,
                                  minor_clearance=0.185, axial_clearance=0.08,
                                  chamfer_bottom=0, chamfer_top=0)
        self.assertEqual(void.status(), mf.Error.NoError)
        x0, _, _, x1, _, _ = void.bounding_box()
        self.assertAlmostEqual((x1 - x0) / 2, major / 2 + 0.3, delta=0.02)
        part = mf.Manifold.cylinder(8, 29, 29, 180) - void
        self.assertAlmostEqual((part ^ ring(0.1, 19.34, 1, 7)).volume(), 0.0, places=6)
        self.assertGreater((part ^ ring(0.1, 19.40, 1, 7)).volume(), 0.5)

    def test_bad_clearance(self):
        with self.assertRaises(ValueError):
            ft.internal_thread(D, 0, 10, depth=1.0, clearance=0.2, minor_clearance=1.5)


class ExportTest(unittest.TestCase):
    def test_stl(self):
        nut = ft.nut(D, 6)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "nut.stl")
            ft.write_stl(nut, path)
            with open(path, "rb") as fh:
                data = fh.read()
        n = int(np.frombuffer(data[80:84], "<u4")[0])
        self.assertEqual(n, len(ft.to_arrays(nut)[1]))
        self.assertEqual(len(data), 84 + 50 * n)

    def test_on_bed(self):
        m = ft.on_bed(ft.threaded_rod(D, 10).translate((5, -3, 7)))
        x0, y0, z0, x1, y1, z1 = m.bounding_box()
        self.assertAlmostEqual(z0, 0.0, places=5)
        self.assertAlmostEqual(x0 + x1, 0.0, places=5)


if __name__ == "__main__":
    unittest.main()
