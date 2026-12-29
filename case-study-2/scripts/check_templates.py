"""Compile the five templates and inspect selected invariants without logging into Azure."""
import argparse
from copy import deepcopy
from ipaddress import ip_network
from itertools import combinations
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def ensure(value, msg):
    if not value:
        raise ValueError(msg)


def resources(template, suffix):
    items = template["resources"]
    for entry in items.values() if isinstance(items, dict) else items:
        if entry["type"].endswith("/"+suffix):
            yield entry
        nested = entry.get("properties", {}).get("template")
        if nested:
            yield from resources(nested, suffix)


def controls(build):
    net = build["foundation"]
    for key in ("enableResolver", "enableVpn", "allowDbSetup"):
        ensure(net["parameters"][key]["defaultValue"] is False, key+" must default to off")
    ensure(net["parameters"]["vpnKey"]["type"]=="securestring", "VPN parameter type")
    dictionary = next(resources(net,"deployments"))["properties"]["template"]["variables"]
    addresses = []
    nsg_count = 0
    for vnet in resources(net,"virtualNetworks"):
        props = vnet["properties"]
        space = ip_network(props["addressSpace"]["addressPrefixes"][0])
        addresses.append(space)
        nets = []
        for subnet in props["subnets"]:
            props = subnet["properties"]
            prefix = props["addressPrefix"]
            if prefix.startswith("[variables("):
                prefix = dictionary[prefix.split("'")[1]]
            subnet_network = ip_network(prefix)
            ensure(subnet_network.subnet_of(space), "Outside VNet")
            nets.append(subnet_network)
            if subnet["name"] == "GatewaySubnet":
                ensure("networkSecurityGroup" not in props and prefix == "10.60.0.0/27", "GatewaySubnet")
            else:
                ensure("networkSecurityGroup" in props, "Missing NSG")
                nsg_count += 1
            if subnet["name"] == "snet-private-endpoints":
                ensure(props["privateEndpointNetworkPolicies"] in ("Enabled","NetworkSecurityGroupEnabled"), "PE policy")
        ensure(all(not a.overlaps(b) for a,b in combinations(nets,2)), "Overlapping subnets")
    ensure(nsg_count==4 and len(addresses)==2, "Unexpected subnet or VNet count")
    for p in ("192.168.10.0/24","10.10.10.0/24","10.10.30.0/24","10.10.40.0/24","10.10.50.0/24"):
        addresses.append(ip_network(p))
    ensure(all(not a.overlaps(b) for a,b in combinations(addresses,2)), "Overlapping VNet or GNS3 subnet")
    ensure(len(list(resources(net,"virtualNetworkPeerings")))==2,"Missing peering")
    work=build["workload"]
    for key in ("apiKey","mysqlAdminPassword","writerPassword"):
        ensure(work["parameters"][key]["type"]=="securestring",key+" must be secure")
    site = next(resources(work,"sites"))["properties"]
    database = next(resources(work,"flexibleServers"))["properties"]
    ensure(site["httpsOnly"] and site["publicNetworkAccess"]=="Disabled","Public web access")
    ensure(database["network"]["publicNetworkAccess"]=="Disabled", "Public database access")
    ensure(len(list(resources(work,"privateEndpoints")))==2 and len(list(resources(work,"privateDnsZoneGroups")))==2,
           "Missing endpoint or DNS zone group")
    ensure(len(list(resources(build["monitoring"],"diagnosticSettings")))==2,"Missing diagnostics")
    ensure(next(resources(build["monitoring"],"metricAlerts"))["properties"]["criteria"]["allOf"][0]["metricName"]=="cpu_percent","Wrong metric")
    ensure(not build["governance"]["parameters"]["enforce"]["defaultValue"],"Policy must start in review mode")
    ensure("defaultValue" not in build["budget"]["parameters"]["monthlyLimit"],"Budget must be explicit")


def validate_network_example(params):
    settings = params["parameters"]
    for key in ("enableVpn", "enableResolver", "allowDbSetup"):
        ensure(settings[key]["value"] is False, key+" must be disabled in the network example")
    for key in ("vpnKey", "peerPublicIp"):
        ensure(settings[key]["value"] == "", key+" must not require credentials in the safe example")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bicep",default="bicep")
    args = parser.parse_args()
    helper = str(Path(args.bicep).resolve()) if Path(args.bicep).exists() else args.bicep
    print(subprocess.check_output([helper, "--version"],text=True).strip())
    build = {}
    with tempfile.TemporaryDirectory() as output:
        for name in ("foundation","governance","budget","workload","monitoring"):
            target = Path(output)/(name+".json")
            result = subprocess.run([helper, "build", str(ROOT/"azure"/(name+".bicep")), "--outfile",str(target)],
                                    text=True,capture_output=True,check=False)
            ensure(result.returncode == 0 and not result.stderr.strip(),result.stderr or "Compiler failure")
            build[name] = json.loads(target.read_text(encoding="utf-8-sig"))
            print(f"BUILD {name}.bicep   OK   (no compiler warnings)")
        params_target = Path(output)/"network-params.json"
        clean_env = dict(os.environ, KH_LOCATION="westeurope")
        for key in ("KH_VPN_KEY", "KH_VPN_PEER"):
            clean_env.pop(key, None)
        result = subprocess.run([helper, "build-params",
                                 str(ROOT/"azure"/"params"/"network.example.bicepparam"),
                                 "--outfile", str(params_target)], env=clean_env,
                                text=True, capture_output=True, check=False)
        ensure(result.returncode == 0 and not result.stderr.strip(), result.stderr or "Parameter build failure")
        params = json.loads(params_target.read_text(encoding="utf-8-sig"))
        validate_network_example(params)
        print("PASS  Network example compiles without VPN secrets; gateway and resolver remain disabled")
        for flag in ("enableVpn", "enableResolver", "allowDbSetup"):
            altered = deepcopy(params)
            altered["parameters"][flag]["value"] = True
            try:
                validate_network_example(altered)
            except ValueError:
                print("PASS  Rejected deliberately enabled example flag  |  "+flag)
            else:
                raise RuntimeError("Unsafe example accepted")
    controls(build)
    print("PASS  Non-overlapping networks, four NSGs, gateway exception and peering pair")
    print("PASS  Private endpoints, disabled public access, HTTPS and secure parameters")
    print("PASS  Two diagnostic settings, CPU rule, explicit budget and policy review mode")
    for label, change in (
        ("Public web access", lambda b:next(resources(b["workload"],"sites"))["properties"].update(publicNetworkAccess="Enabled")),
        ("Public database access", lambda b:next(resources(b["workload"],"flexibleServers"))["properties"]["network"].update(publicNetworkAccess="Enabled")),
        ("GatewaySubnet",lambda b:next(resources(b["foundation"],"virtualNetworks"))["properties"]["subnets"][0]["properties"].update(networkSecurityGroup={})),
    ):
        altered = deepcopy(build)
        change(altered)
        try:
            controls(altered)
        except ValueError as exc:
            ensure(str(exc)==label,"Unexpected failure")
            print("PASS  Rejected deliberately altered template  |  "+label)
        else:
            raise RuntimeError("Bad template was accepted")
    print("RESULT  |  Offline checks only. No Azure resource was created.")


if __name__=="__main__":
    main()
