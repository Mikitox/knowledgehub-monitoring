"""Validate the disposable local Compose deployment, including volume persistence.

Uses an isolated project and image tag, a generated session key, and synthetic rows.
Never deploys Azure resources or touches a pre-existing Compose project.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request

ROOT = Path(__file__).resolve().parents[1]
PORT = 18080
URL = f"http://127.0.0.1:{PORT}"
HOST = "kh-compose-test"


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def run_docker(*args, env=None, timeout=90):
    """Run Docker with argument boundaries intact; do not dump secrets."""
    result = subprocess.run(
        ["docker", *args], env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout, check=False,
    )
    if result.returncode:
        # Docker may print environment values. Report the operation, not its raw output.
        raise RuntimeError(f"Docker {args[0]} failed with exit {result.returncode}")
    return result.stdout.strip()


def validate_context(endpoint):
    require(isinstance(endpoint, str) and endpoint.startswith(("npipe://", "unix://")),
            "Refusing a non-local Docker endpoint")


def preflight(project, image, run=run_docker):
    host = os.environ.get("DOCKER_HOST")
    if host:
        validate_context(host)
    context = run("context", "show")
    endpoint = json.loads(run("context", "inspect", context,
                              "--format", "{{json .Endpoints.docker.Host}}"))
    validate_context(endpoint)
    label = f"label=com.docker.compose.project={project}"
    for args in (("ps", "-aq"), ("volume", "ls", "-q"), ("network", "ls", "-q")):
        require(not run(*args, "--filter", label), "Test project already has Docker resources")
    require(not run("image", "ls", "-q", image), "Test image already exists")
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", PORT))


def validate_security(bindings, user, readonly):
    require(bindings == {"8000/tcp": [{"HostIp": "127.0.0.1", "HostPort": str(PORT)}]},
            "API is not exclusively bound to the expected loopback port")
    require(user == "10001:10001", "Container is not running as the intended non-root user")
    require(readonly is True, "Container root filesystem is not read-only")


def expected_rows(rows, values):
    expected = [[HOST, "cpu", v] for v in values]
    require(rows == expected, "Stored rows differ from expected synthetic measurements")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def http_call(path, key=None, payload=None):
    """Local only: ignore inherited proxies and do not disclose the generated key."""
    headers = {"Content-Type": "application/json"}
    if key is not None:
        headers["X-API-Key"] = key
    body = json.dumps(payload).encode() if payload is not None else None
    request = Request(URL + path, data=body, headers=headers)
    opener = build_opener(ProxyHandler({}), NoRedirect())
    try:
        with opener.open(request, timeout=5) as response:
            return response.status, json.load(response)
    except HTTPError as exc:
        with exc:
            return exc.code, json.load(exc)


def wait_ready():
    for _ in range(40):
        try:
            if http_call("/health") == (200, {"status": "ok"}):
                return
        except (URLError, OSError):
            pass
        time.sleep(0.5)
    raise RuntimeError("API did not become ready")


def submit(key, value):
    return http_call("/api/v1/metrics", key,
                     {"hostname": HOST, "metric": "cpu", "value": value})


def main():
    suffix = secrets.token_hex(5)
    project = f"kh-compose-check-{suffix}"
    image = f"knowledgehub-cs2-api:composecheck-{suffix}"
    key = secrets.token_urlsafe(34)
    env = dict(os.environ, KH_API_KEY=key)
    preflight(project, image)
    label = f"label=com.docker.compose.project={project}"
    print("LOCAL COMPOSE  |  " + datetime.now(timezone.utc).isoformat(timespec="seconds"), flush=True)

    def report(message):
        print("PASS  " + message, flush=True)

    with tempfile.TemporaryDirectory(prefix="kh-compose-check-") as directory:
        override = Path(directory) / "compose.override.yaml"
        override.write_text(f"services:\n  api:\n    image: {image}\n", encoding="utf-8")
        prefix = ("compose", "-p", project, "-f", str(ROOT / "compose.yaml"), "-f", str(override))

        def compose(*args, timeout=90):
            return run_docker(*prefix, *args, env=env, timeout=timeout)

        def rows():
            source = ("import sqlite3,json; c=sqlite3.connect('instance/metrics.sqlite3'); "
                      "print(json.dumps(c.execute('SELECT hostname,metric,value FROM metrics "
                      "ORDER BY id').fetchall()))")
            return json.loads(compose("exec", "-T", "api", "python", "-c", source))

        def inspect_security():
            cid = compose("ps", "-q", "api")
            require(bool(cid), "API container was not found")
            fields = [
                json.loads(run_docker("inspect", "--format", "{{json " + field + "}}", cid))
                for field in (".HostConfig.PortBindings", ".Config.User", ".HostConfig.ReadonlyRootfs")
            ]
            validate_security(*fields)

        try:
            compose("up", "--build", "--wait", "--wait-timeout", "60", "-d", timeout=180)
            wait_ready()
            inspect_security()
            report("Loopback-only port, non-root UID/GID and read-only root filesystem")
            status, first = submit(key, 23.75)
            require(status == 201 and first.get("id") and first.get("received_at"), "First post failed")
            require(submit(secrets.token_urlsafe(20), 99)[0] == 401, "Wrong API key was accepted")
            require(submit(key, "not-a-number")[0] == 400, "Invalid metric value was accepted")
            expected_rows(rows(), [23.75])
            report("HTTP 201 stored one row; 401 and 400 did not alter storage")

            compose("restart", "api")
            wait_ready()
            expected_rows(rows(), [23.75])
            report("Named volume preserved the row across restart")

            compose("up", "-d", "--force-recreate", "--no-deps", "--wait",
                    "--wait-timeout", "60", "api")
            wait_ready()
            inspect_security()
            expected_rows(rows(), [23.75])
            report("Named volume preserved the row across container recreation")
            status, second = submit(key, 42.5)
            require(status == 201 and second.get("id", 0) > first["id"], "Second post failed")
            expected_rows(rows(), [23.75, 42.5])
            logs = compose("logs", "--no-color", "api")
            require(key not in logs and "status=201" in logs, "Missing status or key leaked in logs")
            report("Second receipt advanced; final rows match; status log omits session key")
        finally:
            # Preflight guarantees the project and image did not exist before this run.
            compose("down", "--volumes", "--remove-orphans")
            if run_docker("image", "ls", "-q", image):
                run_docker("image", "rm", image)
            for args in (("ps", "-aq"), ("volume", "ls", "-q"), ("network", "ls", "-q")):
                require(not run_docker(*args, "--filter", label), "Test cleanup incomplete")
            report("Removed isolated container, network, volume and image tag")
    print("RESULT  |  Persistent Compose integration passed; no Azure deployment", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, subprocess.SubprocessError, ValueError) as error:
        raise SystemExit("FAIL  " + str(error)) from None
