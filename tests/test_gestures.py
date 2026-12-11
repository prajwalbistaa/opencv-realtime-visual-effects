import unittest
from types import SimpleNamespace

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from visionfx.gestures import classify_gesture


def make_hand(extended=()):
    # A simple upright synthetic hand in normalized image coordinates.
    pts = [SimpleNamespace(x=0.5, y=0.55) for _ in range(21)]
    # Folded finger tips are below their PIP joints in image space.
    fingers = [(8, 6), (12, 10), (16, 14), (20, 18)]
    for tip, pip in fingers:
        pts[pip] = SimpleNamespace(x=0.5, y=0.55)
        pts[tip] = SimpleNamespace(x=0.5, y=0.78)
    for name, (tip, pip) in zip(("index", "middle", "ring", "pinky"), fingers):
        if name in extended:
            pts[pip] = SimpleNamespace(x=0.5, y=0.48)
            pts[tip] = SimpleNamespace(x=0.5, y=0.20)
    # A folded thumb by default.
    pts[2] = SimpleNamespace(x=0.43, y=0.52)
    pts[3] = SimpleNamespace(x=0.40, y=0.58)
    pts[4] = SimpleNamespace(x=0.38, y=0.64)
    return pts


class GestureTests(unittest.TestCase):
    def test_peace(self):
        self.assertEqual(classify_gesture(make_hand(("index", "middle"))), "PEACE")

    def test_fist(self):
        self.assertEqual(classify_gesture(make_hand(())), "FIST")

    def test_point(self):
        self.assertEqual(classify_gesture(make_hand(("index",))), "POINT")

    def test_bad_landmarks(self):
        self.assertEqual(classify_gesture([]), "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
