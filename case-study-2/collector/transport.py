"""Submit existing collector measurements to the Case Study 2 API."""

import os
from urllib.parse import urlsplit

import requests


class UploadError(RuntimeError):
    """The collector could not submit all locally stored measurements."""


def send_measurements(measurements):
    """Upload each metric once and return the number accepted."""
    url = os.environ.get("KH_API_URL", "")
    key = os.environ.get("KH_API_KEY", "")
    try:
        parts = urlsplit(url)
        remote_https = parts.scheme == "https"
        local_http = parts.scheme == "http" and parts.hostname in ("127.0.0.1", "::1", "localhost")
        valid_endpoint = (
            (remote_https or local_http)
            and parts.hostname
            and not (parts.username or parts.password or parts.query or parts.fragment)
            and parts.path == "/api/v1/metrics"
        )
    except ValueError:
        valid_endpoint = False
    if not valid_endpoint or not key.strip():
        raise UploadError("Set KH_API_URL to the metrics endpoint and set KH_API_KEY")

    sent = 0
    with requests.Session() as session:
        # Private service traffic must not inherit a system HTTP proxy or netrc.
        session.trust_env = False
        for record in measurements:
            payload = {field: record[field] for field in ("hostname", "metric", "value")}
            try:
                reply = session.post(
                    url,
                    json=payload,
                    headers={"X-API-Key": key},
                    timeout=(4, 10),
                    allow_redirects=False,
                )
            except requests.RequestException:
                raise UploadError(f"Network request failed after {sent} accepted") from None
            if reply.status_code != 201:
                raise UploadError(f"HTTP {reply.status_code} after {sent} accepted")
            sent += 1
    return sent
