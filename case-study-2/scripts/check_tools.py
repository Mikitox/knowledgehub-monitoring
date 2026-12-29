"""Offline regression checks for private DNS validation. No real DNS calls."""
from unittest.mock import patch
from private_check import api_health, check_host


def fake_dns(ip):
    return [(None,None,None,None,(ip,0))]


def main():
    url="https://kh-lab.azurewebsites.net/api/v1/metrics"
    with patch("private_check.socket.getaddrinfo") as resolver, patch("private_check.requests.Session") as sessions:
        get = sessions.return_value.__enter__.return_value.get
        get.return_value.status_code=200
        get.return_value.json.return_value={"status":"ok"}
        resolver.return_value=fake_dns("10.61.1.9")
        assert api_health(url)==["10.61.1.9"]
        assert not get.call_args.kwargs["allow_redirects"]
        print("PASS  Simulated private DNS and HTTPS status 200")
        get.return_value.status_code=302
        try: api_health(url)
        except ValueError: print("PASS  Redirect rejected")
        else: raise RuntimeError("Accepted redirect")
        get.reset_mock()
        for address in ("203.0.113.53","10.61.2.7","10.61.1.3","10.61.1.31"):
            resolver.return_value=fake_dns(address)
            try: api_health(url)
            except ValueError: print("PASS  Rejected address",address,"before HTTP")
            else: raise RuntimeError("Invalid address accepted")
        get.assert_not_called()
        resolver.return_value=fake_dns("10.61.1.14")
        assert check_host("db-test.mysql.database.azure.com","mysql.database.azure.com")==["10.61.1.14"]
        print("PASS  Simulated MySQL private endpoint accepted")
        resolver.return_value+=fake_dns("192.0.2.17")
        try: check_host("db-test.mysql.database.azure.com","mysql.database.azure.com")
        except ValueError: print("PASS  Mixed public and private answers rejected")
        else: raise RuntimeError("Mixed addresses accepted")


if __name__=="__main__":
    main()
