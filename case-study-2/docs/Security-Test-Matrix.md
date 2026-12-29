# Knowledge Hub — security acceptance matrix

**29 December 2026.** The offline results below are code/template evidence only. Use only approved lab sources, normal service hostnames and synthetic measurements. Do not expose private resources to make tests pass.

| ID | Source and destination | Expected | Current evidence |
| --- | --- | --- | --- |
| S01 | Approved AD DNS server → Azure inbound resolver | TCP/UDP 53 only; resolve normal API name to private PE address | Design/compiled template; live pending |
| S02 | Approved Ubuntu monitor → private API | HTTPS TCP 443, valid certificate, authenticated POST → 201 | Local API and template tests; live pending |
| S03 | Ubuntu monitor → MySQL private endpoint | TCP 3306 denied | Template intent; test actual effective routes/NSG/firewall |
| S04 | Staff/Public/DMZ source → private API | Denied unless explicitly approved and configured | Design; live negative test pending |
| S05 | API App Service integration subnet → MySQL | TLS TCP 3306; verified hostname; INSERT succeeds | Earlier local MySQL TLS test; cloud pending |
| S06 | API's runtime writer → SELECT/DDL | Denied | Earlier local writer denied SELECT; verify cloud grants |
| S07 | External source → normal API and MySQL hostnames | Public access unavailable | Compiled public access disabled check; live negative test pending |
| S08 | Approved private deployment agent → SCM/app | DNS and HTTPS only; correct authorized role | Design; live pending |
| S09 | Private agent → MySQL TCP 3306 | Denied by default; temporary approved setup path only | Offline flag guard; live test before/during/after setup pending |
| S10 | Valid endpoint but wrong/missing API key | HTTP 401; no insert | Local tests passed |
| S11 | Invalid JSON, unsupported content type, excessive body | HTTP 400/415/413; no insert | Local tests passed |
| S12 | Storage unavailable | HTTP 503; no internal details, local sample retained | Simulated local integration passed |
| S13 | API redirect or failed connection | Collector refuses redirect/stops; no automatic replay | Mocked collector tests; uncertain commit not resolved |
| S14 | Backups and dashboard | Existing destination not overwritten, invalid history rejected, labels escaped | Synthetic local tests passed; no actual privacy audit |

The on-premises routes and IPs remain provisional; confirm live values before applying test rules. The two private endpoints share an NSG subnet. Source/port allowances apply to that subnet, not individually to endpoint IPs; verify endpoint-specific effective behavior, not only the rule name. If precise destination isolation is required, review dedicated endpoint subnets or individually verified destination addresses and retest. No blanket network security claim is made from the compiled template.

Record date, source role, destination role, expected/actual response, test command, revision and evidence location for each result. Redact private identifiers, keys and actual hostnames from any public artifact.
