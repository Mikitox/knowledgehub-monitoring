# CS2 — offline operational improvements

**29 December 2026 | Local checks only.** These additions support the current MySQL/private-API design; they do not prove that the school network or Azure is available.

## Reproducible validation

From the case-study-2 folder in the activated Python environment:

```powershell
python scripts/validate_offline.py
python scripts/validate_offline.py --integration --bicep bicep
```

The first command runs all unit checks and the fresh ZIP package check. The second explicitly adds the disposable loopback collector test and the installed Bicep CLI. A failed stage terminates the runner with a nonzero exit code. The optional GitHub Actions example in this directory is intentionally not an active workflow; it needs review of runner policy, dependency versions, permissions and costs before being enabled. It would run offline Python checks, not authenticate to Azure. Bicep compilation can be included once the runner's trusted Bicep installation is arranged. No Actions usage is claimed.

## Backup and recovery

The collector's history is separate from the API's cloud database. The new history utility uses SQLite's backup operation through a read-only source connection, verifies the copied schema and integrity, and refuses to replace an existing destination. Example commands use a new local file in the ignored evidence folder; do not commit real monitoring history.

```powershell
python scripts/history_tools.py backup collector/monitoring.db evidence/history-backup.db
python scripts/history_tools.py backup evidence/history-backup.db evidence/history-restored.db
python scripts/history_tools.py dashboard evidence/dashboard-restored.html --source evidence/history-restored.db
```

Tested with a synthetic one-row database: copy, separate restore and matching contents; existing file refusal; missing file and wrong schema refusal. A manual restore into a NEW file is verified; do not replace the live database automatically. Stop the collector and obtain the owner's review before switching an operational database. Protect and restrict the backup storage; set a retention policy before using real data.

Cloud recovery remains a separate acceptance task: the template proposes seven-day MySQL backup retention without geo-redundancy. Before deployment, confirm the approved recovery point and recovery time objectives with the tutor. In a future authorized test, restore a synthetic dataset to a separate private MySQL instance, verify rows and access restrictions, measure recovery duration, and remove temporary resources after approval. No real cloud restore or backup recovery time has been demonstrated. A separate restore may incur costs.

## Dashboard

```powershell
python scripts/history_tools.py dashboard evidence/dashboard-demo.html
```

Open the new HTML file locally. It shows recent CPU, memory and disk percentage samples, with synthetic demo data clearly marked. For real history, supply an explicit SQLite source, as in the restore example. It uses no external network calls, filters non-finite/out-of-range readings and escapes source text. There is no live refresh, external hosting, alerting or Azure monitoring claim. Actual local history and exported dashboards may contain hostnames and must remain private.

## Interrupted delivery and duplicate prevention

The loopback integration now forces a storage failure, checks HTTP 503 with no central insert while local history is retained, and checks delivery of a *new* reading after recovery. No automatic replay occurs. A timeout can be ambiguous: the remote write may already have committed even if the response never reached the collector. Therefore repeated submission of an old reading is not safe with the existing three-field API contract.

A future reliable outbox should generate a stable unique observation ID at collection time, store it atomically with the local sample and delivery state, add a unique constraint in the central database, and return a verified original receipt on a duplicate with identical content. It must reject conflicting reuse, preserve the INSERT-only runtime permission boundary or provide a narrowly scoped database operation, and migrate existing data with backup and rollback. Validate concurrent retries, timeout after commit, different payload with same ID, restart, duplicate row count, and MySQL TLS/least privilege before enabling replay. This changes the data contract and is not implemented in the current revision.

## Security and operations

The API already rejects invalid credentials, malformed data, oversized bodies and database errors. A service-wide rate limit is not implemented: an in-process counter would not enforce consistent limits across two Gunicorn workers or scaled instances. If needed, agree a per-client expected ingest rate and implement a shared/private gateway or equivalent coordination, return 429, and test burst/normal rates and recovery. No public gateway or paid resource is introduced for this optional improvement.

## Assessment evidence mapping

| Evidence | Relevant learning outcome | What to explain / qualification |
| --- | --- | --- |
| Offline runner, unit tests and release validation | Programming, Professional Standard | Demonstrate a passing run and a deliberately failed stage; show an actual log rather than claiming deployed CI |
| SQLite backup and restored snapshot | Managing | Explain why a separate verified copy is safer than overwriting the operational database; cloud restore still pending |
| Static dashboard | Programming, Managing | Explain the data source and the difference between a latest local snapshot and live Azure monitoring |
| Interrupted storage response | Programming, Managing | Explain partial delivery, saved local history and why an ambiguous request must not be blindly retried |
| Network access test matrix | Securing, Provisioning & Connecting | Explain allowed and denied paths; actual private network access still requires live evidence |
| Change record and risk register | Professional Standard | Use actual feedback and identify AI-assisted work accurately; student must independently review and demonstrate understanding |

## Pre-mortem

- The backup exists but never gets restored: require a verified separate restore and protect copies.
- A public report or CI log leaks real hostnames: use synthetic data for public evidence, keep real logs private.
- A retry feature silently produces duplicates: do not activate replay until identity, transaction and concurrency tests pass for both database backends.
