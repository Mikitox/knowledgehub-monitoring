# Task 2 — updated monitoring database and API design

**29 December 2026 | Current implementation baseline, replacing the SQL-specific design assumptions only.**

## Database choice

| Option | Technical fit | Cost and responsibility |
| --- | --- | --- |
| MySQL Flexible Server (selected) | Managed relational data store; current Python connector, table schema, TLS and restricted writer already exercised locally. The planned database uses Private Link. | Provider-managed service; estimate compute, allocated storage, backups, networking and monitoring. The template proposes a small Burstable instance, subject to availability and approved workload. |
| Azure SQL Database (earlier candidate) | Also appropriate for relational metrics and private connectivity. Would need a different database connector, DDL, role design and validation. | Managed service; compare the relevant pricing model using the same workload and availability requirements. Potential serverless savings depend on eligible configuration and idle time. |
| Self-managed database on Azure VM | Flexible administration and engine choice. Not necessary to meet the current small API use case. | Azure VM compute, disks, backups and any licenses are operational expenditure; student/team additionally owns OS and database updates, recovery and availability. |
| Purchased on-premises database server | May fit an existing physical infrastructure strategy; not the managed cloud solution selected by this assignment. | Upfront hardware investment is capital expenditure; power, support, maintenance and replacement remain operational costs. |

Recommendation: MySQL Flexible Server for the current design, not because it is automatically cheaper, but because it matches the chosen implementation and a managed service limits the team's operational responsibilities. The previous Azure SQL report documents the original comparison; this update records the decision. No cloud quote is represented as approved. See [Sources.md](Sources.md) for MySQL, App Service and private networking references.

## Current resource proposal

These are values in the source templates, not verified Azure resource properties or a guaranteed compatible combination.

| Component | Proposed baseline |
| --- | --- |
| MySQL | 8.4, Standard_B1ms Burstable, 32 GB provisioned storage, autogrow disabled, seven-day backup retention, no geo-redundant backup |
| App Service | Linux Basic B1, one instance, Python 3.12, Gunicorn WSGI entry point |
| Network | Both services have public access disabled; distinct private endpoints; App Service outbound integration to MySQL on TCP 3306 |
| MySQL private DNS | privatelink.mysql.database.azure.com; normal server hostname used for TLS hostname checking |
| App Service private DNS | privatelink.azurewebsites.net; normal HTTPS app and SCM hostnames resolved privately |
| Identity and authentication | Generated API key, dedicated INSERT-only database writer, separate schema administrator and independent verification reader |
| Observability | App and database diagnostics plus database CPU alert, subject to an approved receiver and cost allowance |

The older Task 2 report's 5 GB storage figure was a workload-comparison assumption, not the current provisioned storage parameter. Recalculate both the database and app cost using actual approved region and plan, plus common networking, logs and expected duration. Compare a short lab window and continuous collection. Include fixed costs even with low traffic. No numeric estimate is reliable until the subscription, location, price offer, permitted SKU and duration are confirmed. Confirm whether the proposed 32 GB, backup retention and no autogrow meet the intended workload; they are not production sizing assurances.

## Implementation data model

Source: [schema.sql](../azure/schema.sql). One central row corresponds to one accepted measurement.

| Field | MySQL definition | Meaning |
| --- | --- | --- |
| id | BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY | Server-generated receipt identifier |
| hostname | VARCHAR(253) NOT NULL | Collector-provided host label, trimmed and validated |
| metric | VARCHAR(64) NOT NULL | Measurement name, trimmed and validated |
| value | DOUBLE NOT NULL | Finite numeric measurement |
| received_at | DATETIME NOT NULL | UTC API receipt time, stored without an explicit time-zone offset |

MySQL DATETIME does not preserve the UTC offset; the application records UTC before inserting. The central row currently lacks original collection time, explicit unit and an idempotency key. Those values must not be inferred from receipt time. The local collector retains collection history and unit; future replay or historical analysis would require a separately agreed schema migration.

## API behavior

The Flask API accepts only POST /api/v1/metrics for writes. The caller sends application/json, X-API-Key and exactly three fields:

```json
{"hostname":"kh-monitor","metric":"cpu","value":12.5}
```

| HTTP status | Meaning |
| --- | --- |
| 201 | One committed row; response contains ID and UTC receipt time |
| 400 | Invalid or extra fields, malformed JSON, invalid names or non-finite value |
| 401 | Missing or incorrect API key |
| 413 / 415 | Body over 16 KiB / incorrect content type |
| 503 | Database write failure |
| GET /health → 200 | HTTP process readiness; does not prove a database connection |

The cloud app opens a MySQL connection with trusted CA and certificate/hostname verification, uses parameterized INSERT and commits each measurement. The schema setup admin is not the runtime writer. No read API is included in scope. An independent approved reader can verify a receipt ID from MySQL. The API key is a lab authentication choice; a production design would require a stronger identity lifecycle and rotation policy.

See [Sequence.mmd](Sequence.mmd) for the flow, [Network-Design.md](Network-Design.md) for network controls, [Validation.md](Validation.md) for tests and acceptance gates, and [Project-Progress.md](Project-Progress.md) for the updated risk register.

## What has been proven?

Local Flask/SQLite and MySQL TLS checks, negative request and login tests, Docker persistence, and fresh package tests provide evidence for code and deployment preparation. Actual Azure resource provisioning, TLS over Private Link, private SCM deployment, denied public access, tunnel connectivity, diagnostics, actual charges and end-to-end ingestion from GNS3 are still pending. The database/hosting recommendation is provisional until the permitted subscription and deployment combination are reviewed.
