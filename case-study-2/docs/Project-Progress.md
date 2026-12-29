# CS2 project plan update and change record

**29 December 2026 — local implementation checkpoint; cloud acceptance pending.**

This is a supplement to the original Task 1 planning and Task 2 design reports, not a substitute for their initial risk assessment or teacher feedback. The scope remains The Knowledge Hub, core tasks and Flavor B. The shared group project is outside this repository.

## Design baseline change

The earlier landing-zone design referred to Azure SQL Database. The current implementation adopts Azure Database for MySQL Flexible Server, following the selected MySQL direction. Use the current Bicep sources, [Network-Design.md](Network-Design.md) and [Runbook.md](Runbook.md) for deployment settings rather than the older SQL-specific diagrams and tables.

| Earlier design detail | Current design baseline |
| --- | --- |
| Azure SQL Database and logical SQL server | MySQL Flexible Server, database knowledgehub, table metrics |
| SQL port 1433 | MySQL TCP 3306, TLS with certificate and hostname verification |
| privatelink.database.windows.net | privatelink.mysql.database.azure.com |
| SQL-specific data service role | Approved resource-scoped MySQL role; supply its verified role definition ID |
| SQL driver and statements | mysql-connector-python and parameterized MySQL INSERT |
| On-premises monitor sends to API | Unchanged; direct database access is not allowed |
| Private endpoint and App Service outbound integration | Unchanged design principle; actual provider acceptance pending |

Rationale: MySQL fits the selected database direction and the local Python implementation has already demonstrated encrypted writes with a restricted INSERT account. A managed database reduces self-managed database maintenance. SQL Database remains a valid managed alternative, and switching database engines is not inherently a cost saving. Compare approved region, compute, storage, backup, networking, licenses where applicable and administration effort before any purchase. A self-managed database on a VM would add operating system, patching and backup responsibilities; no VM or on-premises hardware purchase is proposed. See the [updated database and API selection](Database-API-Design.md), the [hosting comparison](FlavorB-Comparison.md) and [technical sources](Sources.md).

## Plan update

| Task | Evidence completed offline | Exit condition still open | Remaining active effort estimate* |
| --- | --- | --- | --- |
| 1 — Plan | Original requirements, initial plan, initial risks and this update | Confirm tutor feedback and resource access | 1–2 h |
| 2 — Design | Network, API, MySQL and container comparison; design change above | Reconcile original diagrams/teacher feedback with current design | 1–3 h |
| 3 — Implement | IaC, local database/API/container checks | Approved Azure deployment, VPN and private database connectivity | 5–9 h |
| 4 — Integrate | Collector code, unit/integration checks, Intune design, diagnostic templates | Real private API, monitoring and approved test device | 4–8 h |
| 5 — Validate | Local test record, package check, runbook, release sources | Real end-to-end traffic, access-denial evidence, costs, reflection and submission review | 3–6 h |

*Planning estimates only (14–28 active hours total); approval, provisioning, school availability and feedback can add calendar time. Do not equate time spent or local test count with completion of the real cloud requirements.

## Updated risk register

Likelihood and impact are qualitative judgments, not measured probabilities. Owner is the individual student unless another dependency is named.

| Risk | L / I | Current state / trigger | Response and owner |
| --- | --- | --- | --- |
| Incorrect or unavailable student subscription | High / High | Correct dedicated subscription and permissions have not been verified | Keep deployments paused; student requests course scope and administrator confirms delegation |
| VPN peer unavailable or unreachable | High / High | Live GNS3 peer and route are not confirmed | Student and lab administrator confirm approved peer; record simulation separately if necessary |
| CIDR overlap or wrong private DNS route | Medium / High | Older lab and logical address plans differ | Student inventories live prefixes and tests normal hostnames, TLS and return routes before acceptance |
| Unexpected recurring Azure cost | Medium / High | Gateway, DNS resolver, plan and database may incur charges | Student obtains estimate and spending approval; budget owner reviews charges and retained resources |
| Public endpoint or credential exposure | Medium / High | Repository is public; cloud public-access denial still untested | Student keeps secrets/evidence outside Git and verifies private and denied access; never enable public access as a workaround |
| Lost or duplicate telemetry | Medium / High | Local history persists; no automated replay or idempotency | Student tests interrupted delivery and reports partial success; if replay is required, design a unique measurement identity |
| Data retention or privacy gap | Medium / High | Synthetic data only so far; live retention and access not accepted | Student confirms approved purpose, minimum fields, retention, access and logs with tutor |
| Design/code drift and stale documentation | High / Medium | Earlier SQL-specific report differs from MySQL template | Student uses this change record, checks diagrams and reruns tests for each changed release |
| Optional work displaces real core tests | Medium / High | Flavor B locally demonstrated; cloud gates remain | Student prioritizes core acceptance before another container platform pilot |

## Reproducible evidence

- [Validation.md](Validation.md): nine requirements, local test outcomes and live acceptance gates.
- [Runbook.md](Runbook.md): local checks, deployment prerequisites and safe sequencing.
- `scripts/package_check.py`: builds a fresh four-file archive, checks the allowlist and byte-for-byte contents, refuses overwrite and missing sources, then exercises the WSGI app from the extracted archive with a synthetic SQLite database and no network. Run from `case-study-2` with `python scripts/package_check.py`. The current check passed in the isolated Linux lab and on Windows. The earlier Gunicorn launch was a separate Linux test; the portable check does not launch a live HTTP server or deploy App Service.
- The student keeps original assessment documents and raw evidence private. Record relevant test date, command, revision and result with each evidence item. No screenshots of live Azure resources are asserted by this checkpoint.

## Final reflection — student review required

Do not claim completed live deployment, independently authored code or personal learning without checking the work. For the final reflection, answer in your own words: what changed from CS1; why MySQL and the private API were selected; which local and negative tests you can reproduce and explain; how the cloud access and cost constraints affected decisions; what you would improve next; what real teacher feedback was received and acted upon. Identify AI assistance and your own verification accurately.

## Pre-mortem

A month later, the project could fail because no one owns the subscription/VPN decision, an old SQL diagram is followed during deployment, or local checks are mistaken for live end-to-end proof. Counter these with an assigned access request, one current technical baseline and separate acceptance gates. An approved simulated peer may be practical, but only with explicit tutor acceptance and labeled simulation evidence.
