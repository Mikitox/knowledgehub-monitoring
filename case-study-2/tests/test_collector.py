"""Check the CS1 integration and cloud parsing without contacting Azure."""
import os
from pathlib import Path
import secrets
import sys
import unittest
from unittest.mock import Mock, patch

import requests
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "collector"))
from cloud_metrics import collect_cloud
from monitoring_config import validate_metrics
from transport import send_measurements, UploadError


class Collector(unittest.TestCase):
    def setUp(self):
        self.item = dict(hostname="test", metric="cpu", value=0.0, unit="%", timestamp="sample")
        self.url = "https://kh.example/api/v1/metrics"
        env = patch.dict(os.environ, dict(KH_API_KEY=secrets.token_hex(), KH_API_URL=self.url))
        env.start()
        self.addCleanup(env.stop)
        sessions = patch("transport.requests.Session")
        self.session = sessions.start().return_value.__enter__.return_value
        self.post = self.session.post
        self.addCleanup(sessions.stop)

    def test_exact_payload_and_https(self):
        self.post.return_value.status_code = 201
        self.assertEqual(send_measurements([self.item]), 1)
        options = self.post.call_args.kwargs
        self.assertEqual(options["json"], dict(hostname="test", metric="cpu", value=0.0))
        self.assertFalse(options["allow_redirects"])
        self.assertIs(self.session.trust_env, False)
        self.assertIn("timeout", options)
        self.assertEqual(options["headers"]["X-API-Key"], os.environ["KH_API_KEY"])

    def test_refuse_remote_http_or_url_secrets(self):
        for url in ("http://kh.example/api/v1/metrics", self.url+"?secret=hidden",
                    "https://user@kh.example/api/v1/metrics", "https://kh.example/health", ""):
            with patch.dict(os.environ, {"KH_API_URL": url}), self.assertRaises(UploadError):
                send_measurements([self.item])
        self.post.assert_not_called()

    def test_partial_delivery_and_redirect(self):
        self.post.side_effect = [Mock(status_code=201), Mock(status_code=302)]
        with self.assertRaisesRegex(UploadError, "302 after 1 accepted"):
            send_measurements([self.item]*3)
        self.assertEqual(self.post.call_count, 2)

    def test_timeout_without_blind_retry(self):
        self.post.side_effect = requests.Timeout()
        with self.assertRaisesRegex(UploadError, "after 0 accepted"):
            send_measurements([self.item])
        self.assertEqual(self.post.call_count, 1)

    def test_cs1_metric_validation(self):
        self.assertEqual(validate_metrics(["CPU", "cpu", " Disk "]), ["cpu", "disk"])
        with self.assertRaises(ValueError):
            validate_metrics(["unsupported"])


class AzureMonitorFixtures(unittest.TestCase):
    def setUp(self):
        base = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/"
        env = patch.dict(os.environ, {"KH_WEB_ID": base+"Microsoft.Web/sites/api-test",
                      "KH_DB_ID":base+"Microsoft.DBforMySQL/flexibleServers/mysql-test"})
        env.start()
        self.addCleanup(env.stop)
        self.auth = Mock()
        self.auth.get_token.return_value.token = "simulated"
        self.get = Mock()

    def response(self, points):
        response = Mock(status_code=200)
        response.json.return_value = {"value":[{"timeseries":[{"data":points}]}]}
        return response

    def test_zero_and_average(self):
        t = "2026-01-02T03:04:00Z"
        self.get.side_effect = [self.response([{"total":0, "timeStamp":t}]),
                                self.response([{"average":8.4, "timeStamp":t}, {"average":None}])]
        values = collect_cloud(self.auth, self.get)
        self.assertEqual([(i["metric"], i["value"]) for i in values],
                         [("api_http_5xx", 0), ("mysql_cpu", 8.4)])

    def test_missing_data_is_not_zero(self):
        self.get.return_value = self.response([])
        with self.assertRaisesRegex(ValueError, "Http5xx"):
            collect_cloud(self.auth, self.get)

    def test_permission_denied(self):
        self.get.return_value = Mock(status_code=403)
        with self.assertRaisesRegex(ValueError, "Http5xx"):
            collect_cloud(self.auth, self.get)
