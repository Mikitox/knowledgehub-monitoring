"""A disposable check run from standard input inside the image. No published ports."""
import json
import os
import secrets
import sqlite3
import subprocess
import sys
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError


def check(ok, label):
    if not ok:
        raise RuntimeError(label)
    print("PASS  " + label, flush=True)


def post(key):
    payload = {"hostname":"kh-container-test", "metric":"cpu", "value":23.75}
    req=Request("http://127.0.0.1:8000/api/v1/metrics", data=json.dumps(payload).encode(),
        headers={"Content-Type":"application/json","X-API-Key":key},method="POST")
    try:
        with urlopen(req, timeout=4) as r:
            return r.status, json.load(r)
    except HTTPError as err:
        return err.code, json.load(err)


def main():
    print("LOCAL CONTAINER  |  Python "+sys.version.split()[0]+"  |  ephemeral SQLite")
    check(os.getuid()==10001, "Non-root process UID 10001")
    check(not os.environ.get("KH_API_KEY"),"No API key baked into the image")
    key = secrets.token_urlsafe(34)
    env = dict(os.environ, KH_API_KEY=key, KH_DB_BACKEND="sqlite")
    server = subprocess.Popen(["gunicorn","--bind","0.0.0.0:8000","--workers","2","--timeout","90","wsgi:app"],
                              env=env,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,text=True)
    try:
        for i in range(50):
            try:
                with urlopen("http://127.0.0.1:8000/health",timeout=3) as r:
                    check(r.status==200 and json.load(r)=={"status":"ok"}, "Gunicorn served /health on port 8000")
                break
            except URLError:
                time.sleep(.2)
        else:
            raise RuntimeError("Container did not start")
        status, receipt = post(key)
        check(status==201 and receipt.get("received_at"), "Synthetic metric returned HTTP 201 and a UTC receipt")
        check(post(secrets.token_hex())[0]==401, "Invalid key returned HTTP 401")
        with sqlite3.connect("instance/metrics.sqlite3") as db:
            rows = db.execute("SELECT id,hostname,metric,value FROM metrics").fetchall()
        print("Stored rows:",rows)
        check(rows==[(receipt["id"],"kh-container-test","cpu",23.75)],"Exactly one committed row")
    finally:
        server.terminate()
        _,err=server.communicate(timeout=10)
        if key in err:
            raise RuntimeError("Secret detected in log")
        for line in err.splitlines():
            if 'POST /api/' in line:
                print(line)
    print("RESULT  |  Container passed local checks")


if __name__=="__main__":
    main()
