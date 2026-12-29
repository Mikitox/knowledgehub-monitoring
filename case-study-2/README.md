# The Knowledge Hub · Case Study 2

**29 December 2026 · Core tasks and Flavor B · Local build**

The extended Case Study 1 collector saves each measurement in SQLite before sending it to Flask. The API has separate SQLite and MySQL backends. The Windows test used SQLite. A second lab test ran MySQL 8.4.9 with TLS. The Docker tests ran the API in a non-root container with temporary SQLite and in a separate Compose deployment with a named volume. The Compose test verified persistence after restart and container recreation. No Azure service or school VPN was provisioned during these tests.

## Repository continuity

This folder extends the root CS1 collector without changing its original code or data. The core CS2 assignment asks students to extend the CS1 foundation, modify its monitoring script and prepare the final code for submission in Git. The same repository therefore preserves the learning progression. No separate repository is required by the supplied core instructions.

## Project map

| Location | Purpose |
| --- | --- |
| Local evidence (not tracked) | Test views, screenshots and text logs are kept in the assessment evidence package |
| `docs/` | Sequence diagram source, references, network and deployment notes |
| `app.py`, `storage.py`, `wsgi.py` | Flask request checks, database writes and Gunicorn entry point |
| `collector/` | Extended CS1 command line program, HTTPS transport and optional Azure Monitor readings |
| `tests/` | 30 unit tests plus standalone package validation. Azure Monitor responses are fixtures; Compose safety controls are tested without Docker |
| `scripts/` | Repeatable local checks, packaging, database setup and private DNS checks |
| `Dockerfile`, `compose.yaml` | Flavor B image and optional laptop service on 127.0.0.1 only |
| `azure/` | Five Bicep entry points, shared modules, environment-based parameter examples and SQL schema |
| `scripts/build_release.py` | Generates a four-file App Service source bundle locally; no credentials or history |

## Local reproduction · Windows PowerShell

These commands run in the extracted project root. They use a separate virtual environment. The full tested Python dependency snapshot is in `requirements-tested.txt`. The app and collector have separate dependency manifests.

```powershell
python -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt -r collector\requirements.txt
& $python -m unittest discover -s tests -v
& $python scripts\local_check.py
& $python scripts\check_tools.py
& $python scripts\package_check.py
```

The local check uses temporary databases and a one-run key. It checks both accepted and rejected requests. A plain CS1 collection remains available with `python collector/monitoring.py collect --metrics cpu memory disk`. The optional `--send` flag requires `KH_API_KEY` and `KH_API_URL`. Existing CS1 history stays in the original repository. This package contains no old database. Uploads bypass inherited system proxy and netrc settings so a private endpoint is reached directly; the URL must be HTTPS except for the explicit loopback development endpoint.

## Container lab · Flavor B

The disposable check runs in a read-only container. Its API key is generated in memory. It uses no ports on the host.

```powershell
docker build -t knowledgehub-cs2-api:lab .
Get-Content -Raw scripts\container_check.py | docker run --rm -i --network none --read-only --cap-drop ALL --security-opt no-new-privileges --tmpfs /tmp:rw,noexec,nosuid,size=32m --tmpfs /srv/kh/instance:rw,uid=10001,gid=10001,mode=0700,size=8m knowledgehub-cs2-api:lab python -
```

For a separate interactive local test, Compose uses a named SQLite volume and publishes the API on loopback only. These commands create a fresh session key. They do not print it.

```powershell
$env:KH_API_KEY = [guid]::NewGuid().ToString("N")
$env:KH_API_URL = "http://127.0.0.1:18080/api/v1/metrics"
docker compose up --build --wait -d
& $python collector\monitoring.py collect --metrics cpu memory disk --send
docker compose down
Remove-Item Env:KH_API_KEY, Env:KH_API_URL
```

The repeatable persistence check below uses its own unique project, image tag and named volume. It refuses a non-local Docker context, occupied loopback port or pre-existing test resources. It verifies successful and rejected requests, restarts and recreates the container, then removes only its disposable resources. The Windows laptop test passed on 29 December 2026.

```powershell
& $python scripts\compose_check.py
```

The test is local and does not deploy Azure resources. Temporary local keys are for practice. No credentials belong in a submission, image, screenshot, command history or Git repository.

## API contract

`POST /api/v1/metrics` requires `Content-Type: application/json` and an `X-API-Key` header. The body contains exactly three fields.

```json
{"hostname":"kh-monitor","metric":"cpu","value":12.5}
```

| Result | Meaning |
| --- | --- |
| 201 | One committed row. The response includes its ID and UTC receipt time |
| 400 | Missing or extra fields, invalid JSON, empty name, or a non-finite or non-numeric value |
| 401 | Missing or incorrect API key |
| 413 or 415 | The body exceeds 16 KiB or the request has the wrong content type |
| 503 | The database write failed |
| GET /health | Process health only. No database or VPN claim |

CPU, disk and memory values are percentages. Cloud metrics are named `api_http_5xx` (count) and `mysql_cpu` (percent). Local history keeps the collection time and unit. The API uses the receipt time in UTC. Sending the same sample twice can create two rows. The collector stops on a failed upload and reports how many measurements were accepted. There is no automatic replay queue.

## Further references

The Azure operator notes are separate from the student report in [docs/Runbook.md](docs/Runbook.md). [docs/Validation.md](docs/Validation.md) records requirement coverage, tested outcomes and outstanding live acceptance checks. [docs/FlavorB-Comparison.md](docs/FlavorB-Comparison.md) compares the core hosting choice and container alternative; [docs/Endpoint-Management-Design.md](docs/Endpoint-Management-Design.md) contains the proposed Intune enrollment, profiles and compliance design. [docs/Network-Design.md](docs/Network-Design.md) maps the logical hybrid topology and subnet controls to the Bicep source. [docs/Sources.md](docs/Sources.md) lists the project evidence and technical references. [docs/Database-API-Design.md](docs/Database-API-Design.md) documents the current database, data model, API and selection justification. [docs/Project-Progress.md](docs/Project-Progress.md) records the SQL-to-MySQL design change, updated plan and risk register. [docs/Offline-Improvements.md](docs/Offline-Improvements.md) documents the offline runner, backup, dashboard and recovery tests. [docs/Security-Test-Matrix.md](docs/Security-Test-Matrix.md) lists the security acceptance tests. The current work does not include Azure spending, tenant changes, portal screenshots or a claim that the school tunnel works.
