"""One-time schema and insert-only account provisioning from the validation subnet."""
from contextlib import closing
import argparse
import os
from pathlib import Path
import mysql.connector
from private_check import check_host


def setup(local=False):
    """Create missing tables and a NEW writer. Refuse to alter an existing account."""
    host=os.environ["KH_MYSQL_HOST"]
    if local:
        if host not in ("localhost","127.0.0.1"):
            raise ValueError("Local mode only allows the loopback interface")
    else:
        check_host(host,"mysql.database.azure.com")
    password=os.environ["KH_MYSQL_PASSWORD"]
    if len(password)<16 or password==os.environ["KH_ADMIN_PASSWORD"]:
        raise ValueError("Use a separate writer password of at least 16 characters")
    config=dict(host=host,port=int(os.environ.get("KH_MYSQL_PORT","3306")),
        user=os.environ.get("KH_ADMIN_USER","kh_admin"),password=os.environ["KH_ADMIN_PASSWORD"],
        ssl_ca=os.environ["KH_MYSQL_SSL_CA"],ssl_verify_cert=True,ssl_verify_identity=True,
        connection_timeout=6, use_pure=True)
    schema=Path(__file__).resolve().parents[1]/"azure"/"schema.sql"
    with closing(mysql.connector.connect(**config)) as db, closing(db.cursor()) as cur:
        for stmt in schema.read_text(encoding="utf-8").split(";"):
            if stmt.strip():
                cur.execute(stmt)
        cur.execute("CREATE USER 'kh_writer'@'%' IDENTIFIED BY %s REQUIRE SSL",(password,))
        cur.execute("GRANT INSERT ON knowledgehub.metrics TO 'kh_writer'@'%'")
        db.commit()
    print("PASS  Schema and new INSERT-only writer created. Credentials omitted.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local",action="store_true",help="Disposable lab database only")
    args=parser.parse_args()
    try:
        setup(args.local)
    except mysql.connector.Error as exc:
        raise SystemExit(f"MySQL initialization stopped (error {exc.errno}). Existing accounts are not overwritten.") from None
    except (OSError,KeyError,ValueError) as exc:
        raise SystemExit("Initialization stopped: "+str(exc)) from None
