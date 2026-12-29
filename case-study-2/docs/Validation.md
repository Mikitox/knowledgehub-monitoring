# Knowledge Hub CS2 — verification and remaining acceptance checks

**Recorded: 29 December 2026 | Local implementation and offline validation**

This register separates a verified local result from a design or template, and from a test that is still dependent on Azure and the school VPN. It is not a statement that the complete hybrid environment has been deployed. The source of the requirements is the supplied Fontys CS2 core and Flavor B assignment material.

## Requirements and evidence

| Requirement | Current design or implementation | Evidence and status |
| --- | --- | --- |
| REQ-S2P2-01 Cloud foundation and governance | Hub-spoke foundation, explicit budget input, review-mode policy, tags and scoped RBAC modules | Five Bicep builds and selected invariant checks passed. Live policy, RBAC, actual cost and resource tags pending. |
| REQ-S2P2-02 Hybrid connectivity | Static routing, IKEv2 S2S gateway module, private DNS forwarding plan | Address-space and network controls compile. GNS3-to-Azure tunnel and traffic tests pending. |
| REQ-S2P2-03 Secure PaaS networking | Private endpoints, private DNS, public access disabled, application HTTPS only | Offline template checks reject public web or database access. Private DNS tests use simulated answers. Actual DNS, route, positive/negative access and SCM deployment pending. |
| REQ-S2P2-04 Central monitoring database | MySQL Flexible Server design, schema, TLS-only least-privilege writer | Local MySQL 8.4.9 test passed (TLS, write, read-back by reviewer, invalid login). Actual Azure MySQL version/tier/region and private write pending. |
| REQ-S2P2-05 API | Flask authenticated POST, schema validation, receipt, logging, controlled errors | Local unit/integration and Compose checks passed. Actual private App Service deployment pending. |
| REQ-S2P2-06 Enhanced monitoring | CS1 collector preserves SQLite history and uploads with requests; optional cloud metric collection | Local end-to-end CPU/memory/disk upload passed. Azure Monitor fixture tests passed; actual resource metric read is pending. |
| REQ-S2P2-07 Endpoint management | Proposed Intune enrollment, profiles and compliance in Endpoint-Management-Design.md | Tenant licensing, enrollment, profile status and device compliance are not validated here. Do not mark the requirement implemented from this code repository. |
| REQ-S2P2-08 Automation | Bicep, container image, repeatable database/API/deployment checks | Local and offline tests passed. Repeated Azure deployment and any automated Intune configuration remain pending. |
| REQ-S2P2-09 Project and compliance | Progress, cost limits, least privilege and minimised data | Record teacher feedback, approved retention and the separate project plan/risk/reflection before final submission. No blanket GDPR compliance claim. |

## Local test record

| Test ID | Method and expected outcome | Result |
| --- | --- | --- |
| L01 | Run the Python suite; API contract, upload, fixtures and Compose safety controls | 23/23 passed on Windows and the isolated Python lab |
| L02 | Local Flask/SQLite collector integration; positive and negative responses, preserved local history | Passed on Windows: three accepted samples, wrong key retained local history, invalid input did not change API data |
| L03 | Local TLS MySQL integration; independent row review; writer cannot SELECT | Passed in the earlier isolated lab; not rerun in the Windows Compose test |
| L04 | Bicep compile and inspect network, security, budget and governance invariants | Five templates built without compiler warnings; deliberately altered public access and gateway subnet configurations rejected |
| L05 | Compile network example with no VPN credentials; flags remain disabled | Passed; simulated enabled VPN, resolver and temporary DB access separately rejected |
| L06 | Direct non-root container with disposable SQLite | Passed in the earlier laptop container test |
| L07 | Persistent Compose deployment on Windows, 29 December 2026 12:20 UTC | Passed: loopback port, non-root UID/GID, read-only filesystem; HTTP 201 accepted, 401/400 rejected; row survives restart and container recreation; second receipt advances; logs omit the session key; isolated resources removed |
| L08 | Offline Compose guard tests: local context, existing resources/image, occupied port, runtime security/row mismatch | Five checks passed. They prevent accidental remote or existing project use; tests use mocks where appropriate. |
| L09 | Fresh package content and startup check; overwrite, missing file and key rejection, invalid and unauthenticated input | Passed in isolated Linux lab and on Windows; exact stored row from extracted WSGI app; no network or Azure. |
| L10 | Expanded unit checks: backup and restore, private dashboard, offline runner success and failure | 30/30 passed in both isolated Linux lab and Windows, including five history tests and two offline runner tests. |
| L11 | Simulated API storage outage and recovery | HTTP 503 kept history and created no central row; a NEW reading succeeded after recovery. Passed on Linux and Windows; no automatic replay. |
| L12 | Combined offline runner with Bicep | All selected steps passed on Linux with five template builds and intentional unsafe configurations rejected; Windows run passed Python/package/loopback stages without Bicep. |

### Reproducible commands

Run from the `case-study-2` directory in the same repository review branch.

```powershell
$python = ".\.venv\Scripts\python.exe"
& $python -m unittest discover -s tests -v
& $python scripts/local_check.py
& $python scripts/check_tools.py
& $python scripts/package_check.py
& $python scripts/compose_check.py
& $python scripts/check_templates.py
```

Bicep CLI and a running local Docker engine are separate prerequisites. The Compose validation requires the loopback test port to be free and creates a unique disposable project. Local evidence logs and screenshots are kept out of the public GitHub repository.

## Live acceptance checklist — not yet executed

| Gate | Owner / dependency | Evidence required before marking complete |
| --- | --- | --- |
| A01 Correct school subscription and permissions | Student + school administrator/tutor | Correct dedicated subscription, approved resource group scope, allowed location/providers, delegated permissions, approved cost estimate and budget |
| A02 Network and routing | Student + school VPN/lab availability | Hub/spoke resources, NSGs, static routes, connected S2S status and two-way test across intended subnets |
| A03 Private PaaS DNS and isolation | Student + approved deployment agent | Normal Azure hostnames resolve into intended PE subnet; API TLS works from GNS3; public API/DB access denied; unapproved source and direct Ubuntu-to-DB denied |
| A04 Managed data and API | Student + service provisioning | Package revision, schema and writer role, 201 response, matching MySQL row using independent SELECT reviewer; reject wrong key and invalid input |
| A05 Monitoring | Student + approved receiver | Actual API/database diagnostics, live resource metrics, alert/action history and receiver confirmation if possible |
| A06 Intune | Student + tenant administrator/tutor | Approved test device, enrollment strategy, designed profiles and compliance policy with actual assignment and compliance evidence if permission allows |
| A07 Cost and handover | Student + tutor | Actual spend by resource group, retained billable resources reviewed and cleanup/rollback recorded; evidence and personal reflection updated |

No Azure create/deploy command should run until A01 is accepted. A failed what-if or inaccessible private deployment agent is a blocker, not justification for temporarily exposing the API or database publicly.

## Remaining operational risks

- A local build may give false confidence about Azure provider combinations: use live what-if and private endpoint acceptance tests before claiming deployment.
- Cost can continue after flags are disabled or an app is stopped: separately verify billable resources and actual spend; do not assume a budget alert is a spending cap.
- Repeating the same observation can create duplicate API rows: no retry queue/idempotency claim yet; the collector preserves local history and reports partial delivery.
- A public Git repository must not contain credentials, database files or unredacted evidence. Use environment-based keys and keep private logs separately.
- A missing real Azure metric must not be interpreted as zero; the fixture test explicitly rejects absent data.
