"""Aufruf im Projektordner: python -m unittest discover -s tests"""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import steuerungsverhalten as s

ZERO = np.zeros(2)


def vec(x, y):
    return np.array([x, y], dtype=float)


class Einzelverhalten(unittest.TestCase):
    def same(self, a, b):
        np.testing.assert_allclose(a, b, atol=1e-6)

    def test_seek(self):
        self.same(s.seek(ZERO, vec(0, 5), vec(10, 0), 5, 99), vec(5, -5))
        self.same(s.seek(ZERO, ZERO, vec(3, 4), 5, 1), vec(0.6, 0.8))

    def test_arrive(self):
        self.same(s.arrive(ZERO, ZERO, vec(5, 0), 5, 99, 10), vec(2.5, 0))
        self.same(s.arrive(ZERO, vec(2, 0), ZERO, 5, 99, 10), vec(-2, 0))

    def test_flee(self):
        self.same(s.flee(ZERO, vec(1, 1), vec(3, 4), 5, 99, 50), vec(-4, -5))
        self.same(s.flee(ZERO, ZERO, vec(51, 0), 5, 99, 50), ZERO)
        self.assertGreater(np.linalg.norm(s.flee(ZERO, ZERO, ZERO, 5, 99, 50)), 0)

    def test_pursue(self):
        self.same(s.pursue(ZERO, ZERO, vec(10, 0), vec(0, 5), 5, 99, 1), vec(1, 1) * 5 / np.sqrt(2))

    def test_pursue_dreht_nicht_weg_wenn_das_ziel_entgegenkommt(self):
        self.assertGreater(s.pursue(ZERO, ZERO, vec(100, 0), vec(-230, 0), 210, 290, 0.95)[0], 0)

    def test_evade(self):
        self.same(s.evade(ZERO, ZERO, vec(60, 0), ZERO, 5, 99, 1, 50), ZERO)
        self.assertLess(s.evade(ZERO, ZERO, vec(10, 0), vec(-8, 0), 5, 99, 1, 50)[0], 0)

    def test_evade_reagiert_auch_wenn_die_vorhersage_ausserhalb_liegt(self):
        for v in (vec(0, 2.7), vec(2.7, 0)):
            self.assertLess(s.evade(ZERO, ZERO, vec(30, 0), v, 2.9, 1.2, 0.9, 35)[0], 0)

    def test_wander_ist_relativ_zur_blickrichtung(self):
        for v in (vec(1, 0), vec(0, 1), vec(-1, 0)):
            t = s.wander(ZERO, v, 0.5, 5, 99, 10, 3, 0.5, 0.0)[2]
            self.same([t @ v, v[0] * t[1] - v[1] * t[0]], [10 + 3 * np.cos(0.5), 3 * np.sin(0.5)])

    def test_containment(self):
        b = (0, 0, 100, 100)
        self.same(s.containment(vec(50, 50), vec(1, 0), b, 5, 99, 1, 10), ZERO)
        self.same(s.containment(vec(95, 50), ZERO, b, 5, 99, 1, 10), vec(-5, 0))

    def test_kraefte_endlich_und_begrenzt(self):
        g = np.random.default_rng(1)
        for _ in range(500):
            a, v, b, w = g.uniform(-100, 100, (4, 2))
            o, ov = g.uniform(-100, 100, (2, 5, 2))
            m, f = g.uniform(0.1, 20, 2)
            for force in (
                s.seek(a, v, b, m, f), s.arrive(a, v, b, m, f, 20), s.flee(a, v, b, m, f, 80),
                s.pursue(a, v, b, w, m, f, 0.9), s.evade(a, v, b, w, m, f, 0.9, 80),
                s.wander(a, v, 1.0, m, f, 8, 5, 0.2, 0.3)[0], s.containment(a, v, (-80, -80, 80, 80), m, f, 1, 10),
                s.separation(a, v, o, m, f), s.alignment(v, ov, m, f), s.cohesion(a, v, o, m, f),
            ):
                self.assertTrue(np.isfinite(force).all())
                self.assertLessEqual(np.linalg.norm(force), f * (1 + 1e-9))


class Herde(unittest.TestCase):
    def test_regeln(self):
        o = np.array([[10.0, 0.0]])
        self.assertLess(s.separation(ZERO, ZERO, o, 5, 99)[0], 0)
        self.assertGreater(s.cohesion(ZERO, ZERO, o, 5, 99)[0], 0)
        np.testing.assert_allclose(s.alignment(ZERO, np.array([[0.0, 3.0]]), 5, 99), vec(0, 5))

    def test_ohne_nachbarn_keine_kraft(self):
        leer = np.empty((0, 2))
        for force in (s.separation(ZERO, ZERO, leer, 5, 9), s.alignment(ZERO, leer, 5, 9), s.cohesion(ZERO, ZERO, leer, 5, 9)):
            np.testing.assert_array_equal(force, ZERO)

    def test_sichtfeld(self):
        o = np.array([[10.0, 0.0], [-10.0, 0.0], [0.0, 99.0]])
        self.assertEqual(s.neighbors(ZERO, vec(1, 0), o, 50, np.radians(300)).tolist(), [True, False, False])
        self.assertEqual(s.neighbors(ZERO, vec(1, 0), o, 50).tolist(), [True, True, False])


class Simulationen(unittest.TestCase):
    def test_schaf_kommt_an_und_bleibt(self):
        sheep, _, target = s.simulation_suchen_fliehen()
        self.assertLess(np.linalg.norm(sheep[-50:] - target, axis=1).max(), 0.5)

    def test_herde_bleibt_auf_der_wiese(self):
        herd, _ = s.simulation_herde(steps=600)
        self.assertTrue(np.isfinite(herd).all())
        self.assertGreaterEqual(herd.min(), 0)
        self.assertTrue((herd <= [960, 700]).all())


if __name__ == "__main__":
    unittest.main()
