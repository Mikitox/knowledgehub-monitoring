"""Validate the expected Azure private DNS address and the HTTPS health route."""
import ipaddress
import os
import re
import socket
import requests

PE_RANGE = ipaddress.ip_network("10.61.1.0/27")


def check_host(host, suffix):
    """Stop before a request if any DNS answer points outside the PE subnet."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*\."+re.escape(suffix),host,re.IGNORECASE):
        raise ValueError("Use the normal Azure service hostname")
    addresses = {ipaddress.ip_address(row[4][0]) for row in socket.getaddrinfo(host,None, type=socket.SOCK_STREAM)}
    if not addresses or any(ip not in PE_RANGE or int(ip)-int(PE_RANGE.network_address)<4 or
                            ip == PE_RANGE.broadcast_address for ip in addresses):
        raise ValueError("DNS returned a non-endpoint address. No service request sent.")
    return sorted(map(str,addresses))


def api_health(url):
    """Check only the API. No API credentials are required here."""
    m = re.fullmatch(r"https://([^/]+)/api/v1/metrics",url)
    if not m:
        raise ValueError("Expected the HTTPS metrics URL")
    host = m.group(1)
    ips = check_host(host,"azurewebsites.net")
    with requests.Session() as session:
        session.trust_env=False
        result=session.get("https://"+host+"/health",timeout=(4,8),allow_redirects=False)
        if result.status_code != 200 or result.json()!={"status":"ok"}:
            raise ValueError("Health endpoint did not return the expected response")
    return ips


if __name__=="__main__":
    try:
        print("PASS  Private DNS and HTTPS /health",api_health(os.environ.get("KH_API_URL","")))
        print("This check alone does not demonstrate a VPN route or database insert.")
    except (OSError,ValueError,requests.RequestException) as e:
        raise SystemExit("Private check failed: "+str(e)) from None
