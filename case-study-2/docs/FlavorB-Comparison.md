# Flavor B — container option and recommendation

**Scope:** one small internal monitoring API; comparison and local implementation, not a second cloud deployment.

## Platform comparison

| Criterion | Azure App Service (core choice) | Azure Container Apps (alternative) |
| --- | --- | --- |
| Ease of management | Deploy the Python package to a managed Linux runtime. One plan, one app, one database. Our small team does not need to operate an image registry for the core implementation. | Deploy a container image into a workload-profile environment. Image lifecycle, registry access, ingress, revisions, secrets and environment networking introduce additional work; useful when multiple services share the environment. |
| Scalability | Choose and scale plan capacity. A Basic plan is the starting candidate, not an assurance of sufficient capacity. | Consumption replicas can scale with demand, including scale to zero when configured. Cold startup and minimum replicas must be considered for an availability-sensitive monitoring API. |
| OPEX | Dedicated plan instances are billed for allocated capacity, plus endpoints, networking, data and logs. A stopped app alone is not proof that the plan is no longer charged. | Consumption compute is usage-dependent; private endpoints incur Private Link and dedicated management charges even for Consumption. Registry, data, DNS, VPN and logs can add costs. Scale-to-zero is not a zero-cost private environment. |
| Deployment flexibility | Current source package, managed Python runtime and Git review fit the immediate API. Inbound Private Link and outbound VNet integration are separate controls and subnets. | OCI container artifact is portable between compatible environments. Needs an approved registry and a private environment; public network access must be disabled and private DNS configured. |
| Future internal applications | Suitable for a small number of conventional web APIs; shared compute means competing applications require capacity review. | Better candidate for separately packaged, independently scaled application components and future microservices, once the team has ownership of images, secrets, revisions and monitoring. |

## Cost comparison approach

No confirmed subscription, region, actual workload or approved budget is available for a binding price comparison. Do not treat a promotional free compute allowance as the full service cost.

For the approved region and planned study duration, compare:

- App Service estimate = allocated plan instances × hours × current rate + private endpoint hours/data + database + VPN/Resolver + DNS + logs.
- Container Apps estimate = measured vCPU/memory/request usage + private endpoint infrastructure/management + Private Link hours/data + registry + database + VPN/Resolver + DNS + logs.
- Common resources must be counted once and compared using the same traffic, data retention and networking requirements. Add a contingency and obtain tutor approval before deployment.

## Recommendation

Keep the managed App Service Linux plan as the initial cloud design and the MySQL Flexible Server as the managed data store. The existing private API design has fewer new components to administer. It is not necessarily cheaper for every workload; the real estimate and school provider support still require verification.

Retain the container image and Compose workflow as the tested alternative. The current Dockerfile uses a non-root identity; the isolated Compose check demonstrated loopback-only access, rejected bad requests, and persisted test SQLite rows across restart and recreation. This proves local container suitability, not the live Azure Container Apps service. If the library later needs multiple components and variable load, review Container Apps using the same private networking and cost criteria.

A future cloud container pilot must use an approved workload-profile environment, private ingress/endpoint and DNS design, verified registry access, environment-based secret handling and the managed MySQL backend. It must not move the production database into a disposable container or expose the API publicly merely to simplify deployment.

## Sources

Microsoft Learn, checked 29 December 2026:

- [App Service plans and compute billing](https://learn.microsoft.com/en-us/azure/app-service/overview-hosting-plans)
- [App Service cost management](https://learn.microsoft.com/en-us/azure/app-service/overview-manage-costs)
- [App Service private endpoints](https://learn.microsoft.com/en-us/azure/app-service/networking/private-endpoint)
- [App Service outbound VNet integration](https://learn.microsoft.com/en-us/azure/app-service/overview-vnet-integration)
- [Container Apps workload profiles](https://learn.microsoft.com/en-us/azure/container-apps/workload-profiles-overview)
- [Container Apps billing](https://learn.microsoft.com/en-us/azure/container-apps/billing)
- [Container Apps private endpoints and DNS](https://learn.microsoft.com/en-us/azure/container-apps/private-endpoints-with-dns)

The comparison of team workload and the platform recommendation are design judgments for the Knowledge Hub context.
