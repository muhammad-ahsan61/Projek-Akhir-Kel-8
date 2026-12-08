"""Tes fungsi bantu GUI  (Anggota 3). Dilewati otomatis bila Tkinter tidak terpasang."""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

try:
    import tkinter  # noqa: F401
    HAVE_TK = True
except ImportError:
    HAVE_TK = False


@unittest.skipUnless(HAVE_TK, "Tkinter tidak terpasang")
class GuiHelperTests(unittest.TestCase):
    def test_hsl_returns_hex_color(self):
        from gui import hsl
        c = hsl(120, 0.5, 0.5)
        self.assertRegex(c, r"^#[0-9a-f]{6}$")

    def test_rotated_quarter_turn(self):
        from gui import rotated
        x, y = rotated(0, 0, math.pi / 2, 1, 0)
        self.assertAlmostEqual(x, 0, places=6)
        self.assertAlmostEqual(y, 1, places=6)

    def test_ellipse_poly_point_count(self):
        from gui import ellipse_poly
        self.assertEqual(len(ellipse_poly(0, 0, 2, 1, 0, n=22)), 44)


if __name__ == "__main__":
    unittest.main()
