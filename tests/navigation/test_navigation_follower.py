import unittest
from contextlib import ExitStack
from unittest.mock import Mock, call, patch

from robot.navigation import config, line_follower


class FollowLineTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch("builtins.print"))
        stack.enter_context(patch.object(line_follower.time, "sleep"))
        stack.enter_context(patch.object(line_follower.time, "monotonic", side_effect=range(100)))
        self.detect = stack.enter_context(patch.object(line_follower, "detect_line"))
        self.calculate = stack.enter_context(patch.object(
            line_follower, "calculate_speeds", return_value=(0.12, 0.08, "DROITE")))
        self.camera = Mock()
        self.drive = Mock()

    def test_camera_failure_stops_without_detection(self):
        self.camera.read.return_value = (False, None)
        line_follower.follow_line(self.camera, self.drive)
        self.detect.assert_not_called()
        self.calculate.assert_not_called()
        self.assertEqual(self.drive.call_args_list, [call(0, 0)] * 3)

    def test_errors_are_filtered_before_motor_control(self):
        frame = object()
        self.camera.read.side_effect = [(True, frame), (True, frame), (False, None)]
        self.detect.side_effect = [(0.2, None, None), (0.6, None, None)]
        line_follower.follow_line(self.camera, self.drive)
        first, second = self.calculate.call_args_list
        self.assertEqual(first.args, (0.2, 0.2, 1))
        self.assertAlmostEqual(second.args[0], config.ALPHA * 0.6 + (1 - config.ALPHA) * 0.2)
        self.assertEqual(second.args[1:], (0.2, 1))
        self.assertEqual(self.drive.call_args_list,
                         [call(0, 0), call(0.12, 0.08), call(0.12, 0.08), call(0, 0), call(0, 0)])

    def test_line_loss_stops_and_resets_filter_and_derivative(self):
        self.camera.read.side_effect = [(True, object())] * 3 + [(False, None)]
        self.detect.side_effect = [(0.6, None, None), (None, None, None), (-0.4, None, None)]
        line_follower.follow_line(self.camera, self.drive)
        self.assertEqual(self.calculate.call_count, 2)
        self.assertEqual(self.calculate.call_args.args, (-0.4, -0.4, 1))
        self.assertEqual(self.drive.call_args_list,
                         [call(0, 0), call(0.12, 0.08), call(0, 0), call(0.12, 0.08), call(0, 0), call(0, 0)])

    def test_detection_exception_still_stops_motors(self):
        self.camera.read.return_value = (True, object())
        self.detect.side_effect = RuntimeError("detection failed")
        with self.assertRaisesRegex(RuntimeError, "detection failed"):
            line_follower.follow_line(self.camera, self.drive)
        self.assertEqual(self.drive.call_args_list, [call(0, 0), call(0, 0)])

    def test_keyboard_interrupt_still_stops_motors(self):
        self.camera.read.side_effect = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            line_follower.follow_line(self.camera, self.drive)
        self.assertEqual(self.drive.call_args_list, [call(0, 0), call(0, 0)])
