"""Run an isolated loopback collector test. Optional MySQL mode is local only."""
import argparse
from contextlib import closing, contextmanager
from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from threading import Thread
from unittest.mock import patch

import requests
from werkzeug.serving import make_server

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import create_app
from storage import MySQLStorage


def check(ok, text):
    if not ok:
        raise RuntimeError(text)
    print("PASS  " + text, flush=True)


@contextmanager
def serve(app, log):
    """Run a WSGI server on an ephemeral port and capture the application log."""
    handler = logging.FileHandler(log, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(levelname)-8s %(message)s"))
    previous = app.logger.handlers[:]
    app.logger.handlers[:] = [handler]
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    server = make_server("127.0.0.1", 0, app)
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        worker.join(timeout=3)
        server.server_close()
        app.logger.handlers[:] = previous
        handler.close()


def run_cli(directory, url, key, *args):
    # No MySQL credentials are passed to the collector.
    env = {k:v for k,v in os.environ.items() if not k.startswith("KH_")}
    env.update(KH_API_URL=url, KH_API_KEY=key, NO_PROXY="127.0.0.1,localhost")
    result = subprocess.run([sys.executable, "monitoring.py", *args], env=env, cwd=directory,
                            text=True, capture_output=True, timeout=50)
    print("python monitoring.py", *args)
    print(result.stdout.strip())
    if result.stderr:
        print(result.stderr.strip())
    return result.returncode


def local_count(directory):
    with closing(sqlite3.connect(directory / "monitoring.db")) as db:
        return db.execute("SELECT COUNT(*) FROM measurements").fetchone()[0]


def verify(work, mysql, logfile):
    secret = secrets.token_urlsafe(32)
    source = work / "collector"
    source.mkdir()
    for path in (ROOT / "collector").glob("*.py"):
        shutil.copyfile(path, source / path.name)
    outfile = work / "api.sqlite3"
    mode = "MySQL" if mysql else "SQLite"
    print(f"LOCAL INTEGRATION  |  Flask + {mode}  |  {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    if mysql:
        if os.environ.get("KH_MYSQL_HOST") not in ("127.0.0.1", "localhost"):
            raise ValueError("This test accepts only a disposable local MySQL instance.")
        import mysql.connector
        os.environ["KH_DB_BACKEND"] = "mysql"
        writer = MySQLStorage()
        reader = dict(writer.options, user=os.environ["KH_REVIEW_USER"], password=os.environ["KH_REVIEW_PASSWORD"])
        with closing(mysql.connector.connect(**writer.options)) as conn, closing(conn.cursor()) as c:
            c.execute("SELECT VERSION(), CURRENT_USER()")
            print("MySQL version and account:", *c.fetchone())
            c.execute("SHOW SESSION STATUS LIKE 'Ssl_version'")
            ssl = c.fetchone()[1]
            check(bool(ssl), "Writer connected over "+ssl+" with certificate and hostname checks enabled")
            try:
                c.execute("SELECT COUNT(*) FROM metrics")
            except mysql.connector.Error as err:
                check(err.errno == 1142, "Writer has no SELECT permission (MySQL 1142)")
            else:
                raise RuntimeError("The writer must have INSERT only")
    app = create_app(None if mysql else outfile, secret)

    def query(after=0):
        db = mysql.connector.connect(**reader) if mysql else sqlite3.connect(outfile)
        with closing(db), closing(db.cursor()) as c:
            c.execute("SELECT id,hostname,metric,value,received_at FROM metrics WHERE id > "+
                      ("%s" if mysql else "?")+" ORDER BY id", (after,))
            return c.fetchall()

    before = query()
    start = before[-1][0] if before else 0
    with serve(app, logfile) as base:
        url = base + "/api/v1/metrics"
        with requests.Session() as session:
            session.trust_env = False
            health = session.get(base + "/health", timeout=5)
            check(health.status_code == 200 and health.json() == {"status":"ok"}, "GET /health returned 200")
            success = run_cli(source, url, secret, "collect", "--metrics", "cpu", "memory", "disk", "--send")
            check(success == 0, "CLI returned success after three HTTP 201 responses")
            rows = query(start)
            with closing(sqlite3.connect(source/"monitoring.db")) as local:
                original = local.execute("SELECT hostname,metric,value FROM measurements ORDER BY id").fetchall()
            check(len(rows) == 3 and [r[1:4] for r in rows] == original,
                  "All three hostnames, metric names and values match the local SQLite history")
            print("\nSELECT id, hostname, metric, value, received_at FROM metrics  (new rows)")
            for i, host, metric, value, stamp in rows:
                print(f"{i:4}  {host:16} {metric:9} {value:6.1f} %   {stamp} UTC")
            print()
            bad = run_cli(source, url, secrets.token_urlsafe(24), "collect", "--metrics", "memory", "--send")
            check(bad == 1 and local_count(source) == 4, "HTTP 401 kept the fourth sample in local history")
            h = {"X-API-Key": secret}
            for status, body in [(400, {"json":{"hostname":"kh"}}), (415, {"data":"wrong type"}),
                                 (413, {"json":{"large":"x"*16400}})]:
                result = session.post(url, headers=h, timeout=8, **body)
                check(result.status_code == status, f"HTTP {status}  {result.json()['error']}")
            check(query(start) == rows, "All rejected requests left the API database unchanged")
            if not mysql:
                from storage import StorageError
                with patch("storage.SQLiteStorage.save", side_effect=StorageError("Synthetic outage")):
                    failed = run_cli(source, url, secret, "collect", "--metrics", "memory", "--send")
                check(failed == 1 and local_count(source) == 5,
                      "HTTP 503 during simulated storage outage preserved local history")
                check(query(start) == rows, "Failed write did not create an API row")
                recovered = run_cli(source, url, secret, "collect", "--metrics", "memory", "--send")
                check(recovered == 0 and local_count(source) == 6 and len(query(start)) == 4,
                      "New observation succeeded after recovery; old failed sample was not blindly replayed")

    if mysql:
        with patch.dict(os.environ, {"KH_MYSQL_PASSWORD":secrets.token_urlsafe(32)}):
            with serve(create_app(api_key=secret), logfile) as base:
                r = requests.post(base+"/api/v1/metrics", headers={"X-API-Key":secret},
                                  json=dict(hostname="test", metric="disk", value=7), timeout=12)
                check(r.status_code == 503 and query(start) == rows, "Invalid database login returned 503 with no insert")
    text = logfile.read_text(encoding="utf-8")
    check(text.count("status=201") == (3 if mysql else 4) and "status=401" in text and secret not in text, "Logs contain 201 and 401 without the API key")
    print(f"RESULT  |  {mode} local integration passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mysql", action="store_true", help="Use a disposable local MySQL DB and separate reader")
    parser.add_argument("--log", type=Path, help="New log path (existing files are preserved)")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        target = args.log or Path(tmp) / "app.log"
        target.touch(exist_ok=False)
        verify(Path(tmp), args.mysql, target)
