# Technical runbook · Knowledge Hub

This file accompanies the code. The progress report describes the test results. Cloud operations below describe a future deployment only. The Azure environment remains unchanged.

## 1. Checks with no Azure deployment

Python 3.12 and the packages in both requirements files cover the local tests. Bicep CLI is a separate dependency. These commands work from the case-study-2 directory with the Python environment activated.

```text
python -m unittest discover -s tests -v
python scripts/local_check.py
python scripts/check_tools.py
python scripts/compose_check.py
python scripts/check_templates.py
python scripts/package_check.py
python scripts/validate_offline.py --integration --bicep bicep
python scripts/build_release.py release/new-build.zip
```

The release builder only includes app.py, storage.py, wsgi.py and requirements.txt. It refuses to overwrite an existing archive. The template checker compiles all five entry points into a temporary directory, tests the selected configuration properties, then verifies rejection of three deliberately altered infrastructure copies in memory. It also compiles the network example without VPN secrets and rejects deliberately enabled gateway, resolver and database-setup flags. The Compose checker uses a fresh disposable local project, a generated session key and the loopback test port; it does not change an existing project.

### MySQL reproduction

The isolated test used MySQL Community Server 8.4.9 on 127.0.0.1 with TCP 33316 and a temporary certificate whose subject alternative name included 127.0.0.1. The server required encrypted transport. An administrator applied `azure/schema.sql`, then granted a TLS-only account INSERT on `knowledgehub.metrics`. A separate reviewer connection ran the verification query. In the disposable lab the reviewer was the local administrator. A cloud reviewer only needs SELECT for the relevant table.

| Variable | Use |
| --- | --- |
| KH_MYSQL_HOST, KH_MYSQL_PORT | Local host and port or normal cloud database name and port 3306 |
| KH_MYSQL_SSL_CA | Trusted CA file path. The app checks both the certificate and the hostname |
| KH_MYSQL_USER, KH_MYSQL_PASSWORD | API writer account kh_writer and its unique secret |
| KH_MYSQL_DATABASE | knowledgehub |
| KH_ADMIN_USER, KH_ADMIN_PASSWORD | Schema setup only. Cloud admin name in the template is kh_admin |
| KH_REVIEW_USER, KH_REVIEW_PASSWORD | Disposable local integration check only. Never App Service settings |
| KH_DB_BACKEND | mysql for the managed database, sqlite for local exercises |

The one-time initializer `python scripts/init_mysql.py --local` is for a fresh, disposable loopback database. It creates a new TLS-only writer account and fails if that account exists. It does not rotate passwords. The sample hostname pattern '%' relies on network controls, TLS and credentials. A production role can be restricted further after the true source address is known. The equivalent cloud command omits `--local` and checks the private IP before connection. Administrator credentials stay outside App Service.

With these settings available, `python scripts/local_check.py --mysql` tests the local writer and uses the independent reviewer to verify the rows. It appends test rows and specifically refuses remote servers. A new log can be saved with `--log new-test.log`. Negative login tests are restricted to the disposable environment.

## 2. Bicep deployment design

All entry points use subscription scope. The intended target is the individual school lab subscription. No amount has been entered as an approved budget. The project group's other subscription is outside this scope.

| Entry point | Inputs and effect |
| --- | --- |
| azure/budget.bicep | Explicit monthlyLimit in billing currency, startDate on the first day of a month and an approved recipients array. Actual cost alerts at 50%, 80% and 100% filter the three project resource groups. This does not halt spending. |
| azure/foundation.bicep | Required location. Creates three tagged groups, hub, spoke, peering, NSGs and DNS zones. enableVpn, enableResolver and allowDbSetup default to false. DNS zones can incur charges even with these switches off. |
| azure/governance.bicep | Two subscription-level definitions and one initiative. Their assignments affect the three case groups only. enforce defaults to false. Group object IDs are optional. The approved MySQL role needs a complete role definition ID. Empty inputs skip their role assignment. |
| azure/workload.bicep | location, unique appName and mysqlName, and three secure values. Creates the Linux plan, API, MySQL server, database, endpoints and DNS groups. It does not upload the Python files, create the SQL account or populate tables. |
| azure/monitoring.bicep | Names, region and approved actionGroupId. Sends diagnostics to a 30-day Log Analytics workspace and creates a five-minute average CPU alert with a default threshold of 80% evaluated every minute. |

The examples under `azure/params` read environment variables. During local testing the parameter files were compiled using dummy values. Required environment variables must be present; VPN credentials can be omitted from the network-only example while the VPN is disabled. Secret parameter output may contain plaintext. No compiled parameters, CLI debug dumps or credentials are included.

### Review before a future deployment

The current subscription ID, course-approved region, scope of delegated permissions, current cost estimate and approved spending limit are prerequisites. Existing project resource group names must be checked for conflicts. The student balance and any renewal date are unverified. Any existing resource with the same name must be reviewed before a deployment is accepted.

```powershell
az account show --query "{subscription:name,id:id}" -o table
az deployment sub what-if --location $env:KH_LOCATION --template-file azure/foundation.bicep --parameters location=$env:KH_LOCATION
az deployment sub what-if --location $env:KH_LOCATION --parameters azure/params/workload.example.bicepparam
```

What-if requires Azure permissions. The workload preview depends on an existing foundation. In an approved deployment, the corresponding Azure CLI operation is `az deployment sub create` with the reviewed input set. A changed parameter set needs its own review. The examples have no hard-coded account, budget or peer. The network example leaves the billable gateway and resolver disabled. Enable them only in a separately reviewed local parameter copy after budget, credentials and peer approval. Incremental mode does not delete existing resources when a flag is turned off. Disabling VPN transit, removing a firewall allowance or stopping the web app does not necessarily remove the billable service.

### Network and private deployment order

1. The three groups are rg-kh-network, rg-kh-app and rg-kh-data. The design applies Project=KnowledgeHub, Environment=Lab, Owner=InfraStudent and CaseStudy=CS2. Governance starts in review mode. Enforced deny rules for region and tags follow a compliance review of the school lab. Network, web, data and reviewer permissions use existing approved groups. The infrastructure deployment identity also needs the correct rights across the linked groups, including subnet and private DNS joins. Policy and role assignment need delegated administration.
2. On-premises traffic uses the approved VPN peer. The GNS3 WAN 192.168.42.131 is private. An enabled VPN requires a confirmed public peer in KH_VPN_PEER, the shared key in KH_VPN_KEY and an agreed IKEv2 profile. VPN gateway availability, NAT traversal and UDP 500/4500 remain school dependencies. The peer sends 10.60.0.0/16 and 10.61.0.0/16 through the tunnel. Azure returns 192.168.10.0/24 via the local network gateway. BGP is off. No default route to Azure is proposed.
3. AD DNS 192.168.10.10 forwards azurewebsites.net to the hub inbound endpoint 10.60.0.36. The separate MySQL zone is resolved inside Azure. Direct database access from the Ubuntu VLAN is excluded. Both private zones link to both VNets. The app and SCM names must resolve to private addresses from the deployment agent. The API and database HTTPS/TLS clients use the normal hostnames. Public access remains disabled. MySQL uses the Private Link networking model with no delegated MySQL subnet. If an API version rejects creation with publicNetworkAccess Disabled, the deployment stays paused until the school's supported private-only method is confirmed.
4. App Service and the database use KH_WEB_NAME and KH_DB_NAME. The private deployment agent is a separate dependency in snet-validation. No paid VM or public administration port is provisioned. The agent needs its own approved management path. The optional temporary database setup rule uses allowDbSetup=true for TCP 3306 from that subnet only. Redeploying the full, reviewed network parameter set with this flag false closes that route. The other VPN flags must keep their intended values during any NSG change.
5. The initializer from the private agent sets up the schema and the new INSERT account. A package deployment from an agent with private SCM DNS and appropriate Azure permissions uses the command below. The build service needs approved access to install the Python requirements. A successful health response alone does not confirm the DB connection.

```powershell
az webapp deploy --resource-group rg-kh-app --name $env:KH_WEB_NAME --src-path release/knowledgehub-api.zip --type zip
```

6. A managed identity or a signed-in Azure CLI account with resource-scoped monitoring read permissions supplies the Azure Monitor identity. The optional collector command uses KH_WEB_ID and KH_DB_ID from the workload outputs. It reads the last nonempty one-minute point for HTTP 5xx count and database CPU over fifteen minutes. The command `python collector/monitoring.py cloud --send` also requires the normal API URL and key. Traffic to the Azure management API requires its own approved HTTPS egress. A missing metric raises an error instead of being silently stored as zero.

## 3. Remaining verification

| Test | Expected evidence and status |
| --- | --- |
| S2S and routes | Connected state, approved peer, both directions, recorded from both sides. Pending. |
| DNS and HTTPS | From the GNS3 Ubuntu VM, KH_API_URL is the normal HTTPS endpoint. `python scripts/private_check.py` checks the expected private subnet and /health. Private SCM and database DNS are checked from the private agent. Pending. |
| API submission | A single `python collector/monitoring.py collect --metrics cpu --send` run on Ubuntu should produce a 201 log and one matching Azure MySQL row. Pending. |
| Access isolation | Public access to both services remains disabled. An unapproved source cannot use the private service. Direct Ubuntu to MySQL is denied. Pending. |
| Azure Monitor | Diagnostic records for the two services and a CPU alert history entry with approved receiver confirmation. A temporary low threshold on a dedicated test resource avoids generating heavy load. The intended threshold is restored after the exercise. Pending. |
| Cost review | Compare actual costs by project group with the approved estimate. Check for retained resources after the lab. Pending. |

A read-only reviewer can match the new observation with a query such as the following. Logs and screenshots exclude tokens, passwords, accounts and subscription identifiers.

```sql
SELECT id, hostname, metric, value, received_at
FROM knowledgehub.metrics
ORDER BY id DESC LIMIT 3;
```

The deployment sequence preserves the local history. A failed cloud rollout leaves the CS1 local collection path available. A return to a previous package uses a previously verified release from the same private agent. Changes to live resources, removal and secret rotation require the authorized lab owner.
