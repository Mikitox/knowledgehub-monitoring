"""Verify the offline validator stops on failure and does not silently run cloud checks."""
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_offline import validate


class OfflineValidationTests(unittest.TestCase):
    @patch("builtins.print")
    @patch("validate_offline.subprocess.run")
    def test_default_and_optional_steps(self, run, _print):
        run.return_value = Mock(returncode=0)
        self.assertEqual(validate(), 0)
        self.assertEqual(run.call_count, 2)
        run.reset_mock()
        self.assertEqual(validate("test-bicep", True), 0)
        self.assertEqual(run.call_count, 4)
        args = [call.args[0] for call in run.call_args_list]
        self.assertIn("scripts/local_check.py", args[2])
        self.assertEqual(args[3][-2:], ["--bicep", "test-bicep"])

    @patch("builtins.print")
    @patch("validate_offline.subprocess.run")
    def test_failed_step_stops_runner(self, run, _print):
        run.return_value = Mock(returncode=7)
        self.assertEqual(validate("test-bicep", True), 7)
        self.assertEqual(run.call_count, 1)
