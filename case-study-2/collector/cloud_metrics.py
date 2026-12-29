"""Read recent Azure Monitor metrics without giving the collector SQL access."""
from datetime import datetime, timedelta, timezone
import math
import os
import re
import requests

# Only these ARM resource types and metric names are requested.
SERVICES = (
    ("KH_WEB_ID", "Microsoft.Web/sites", "Http5xx", "Total", "api_http_5xx", "count"),
    ("KH_DB_ID", "Microsoft.DBforMySQL/flexibleServers", "cpu_percent", "Average", "mysql_cpu", "%"),
)


def collect_cloud(credential=None, get=requests.get):
    """Read the latest nonempty minute per service over the past 15 minutes."""
    resources = []
    for env, provider, name, aggregation, metric, unit in SERVICES:
        rid = os.environ.get(env, "").strip()
        pattern = (r"/subscriptions/[a-f0-9-]{36}/resourceGroups/[a-z0-9._()-]+/providers/"
                   + re.escape(provider) + r"/[a-z0-9-]+")
        if not re.fullmatch(pattern, rid, re.I):
            raise ValueError(f"{env} must contain a complete {provider} resource ID")
        resources.append((rid, name, aggregation, metric, unit))
    if credential is None:
        try:
            from azure.identity import DefaultAzureCredential
        except ImportError:
            raise ValueError("Cloud collection needs azure-identity") from None
        credential = DefaultAzureCredential(exclude_interactive_browser_credential=True)
    try:
        token = credential.get_token("https://management.azure.com/.default").token
    except Exception:
        raise ValueError("Azure authentication failed. Check the monitoring identity.") from None
    end = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    start = end - timedelta(minutes=15)
    records = []
    for rid, name, aggregation, metric, unit in resources:
        try:
            reply = get(
                f"https://management.azure.com{rid}/providers/Microsoft.Insights/metrics",
                headers={"Authorization": f"Bearer {token}"},
                params={"api-version": "2023-10-01", "metricnames": name, "interval": "PT1M",
                        "aggregation": aggregation, "timespan": f"{start.isoformat()}/{end.isoformat()}"},
                timeout=(4, 10), allow_redirects=False)
            if reply.status_code != 200:
                raise ValueError("Unexpected status")
            points = reply.json()["value"][0]["timeseries"][0]["data"]
            key = aggregation.lower()
            point = max((p for p in points if p.get(key) is not None), key=lambda p:p["timeStamp"])
            value = float(point[key])
            if not math.isfinite(value):
                raise ValueError("Non-finite metric")
            timestamp = datetime.fromisoformat(point["timeStamp"]).astimezone(timezone.utc).isoformat()
        except (requests.RequestException, ValueError, IndexError, KeyError, TypeError, AttributeError):
            raise ValueError(f"No usable Azure Monitor result for {name}") from None
        records.append(dict(timestamp=timestamp, hostname=rid.rsplit("/", 1)[-1],
                            metric=metric, value=value, unit=unit))
    return records
