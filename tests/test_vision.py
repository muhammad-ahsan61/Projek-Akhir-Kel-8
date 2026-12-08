"""Tes kamera virtual dan pengenalan gambar (vision.py)."""
import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config import CONFIG                                  # noqa: E402
from simulation import Sim                                 # noqa: E402
from vision import (Camera, detect_people, ellipse_poly, hsl,   # noqa: E402
                    render_interior, rotated)

QUIET = dict(CONFIG, spawn_min=1e9, spawn_max=2e9)


def make_sim():
    return Sim(QUIET, lambda m, t: None)


def settle(e):
    for p in e.passengers:
        p.draw = list(p.tgt)


def snapshot_count(sim, e):
    img = render_interior(e, sim.W, sim.H, CONFIG["cell"])
    return len(detect_people(img))


class GeometryTests(unittest.TestCase):
    def test_hsl_returns_hex_color(self):
        self.assertRegex(hsl(120, 0.5, 0.5), r"^#[0-9a-f]{6}$")

    def test_rotated_quarter_turn(self):
        x, y = rotated(0, 0, math.pi / 2, 1, 0)
        self.assertAlmostEqual(x, 0, places=6)
        self.assertAlmostEqual(y, 1, places=6)

    def test_ellipse_poly_point_count(self):
        self.assertEqual(len(ellipse_poly(0, 0, 2, 1, 0, n=22)), 22)


class RecognitionTests(unittest.TestCase):
    def setUp(self):
        random.seed(11)

    def test_empty_elevator_counts_zero(self):
        sim = make_sim()
        self.assertEqual(snapshot_count(sim, sim.el[0]), 0)

    def test_counts_one_to_many_people(self):
        sim = make_sim()
        e = sim.el[0]
        for n in range(1, 9):
            self.assertTrue(sim.try_board(e, sim.make_person(1, 5)))
            settle(e)
            self.assertEqual(snapshot_count(sim, e), n)

    def test_accuracy_on_random_full_loads(self):
        exact = total = 0
        for _ in range(40):
            sim = make_sim()
            e = sim.el[0]
            while sim.try_board(e, sim.make_person(1, random.randint(2, 7), random.choice(["random", "large", "child"]))):
                settle(e)
                total += 1
                exact += snapshot_count(sim, e) == len(e.passengers)
        self.assertGreater(total, 100)
        self.assertGreaterEqual(exact / total, 0.98)

    def test_person_outside_frame_is_not_counted(self):
        sim = make_sim()
        e = sim.el[0]
        sim.try_board(e, sim.make_person(1, 5))
        e.passengers[0].draw = [sim.W / 2, sim.H + 0.5, 0.0]      # masih di luar pintu
        self.assertEqual(snapshot_count(sim, e), 0)

    def test_two_heads_far_apart_are_two_people(self):
        sim = make_sim()
        e = sim.el[0]
        for _ in range(2):
            sim.try_board(e, sim.make_person(1, 5, "average"))
        e.passengers[0].draw = [0.4, 0.4, 0.0]
        e.passengers[1].draw = [1.1, 1.1, 0.0]
        self.assertEqual(snapshot_count(sim, e), 2)


class CameraTests(unittest.TestCase):
    def test_camera_throttles_and_caches(self):
        sim = make_sim()
        cam = Camera(sim.W, sim.H, CONFIG["cell"], fps=10)
        e = sim.el[0]
        shot1, fresh1 = cam.capture(e, 0.00)
        shot2, fresh2 = cam.capture(e, 0.05)       # < 1/fps -> pakai jepretan lama
        shot3, fresh3 = cam.capture(e, 0.20)
        self.assertTrue(fresh1)
        self.assertFalse(fresh2)
        self.assertIs(shot1, shot2)
        self.assertTrue(fresh3)

    def test_camera_count_and_reset(self):
        sim = make_sim()
        cam = Camera(sim.W, sim.H, CONFIG["cell"])
        e = sim.el[0]
        self.assertEqual(cam.count(e), 0)
        sim.try_board(e, sim.make_person(1, 4))
        settle(e)
        for k in range(cam.stable_frames + 1):
            cam.capture(e, k * 1.0)
        self.assertEqual(cam.count(e), 1)
        cam.reset()
        self.assertEqual(cam.count(e), 0)

    def test_simulation_uses_camera_count(self):
        sim = make_sim()
        sim.counter = lambda e: 42
        self.assertEqual(sim.occupancy(sim.el[0]), 42)
        sim.counter = None
        self.assertEqual(sim.occupancy(sim.el[0]), 0)

    def test_count_waits_for_stable_readings(self):
        sim = make_sim()
        e = sim.el[0]
        cam = Camera(sim.W, sim.H, CONFIG["cell"], stable_frames=3)
        sim.try_board(e, sim.make_person(1, 4))
        settle(e)
        cam.capture(e, 0.0)
        cam.capture(e, 1.0)
        self.assertEqual(cam.count(e), 0)          # baru 2 jepretan sama -> belum dipercaya
        cam.capture(e, 2.0)
        self.assertEqual(cam.count(e), 1)

    def test_custom_detector_can_be_plugged_in(self):
        sim = make_sim()
        cam = Camera(sim.W, sim.H, CONFIG["cell"], detector=lambda img: [])   # "model AI" pengganti
        shot, _ = cam.capture(sim.el[0], 0.0)
        self.assertEqual(shot.count, 0)


if __name__ == "__main__":
    unittest.main()
