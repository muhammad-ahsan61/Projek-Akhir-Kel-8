"""Tes untuk packing.pack()  (Anggota 1)."""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from models import Person          # noqa: E402
from packing import pack           # noqa: E402

W = H = 1.5


def person(pid, w, d):
    return Person(pid, w, d, 0, 1, 2)


def overlaps(a, b):
    ax, ay, aw, ah, _ = a
    bx, by, bw, bh, _ = b
    return ax < bx + bw - 1e-6 and ax + aw > bx + 1e-6 and ay < by + bh - 1e-6 and ay + ah > by + 1e-6


class PackingTests(unittest.TestCase):
    def test_empty_list(self):
        self.assertEqual(pack([], W, H), [])

    def test_result_inside_area_and_no_overlap(self):
        random.seed(1)
        for _ in range(30):
            items = [person(i, random.uniform(0.3, 0.6), random.uniform(0.2, 0.35)) for i in range(random.randint(1, 8))]
            res = pack(items, W, H)
            if res is None:
                continue
            for x, y, ex, ey, rot in res:
                self.assertGreaterEqual(x, -1e-6)
                self.assertGreaterEqual(y, -1e-6)
                self.assertLessEqual(x + ex, W + 1e-6)
                self.assertLessEqual(y + ey, H + 1e-6)
                self.assertIn(rot, (0, 1, 2, 3))
            for i in range(len(res)):
                for j in range(i + 1, len(res)):
                    self.assertFalse(overlaps(res[i], res[j]))

    def test_extent_matches_rotation(self):
        random.seed(2)
        items = [person(i, 0.5, 0.3) for i in range(3)]
        for x, y, ex, ey, rot in pack(items, W, H):
            if rot % 2 == 0:
                self.assertAlmostEqual(ex, 0.5)
                self.assertAlmostEqual(ey, 0.3)
            else:
                self.assertAlmostEqual(ex, 0.3)
                self.assertAlmostEqual(ey, 0.5)

    def test_too_many_people_returns_none(self):
        items = [person(i, 0.6, 0.4) for i in range(20)]     # 20 * 0.24 m^2 > 2.25 m^2
        self.assertIsNone(pack(items, W, H))

    def test_one_person_larger_than_area_returns_none(self):
        self.assertIsNone(pack([person(1, 2.0, 0.5)], W, H))

    def test_layout_is_random(self):
        items = [person(i, 0.4, 0.3) for i in range(4)]
        layouts = {tuple((round(x, 2), round(y, 2), r) for x, y, _, _, r in pack(items, W, H)) for _ in range(15)}
        self.assertGreater(len(layouts), 1)


if __name__ == "__main__":
    unittest.main()
