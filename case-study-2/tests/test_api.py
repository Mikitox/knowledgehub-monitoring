"""Exercise the API contract with an isolated, real SQLite database."""
from contextlib import closing
from datetime import datetime, timedelta
import logging
import os
from pathlib import Path
import secrets
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from app import create_app
from storage import StorageError


class Ingestion(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = Path(work.name) / "sample.sqlite3"
        self.key = secrets.token_hex(18)
        self.app = create_app(self.path, self.key)
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()
        self.route = "/api/v1/metrics"
        self.headers = {"X-API-Key": self.key}
        self.valid = dict(hostname="kh-test", metric="cpu", value=12.5)
        self.app.logger.setLevel(logging.CRITICAL)

    def rows(self):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("SELECT id,hostname,metric,value,received_at FROM metrics").fetchall()

    def test_insert_and_utc_receipt(self):
        response = self.client.post(self.route, json=self.valid, headers=self.headers)
        self.assertEqual(response.status_code, 201)
        stamp = response.json["received_at"]
        self.assertEqual(datetime.fromisoformat(stamp).utcoffset(), timedelta())
        self.assertEqual(self.rows(), [(response.json["id"], "kh-test", "cpu", 12.5, stamp)])

    def test_log_has_status_without_secrets_or_body(self):
        with self.assertLogs(self.app.logger, level="INFO") as logs:
            self.client.post(self.route, json=self.valid, headers=self.headers)
        output = " ".join(logs.output)
        self.assertIn("status=201", output)
        self.assertNotIn(self.key, output)
        self.assertNotIn("kh-test", output)

    def test_unauthorized_writes_nothing(self):
        for headers in ({}, {"X-API-Key": "rejected"}):
            self.assertEqual(self.client.post(self.route, json=self.valid, headers=headers).status_code, 401)
        self.assertEqual(self.rows(), [])

    def test_malformed_and_wrong_fields(self):
        for data in [[], {}, {**self.valid, "extra": 1}, {**self.valid, "hostname": "  "},
                     {**self.valid, "metric": "x"*65}, {**self.valid, "hostname": "x"*254}]:
            self.assertEqual(self.client.post(self.route, json=data, headers=self.headers).status_code, 400)
        bad = self.client.post(self.route, data="{", content_type="application/json", headers=self.headers)
        self.assertEqual(bad.status_code, 400)
        self.assertEqual(self.rows(), [])

    def test_refuse_non_numeric_or_infinite_value(self):
        for val in (True, None, "5", float("inf"), float("nan"), 10**400):
            self.assertEqual(self.client.post(self.route, headers=self.headers,
                             json={**self.valid, "value": val}).status_code, 400)
        self.assertFalse(self.rows())

    def test_size_and_media_type(self):
        self.assertEqual(self.client.post(self.route, data="text", headers=self.headers).status_code, 415)
        resp = self.client.post(self.route, headers=self.headers, json={"data": "x"*16384})
        self.assertEqual(resp.status_code, 413)
        self.assertFalse(self.rows())

    def test_unavailable_database(self):
        with patch("storage.SQLiteStorage.save", side_effect=StorageError("Write failed")):
            resp = self.client.post(self.route, json=self.valid, headers=self.headers)
        self.assertEqual(resp.status_code, 503)
        self.assertFalse(self.rows())

    def test_fail_closed_configuration(self):
        with self.assertRaises(RuntimeError):
            create_app(self.path, "  ")
        with patch.dict(os.environ, {"KH_DB_BACKEND": "unsupported"}), self.assertRaises(RuntimeError):
            create_app(api_key=self.key)

    def test_endpoint_methods(self):
        self.assertEqual(self.client.get("/health").json, {"status": "ok"})
        self.assertEqual(self.client.get(self.route).status_code, 405)

    def test_host_text_is_stored_as_data(self):
        host = "archive's-test"
        self.client.post(self.route, json={**self.valid, "hostname": host}, headers=self.headers)
        self.assertEqual(self.rows()[0][1], host)
