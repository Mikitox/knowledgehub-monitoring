"""Metric ingestion for the Knowledge Hub monitoring lab."""

from datetime import datetime, timezone
from hmac import compare_digest
from math import isfinite
from pathlib import Path
import logging
import os

from flask import Flask, request

from storage import MySQLStorage, SQLiteStorage, StorageError


def create_app(db_path=None, api_key=None):
    app = Flask(__name__, instance_relative_config=True)
    app.logger.setLevel(logging.INFO)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
    key = api_key if api_key is not None else os.environ.get("KH_API_KEY", "")
    if not key.strip():
        raise RuntimeError("Set KH_API_KEY before starting the API.")
    backend = os.environ.get("KH_DB_BACKEND", "sqlite").lower()
    if db_path is not None or backend == "sqlite":
        path = Path(db_path) if db_path is not None else Path(app.instance_path) / "metrics.sqlite3"
        storage = SQLiteStorage(path)
    elif backend == "mysql":
        storage = MySQLStorage()
    else:
        raise RuntimeError("KH_DB_BACKEND must be sqlite or mysql.")

    @app.get("/health")
    def health():
        """Report HTTP process readiness."""
        return {"status": "ok"}

    @app.after_request
    def log_result(response):
        if request.endpoint == "ingest":
            app.logger.info("POST /api/v1/metrics status=%s", response.status_code)
        return response

    @app.post("/api/v1/metrics")
    def ingest():
        supplied_key = request.headers.get("X-API-Key", "")
        if not compare_digest(supplied_key.encode("utf-8"), key.encode("utf-8")):
            app.logger.warning("Metric submission rejected: authentication failed")
            return {"error": "Missing or invalid API key"}, 401
        if not request.is_json:
            return {"error": "Expected application/json"}, 415
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict) or set(payload) != {"hostname", "metric", "value"}:
            app.logger.warning("Metric submission rejected: invalid payload fields")
            return {"error": "Send hostname, metric and value"}, 400
        hostname, metric, value = payload["hostname"], payload["metric"], payload["value"]
        if not isinstance(hostname, str) or not 1 <= len(hostname.strip()) <= 253:
            return {"error": "hostname must be a non-empty string up to 253 characters"}, 400
        if not isinstance(metric, str) or not 1 <= len(metric.strip()) <= 64:
            return {"error": "metric must be a non-empty string up to 64 characters"}, 400
        try:
            numeric_value = float(value) if type(value) in (int, float) else float("nan")
        except OverflowError:
            numeric_value = float("nan")
        if not isfinite(numeric_value):
            return {"error": "value must be a finite number"}, 400
        received_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        try:
            metric_id = storage.save(hostname.strip(), metric.strip(), numeric_value, received_at)
        except StorageError as exc:
            app.logger.error("Metric storage unavailable: %s", exc)
            return {"error": "Metric storage unavailable"}, 503
        app.logger.info("Metric stored with ID %s", metric_id)
        return {"id": metric_id, "received_at": received_at}, 201

    @app.errorhandler(413)
    def payload_too_large(_error):
        return {"error": "Payload exceeds 16 KiB"}, 413

    return app
