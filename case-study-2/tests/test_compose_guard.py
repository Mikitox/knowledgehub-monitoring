"""Test the Compose check's fail-closed controls without Docker or network access."""
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from compose_check import expected_rows, preflight, validate_context, validate_security


class ComposeGuard(unittest.TestCase):
    def test_local_endpoint_only(self):
        for endpoint in ("npipe:////./pipe/dockerDesktopLinuxEngine", "unix:///var/run/docker.sock"):
            validate_context(endpoint)
        for endpoint in ("tcp://example.test:2375", "ssh://example.test", ""):
            with self.assertRaises(RuntimeError):
                validate_context(endpoint)

    def test_reject_existing_resources_before_binding(self):
        run = Mock(side_effect=["desktop-linux", '"npipe:////./pipe/dockerDesktopLinuxEngine"', "existing"])
        with patch.dict("os.environ", {}, clear=True), patch("compose_check.socket.socket") as sock:
            with self.assertRaisesRegex(RuntimeError, "already has"):
                preflight("example", "example:tag", run)
            sock.assert_not_called()
        self.assertEqual(run.call_count, 3)

    def test_reject_existing_image_before_binding(self):
        run = Mock(side_effect=["local", '"unix:///var/run/docker.sock"', "", "", "", "existing"])
        with patch.dict("os.environ", {}, clear=True), patch("compose_check.socket.socket") as sock:
            with self.assertRaisesRegex(RuntimeError, "image already exists"):
                preflight("example", "example:tag", run)
            sock.assert_not_called()

    def test_reject_occupied_port(self):
        run = Mock(side_effect=["local", '"unix:///var/run/docker.sock"', "", "", "", ""])
        with patch.dict("os.environ", {}, clear=True), patch("compose_check.socket.socket") as sock:
            sock.return_value.__enter__.return_value.bind.side_effect = OSError("address in use")
            with self.assertRaises(OSError):
                preflight("example", "example:tag", run)

    def test_security_and_rows(self):
        binding = {"8000/tcp": [{"HostIp": "127.0.0.1", "HostPort": "18080"}]}
        validate_security(binding, "10001:10001", True)
        with self.assertRaises(RuntimeError):
            validate_security({"8000/tcp": [{"HostIp": "0.0.0.0", "HostPort": "18080"}]}, "10001:10001", True)
        with self.assertRaises(RuntimeError):
            validate_security(binding, "0:0", True)
        with self.assertRaises(RuntimeError):
            validate_security(binding, "10001:10001", False)
        expected_rows([["kh-compose-test", "cpu", 23.75]], [23.75])
        with self.assertRaises(RuntimeError):
            expected_rows([["kh-compose-test", "cpu", 23.75], ["kh-compose-test", "cpu", 99]], [23.75])
