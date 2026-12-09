"""Tes untuk simulation.Sim  (Anggota 2)."""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config import CONFIG          # noqa: E402
from simulation import Sim         # noqa: E402

QUIET = dict(CONFIG, spawn_min=1e9, spawn_max=2e9)          # tidak ada panggilan acak
BUSY = dict(CONFIG, spawn_min=0.4, spawn_max=1.2, group_min=3, group_max=5)


def make(cfg):
    logs = []
    return Sim(cfg, lambda msg, tag: logs.append((msg, tag))), logs


def run(sim, seconds, dt=0.05, check=None):
    for _ in range(int(seconds / dt)):
        sim.step(dt)
        if check:
            check(sim)


class SimulationTests(unittest.TestCase):
    def setUp(self):
        random.seed(7)

    def test_manual_trip_is_delivered(self):
        sim, _ = make(QUIET)
        sim.add_manual(2, 5, 1, "average")
        run(sim, 60)
        self.assertEqual(sum(e.delivered for e in sim.el), 1)
        self.assertEqual(sum(len(w) for w in sim.waiting), 0)
        self.assertEqual(sum(len(e.passengers) for e in sim.el), 0)

    def test_same_floor_is_ignored(self):
        sim, logs = make(QUIET)
        sim.add_manual(4, 4, 2, "random")
        self.assertEqual(sim.spawned, 0)
        self.assertTrue(any(tag == "warn" for _, tag in logs))

    def test_manual_add_creates_requested_people(self):
        sim, _ = make(QUIET)
        sim.add_manual(3, 6, 4, "large")
        self.assertEqual(len(sim.waiting[3]), 4)
        self.assertTrue(all(p.dir == 1 and p.dest == 6 for p in sim.waiting[3]))

    def test_people_never_lost_and_area_cap_respected(self):
        sim, _ = make(BUSY)

        def check(s):
            for e in s.el:
                self.assertLessEqual(s.fill_area(e), s.max_fill * s.area + 1e-9)
        run(sim, 300, check=check)
        delivered = sum(e.delivered for e in sim.el)
        waiting = sum(len(w) for w in sim.waiting)
        riding = sum(len(e.passengers) for e in sim.el)
        self.assertEqual(sim.spawned, delivered + waiting + riding)

    def test_elevator_sweeps_up_before_reversing(self):
        sim, _ = make(QUIET)
        sim.add_manual(1, 7, 1, "average")
        sim.add_manual(5, 2, 1, "average")        # panggilan turun di tengah jalan

        def check(s):
            for e in s.el:
                if e.mode == "moving" and e.floor < 7 and any(p.dest == 7 for p in e.passengers):
                    self.assertEqual(e.dir, 1)     # terus naik sampai lantai 7
        run(sim, 90, check=check)
        self.assertEqual(sum(e.delivered for e in sim.el), 2)

    def test_full_elevator_ignores_floor_calls(self):
        cfg = dict(BUSY)
        sim, _ = make(cfg)
        sim.max_fill = 0.3                          # cepat penuh
        seen_full = []

        def check(s):
            for e in s.el:
                if s.is_full(e):
                    seen_full.append(True)
                if e.mode == "service" and e.sub == "opening" and s.is_full(e):
                    # berhenti saat penuh hanya boleh karena ada penumpang yang turun
                    self.assertTrue(any(p.dest == e.floor for p in e.passengers))
        run(sim, 200, check=check)
        self.assertTrue(seen_full, "lift seharusnya pernah penuh")

    def test_max_fill_is_changeable(self):
        sim, _ = make(QUIET)
        e = sim.el[0]
        self.assertFalse(sim.is_full(e))
        sim.max_fill = 0.01
        self.assertTrue(sim.is_full(e))


if __name__ == "__main__":
    unittest.main()
