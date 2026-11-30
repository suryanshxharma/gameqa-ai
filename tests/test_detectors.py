import unittest
import numpy as np
from gameqa.detectors import BugDetector
from gameqa.models import TestSessionReport
from gameqa.reporting import QAReportGenerator

class TestGameQADetectors(unittest.TestCase):
    def test_softlock_detection(self):
        detector = BugDetector(softlock_threshold_frames=5)
        frame = np.zeros((100, 100, 3), dtype=np.uint8)

        bug = None
        for step in range(1, 10):
            bug = detector.update(frame, "RIGHT", x=100.0, y=50.0, step=step)
            if bug:
                break

        self.assertIsNotNone(bug)
        self.assertEqual(bug.category, "SOFTLOCK")
        self.assertEqual(bug.severity, "HIGH")

    def test_out_of_bounds_detection(self):
        detector = BugDetector(oob_y_threshold=-50.0)
        frame = np.zeros((100, 100, 3), dtype=np.uint8)

        bug = detector.update(frame, "FALL", x=100.0, y=-60.0, step=1)
        self.assertIsNotNone(bug)
        self.assertEqual(bug.category, "OUT_OF_BOUNDS")
        self.assertEqual(bug.severity, "CRITICAL")

if __name__ == "__main__":
    unittest.main()
