import unittest
from unittest.mock import patch

from robot.navigation import config
from robot.navigation.control import calculate_speeds
from robot.navigation.utils import clamp


class ControlTests(unittest.TestCase):
    def test_center_and_tolerance_boundaries_drive_straight(self):
        for error in (0, -config.TOLERANCE, config.TOLERANCE):
            with self.subTest(error=error):
                self.assertEqual(calculate_speeds(error, 1, 0.02),
                                 (config.BASE_SPEED, config.BASE_SPEED, "AVANT"))

    def test_turns_are_symmetric(self):
        left, right, direction = calculate_speeds(0.3, 0.3, 0.1)
        mirror_left, mirror_right, mirror_direction = calculate_speeds(-0.3, -0.3, 0.1)
        self.assertGreater(left, right)
        self.assertEqual(direction, "DROITE")
        self.assertEqual(mirror_direction, "GAUCHE")
        self.assertAlmostEqual(left, mirror_right)
        self.assertAlmostEqual(right, mirror_left)
        self.assertAlmostEqual((left + right) / 2,
                               (config.BASE_SPEED + config.CURVE_SPEED) / 2)

    def test_steering_sign_reverses_turn(self):
        with patch.object(config, "STEERING_SIGN", -1):
            left, right, direction = calculate_speeds(0.3, 0.3, 0.1)
        self.assertLess(left, right)
        self.assertEqual(direction, "GAUCHE")

    def test_derivative_is_limited_and_dt_cannot_divide_by_zero(self):
        with patch.multiple(config, KP=0, KD=0.01, MAX_CORRECTION=1):
            for dt in (0, -1, 0.001):
                with self.subTest(dt=dt):
                    left, right, _ = calculate_speeds(0.3, -100, dt)
                    self.assertAlmostEqual(left - right, 0.06)

    def test_extreme_errors_respect_correction_and_speed_limits(self):
        for error in (-100, 100):
            with self.subTest(error=error):
                left, right, _ = calculate_speeds(error, error, 0.1)
                self.assertAlmostEqual(abs(left - right), 2 * config.MAX_CORRECTION)
                for speed in (left, right):
                    self.assertGreaterEqual(speed, config.MIN_SPEED)
                    self.assertLessEqual(speed, config.MAX_SPEED)
        with patch.multiple(config, MIN_SPEED=0.10, MAX_SPEED=0.12):
            self.assertEqual(calculate_speeds(1, 1, 0.1)[:2], (0.12, 0.10))

    def test_clamp_preserves_values_and_includes_boundaries(self):
        for value, expected in ((-2, -1), (-1, -1), (0.4, 0.4), (1, 1), (2, 1)):
            with self.subTest(value=value):
                self.assertEqual(clamp(value, -1, 1), expected)
