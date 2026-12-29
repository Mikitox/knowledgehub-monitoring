"""Validate a fresh, minimal source release without Azure or network access."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

from build_release import FILES, build

ROOT = Path(__file__).resolve().parents[1]
# This runs inside the extracted ZIP, not the original project checkout.
SMOKE = r"""
import os
import secrets
import sqlite3
from pathlib import Path

os.environ.pop("KH_API_KEY", None)
try:
    import wsgi
except RuntimeError as exc:
    if "Set KH_API_KEY" not in str(exc):
        raise
else:
    raise RuntimeError("Missing API key did not prevent startup")
print("PASS  Missing API key prevented startup")

key = secrets.token_urlsafe(32)
os.environ["KH_API_KEY"] = key
import wsgi
client = wsgi.app.test_client()
payload = {"hostname": "release-check", "metric": "cpu", "value": 2.5}
def require(condition, message):
    if not condition:
        raise RuntimeError(message)

require(client.get("/health").status_code == 200, "Health failed")
require(client.post("/api/v1/metrics", json=payload).status_code == 401,
        "Unauthenticated request accepted")
headers = {"X-API-Key": key}
require(client.post("/api/v1/metrics", json={}, headers=headers).status_code == 400,
        "Invalid payload accepted")
response = client.post("/api/v1/metrics", json=payload, headers=headers)
require(response.status_code == 201, "Valid request failed")
with sqlite3.connect(Path(wsgi.app.instance_path) / "metrics.sqlite3") as db:
    rows = db.execute("SELECT id, hostname, metric, value FROM metrics").fetchall()
require(rows == [(response.json["id"], "release-check", "cpu", 2.5)],
        "Stored row does not match the receipt or rejected data was stored")
print("PASS  Extracted WSGI app: health, 401, 400, 201 and exact stored row")
"""


def check():
    with tempfile.TemporaryDirectory(prefix="kh-release-") as directory:
        root = Path(directory)
        source = root / "source"
        source.mkdir()
        for name in FILES:
            shutil.copyfile(ROOT / name, source / name)
        (source / ".env").write_text("SYNTHETIC_TEST_ONLY")
        (source / "monitoring.db").write_text("SYNTHETIC_HISTORY_ONLY")
        target = root / "release.zip"
        build(source, target)
        with zipfile.ZipFile(target) as package:
            if tuple(package.namelist()) != FILES or package.testzip():
                raise RuntimeError("Archive content or integrity mismatch")
            if any(package.read(name) != (source / name).read_bytes() for name in FILES):
                raise RuntimeError("Archive does not match the source files")
            package.extractall(root / "site")
        print("PASS  Exact application allowlist excludes synthetic key and history")
        original = target.read_bytes()
        try:
            build(source, target)
        except FileExistsError:
            if target.read_bytes() != original:
                raise RuntimeError("Existing release was modified")
        else:
            raise RuntimeError("Existing release was overwritten")
        print("PASS  Existing release remains unchanged")
        (source / FILES[0]).unlink()
        try:
            build(source, root / "invalid.zip")
        except ValueError:
            if (root / "invalid.zip").exists():
                raise RuntimeError("An incomplete release was created")
        else:
            raise RuntimeError("A missing source file was accepted")
        print("PASS  Missing source file rejected without creating an archive")
        # Strip inherited KH settings and PYTHONPATH; never connect to a real DB.
        env = {k: v for k, v in os.environ.items()
               if not k.upper().startswith("KH_") and k.upper() != "PYTHONPATH"}
        env["KH_DB_BACKEND"] = "sqlite"
        env["PYTHONNOUSERSITE"] = "1"
        result = subprocess.run([sys.executable, "-c", SMOKE], cwd=root / "site",
                                env=env, capture_output=True, text=True, timeout=30)
        if result.returncode:
            raise RuntimeError("Extracted API smoke test failed; exit code "
                               + str(result.returncode))
        # Never echo application logs or local configuration.
        print(result.stdout.strip())
    print("RESULT  |  Package passed; temporary test files removed")


if __name__ == "__main__":
    check()
