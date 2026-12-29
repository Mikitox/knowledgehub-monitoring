"""SQLite for the lab and certificate-verified MySQL for cloud deployment."""

from contextlib import closing
from datetime import datetime
import os
from pathlib import Path
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS metrics (
    id INTEGER PRIMARY KEY,
    hostname TEXT NOT NULL,
    metric TEXT NOT NULL,
    value REAL NOT NULL,
    received_at TEXT NOT NULL
)
"""


class StorageError(RuntimeError):
    """The configured data store could not persist a metric."""


class SQLiteStorage:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(SCHEMA)

    def save(self, hostname, metric, value, received_at):
        try:
            with closing(sqlite3.connect(self.path)) as db, db:
                row = db.execute(
                    "INSERT INTO metrics (hostname, metric, value, received_at) VALUES (?, ?, ?, ?)",
                    (hostname, metric, value, received_at),
                )
                return row.lastrowid
        except sqlite3.Error:
            raise StorageError("SQLite write failed") from None


class MySQLStorage:
    def __init__(self):
        import mysql.connector

        self.connector = mysql.connector
        self.options = {
            field: os.environ["KH_MYSQL_" + field.upper()]
            for field in ("host", "user", "password", "database")
        }
        self.options.update(
            port=int(os.environ.get("KH_MYSQL_PORT", "3306")),
            ssl_ca=os.environ["KH_MYSQL_SSL_CA"],
            ssl_verify_cert=True,
            ssl_verify_identity=True,
            connection_timeout=5,
            read_timeout=8,
            write_timeout=8,
            use_pure=True,
        )

    def save(self, hostname, metric, value, received_at):
        timestamp = datetime.fromisoformat(received_at).replace(tzinfo=None)
        try:
            with closing(self.connector.connect(**self.options)) as db:
                with closing(db.cursor()) as cursor:
                    cursor.execute(
                        "INSERT INTO metrics (hostname, metric, value, received_at) VALUES (%s, %s, %s, %s)",
                        (hostname, metric, value, timestamp),
                    )
                    metric_id = cursor.lastrowid
                db.commit()
                return metric_id
        except self.connector.Error:
            raise StorageError("MySQL write failed") from None
