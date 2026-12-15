import unittest

import numpy as np

from robot.navigation import config
from robot.navigation.vision import detect_line


class VisionTests(unittest.TestCase):
    def frame(self):
        return np.full((240, 320, 3), 255, dtype=np.uint8)

    def test_line_position_produces_normalized_error(self):
        for center, expected in ((80, -0.5), (160, 0), (240, 0.5)):
            with self.subTest(center=center):
                frame = self.frame()
                frame[:, center - 10:center + 11] = 0
                original = frame.copy()
                error, debug, mask = detect_line(frame)
                self.assertAlmostEqual(error, expected, places=2)
                self.assertEqual(debug.shape, frame.shape)
                self.assertEqual(mask.shape, (240 - int(240 * config.ROI_START), 320))
                self.assertEqual(mask.dtype, np.uint8)
                np.testing.assert_array_equal(frame, original)

    def test_uniform_images_have_no_valid_line(self):
        for color in (0, 255):
            with self.subTest(color=color):
                frame = np.full((240, 320, 3), color, dtype=np.uint8)
                self.assertIsNone(detect_line(frame)[0])

    def test_line_outside_region_of_interest_is_ignored(self):
        frame = self.frame()
        frame[:70, 150:171] = 0
        self.assertIsNone(detect_line(frame)[0])

    def test_small_noise_is_ignored(self):
        frame = self.frame()
        frame[150:155, 80:85] = 0
        self.assertIsNone(detect_line(frame)[0])

    def test_largest_valid_contour_is_selected(self):
        frame = self.frame()
        frame[:, 70:91] = 0
        frame[150:170, 230:245] = 0
        self.assertAlmostEqual(detect_line(frame)[0], -0.5, places=2)
