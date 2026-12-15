import unittest
from contextlib import contextmanager
from unittest.mock import Mock, call, patch

from tests.hardware import hardware_test


class MotorDiagnosticTests(unittest.TestCase):
    def run_diagnostic(self, sleep_error=None):
        drive = Mock()

        @contextmanager
        def motors():
            yield drive

        with patch.object(hardware_test, "open_motors", motors), \
                patch.object(hardware_test.time, "sleep", side_effect=sleep_error), \
                patch("builtins.print"):
            if sleep_error:
                with self.assertRaises(KeyboardInterrupt):
                    hardware_test.test_motors(0.14, 1)
            else:
                hardware_test.test_motors(0.14, 1)
        return drive

    def test_each_motor_then_both_and_final_stop(self):
        drive = self.run_diagnostic()
        self.assertEqual(drive.call_args_list, [
            call(0, 0), call(0.14, 0), call(0, 0),
            call(0, 0.14), call(0, 0), call(0.14, 0.14),
            call(0, 0), call(0, 0),
        ])

    def test_interrupt_stops_motors(self):
        drive = self.run_diagnostic(KeyboardInterrupt)
        self.assertEqual(drive.call_args_list, [call(0, 0), call(0.14, 0), call(0, 0)])

    def test_invalid_parameters_never_open_motors(self):
        with patch.object(hardware_test, "open_motors") as motors, \
                patch("sys.stderr"):
            for option, value in (("--speed", "2"), ("--speed", "nan"),
                                  ("--motor-duration", "0"), ("--line-duration", "inf")):
                with self.subTest(option=option, value=value), self.assertRaises(SystemExit) as exc:
                    hardware_test.main(["motors", option, value])
                self.assertEqual(exc.exception.code, 2)
            motors.assert_not_called()

