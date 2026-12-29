# Knowledge Hub — hybrid network design

**Design baseline: CS2 Bicep templates, 29 December 2026. No Azure resource or S2S tunnel has been deployed or verified by this diagram.**

## High-level topology

Editable companion: [Knowledge-Hub-Hybrid-Current.drawio](Knowledge-Hub-Hybrid-Current.drawio). This is a new logical design, not an edit of the earlier private diagram. XML structure verified; visual review in diagrams.net remains recommended.

```mermaid
flowchart TB
  subgraph LIB["Library on-premises (GNS3)"]
    AD["AD / DNS<br/>192.168.10.10"]
    MON["Ubuntu monitoring<br/>192.168.10.30"]
    SW["EXOS / segmented VLANs"]
    PF["pfSense<br/>edge firewall"]
    AD --- SW
    MON --- SW
    SW --- PF
  end
  subgraph HUB["Azure hub VNet — 10.60.0.0/16"]
    GW["GatewaySubnet<br/>10.60.0.0/27<br/>VPN Gateway — optional"]
    DNS["snet-dns-in<br/>10.60.0.32/28<br/>DNS resolver — optional"]
  end
  subgraph SPOKE["Azure spoke VNet — 10.61.0.0/16"]
    subgraph PE["snet-private-endpoints — 10.61.1.0/27"]
      APIPE["API private endpoint"]
      DBPE["MySQL private endpoint"]
    end
    INT["snet-app-integration<br/>10.61.2.0/26"]
    VAL["snet-validation<br/>10.61.3.0/27<br/>approved private agent"]
  end
  subgraph PAAS["Managed PaaS — public access disabled"]
    APP["Linux App Service<br/>Flask API"]
    DB["MySQL Flexible Server<br/>knowledgehub.metrics"]
  end
  ZONES["Private DNS zones<br/>linked to both VNets"]
  MON -->|"HTTPS 443"| PF
  AD -->|"DNS 53"| PF
  PF -. "Planned IKEv2 S2S VPN" .-> GW
  GW ---|"Hub-spoke peering / gateway transit when enabled"| APIPE
  GW --- DNS
  DNS --- ZONES
  ZONES -.-> APIPE
  ZONES -.-> DBPE
  APIPE -->|"Private Link inbound"| APP
  APP -->|"Outbound VNet integration"| INT
  INT -->|"MySQL TLS 3306"| DBPE
  DBPE -->|"Private Link"| DB
  VAL -->|"Private API/SCM HTTPS"| APIPE
  VAL -. "Temporary approved schema setup only" .-> DBPE
```

The dashed connections include optional or planned dependencies. This is a logical diagram, not a capture of running resources. Inbound App Service Private Link and outbound VNet integration are intentionally shown as different paths. The portal and private deployment agent must be available before the application can be deployed.

## Subnet and control map

| VNet / subnet | Prefix | Control and reason |
| --- | --- | --- |
| Hub VNet | 10.60.0.0/16 | Central connectivity, no application workloads. |
| GatewaySubnet | 10.60.0.0/27 | Azure VPN gateway reserved subnet. The current design does not attach an NSG to this subnet. |
| snet-dns-in | 10.60.0.32/28 | `nsg-kh-resolver`; DNS from the intended AD DNS host only (TCP/UDP 53). Proposed resolver endpoint 10.60.0.36. |
| Spoke VNet | 10.61.0.0/16 | Application and data access paths isolated from the hub. |
| snet-private-endpoints | 10.61.1.0/27 | `nsg-kh-pe`; Ubuntu-to-API 443, app integration-to-MySQL 3306, approved deployment agent-to-API 443. Temporary database setup from the agent is off by default. |
| snet-app-integration | 10.61.2.0/26 | `nsg-kh-integration`; delegates to App Service, allows private MySQL 3306 and denies other private destinations according to the current template. |
| snet-validation | 10.61.3.0/27 | `nsg-kh-validation`; private agent is a dependency, not a provisioned VM. No default outbound access in the template. |

The initial school lab server subnet is assumed to be 192.168.10.0/24 based on the existing design. The address must be confirmed from actual GNS3/pfSense configuration. Other CS1 VLANs are not automatically advertised to Azure. The Bicep checks compare the VNet/subnet address ranges against the documented on-premises ranges; address overlap must be rechecked if the lab layout changes.

## Static routing and firewall decision

- The route-based IKEv2 gateway is designed with BGP disabled. Azure's local network gateway contains the proposed 192.168.10.0/24 return prefix. The on-premises peer needs routes for 10.60.0.0/16 and 10.61.0.0/16 over the tunnel; no default internet route is proposed.
- pfSense is the planned on-premises edge firewall. Azure NSGs are the subnet-level traffic controls in this budget-conscious design. They are not equivalent to a dedicated Azure Firewall appliance. If the assessment or tutor requires a dedicated central cloud firewall, obtain a justified design review and approved estimate before adding it. Do not silently deploy an expensive firewall to satisfy the diagram.
- The gateway and DNS resolver remain disabled in the default deployment example until the subscription, peer, budget and route plan are approved.
- API and database public access remain disabled. The library collector submits to the API, not directly to the database. Test blocked public and unapproved source access as well as successful private access.
- The private DNS zones for App Service and MySQL are linked to both VNets. The AD DNS forwarder should resolve the normal App Service hostname through the approved inbound resolver. An actual private DNS response and TLS handshake are required before claiming connectivity.

## Source and validation

The diagram and subnet labels follow `azure/modules/network.bicep`, `azure/modules/vpn.bicep`, `azure/modules/endpoint.bicep` and `azure/workload.bicep`. The specific role of App Service private endpoints and outbound integration is supported by [Microsoft Learn private endpoint guidance](https://learn.microsoft.com/en-us/azure/app-service/networking/private-endpoint) and [VNet integration guidance](https://learn.microsoft.com/en-us/azure/app-service/overview-vnet-integration).

The five templates compiled locally and the safety checks accepted the expected private-access configuration while rejecting deliberately altered public access. The actual school lab routes, DNS, NSG controls and provider configuration are pending; see [Validation.md](Validation.md). This diagram supplements, rather than replaces, the original school design deliverable.
