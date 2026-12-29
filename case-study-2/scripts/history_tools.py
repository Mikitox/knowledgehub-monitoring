"""Read-only CS2 history reports and non-overwriting SQLite backup/recovery copies."""
import argparse
from contextlib import closing
from datetime import datetime, timezone, timedelta
from html import escape
from math import isfinite
from pathlib import Path
import sqlite3

METRICS = ("cpu", "memory", "disk")
COLUMNS = {"id", "timestamp", "hostname", "metric", "value", "unit"}


def readonly(path):
    path = Path(path).resolve(strict=True)
    if not path.is_file():
        raise ValueError("Source must be a regular SQLite file")
    return sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=5)


def verify_schema(db):
    columns = {row[1] for row in db.execute("PRAGMA table_info(measurements)")}
    if not COLUMNS.issubset(columns):
        raise ValueError("Source is not a Knowledge Hub collector history database")


def backup(source, target):
    """Snapshot a history DB, then verify the copy. Never replace an existing file."""
    target = Path(target)
    if target.suffix.lower() not in (".db", ".sqlite3"):
        raise ValueError("Backup destination must end in .db or .sqlite3")
    with closing(readonly(source)) as src:
        verify_schema(src)
        # Exclusive creation also rejects an existing symlink.
        with target.open("xb"):
            pass
        try:
            with closing(sqlite3.connect(target)) as dst:
                src.backup(dst, pages=128)
                if dst.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                    raise RuntimeError("Backup integrity check failed")
                verify_schema(dst)
                count = dst.execute("SELECT COUNT(*) FROM measurements").fetchone()[0]
            return count
        except BaseException:
            target.unlink(missing_ok=True)
            raise


def read_history(source):
    """Return at most 50 recent records per supported percentage metric."""
    with closing(readonly(source)) as db:
        verify_schema(db)
        rows = []
        for metric in METRICS:
            rows.extend(db.execute(
                "SELECT timestamp, hostname, metric, value, unit FROM measurements "
                "WHERE metric=? AND unit='%' ORDER BY id DESC LIMIT 50", (metric,)
            ).fetchall())
        return rows


def demo_rows():
    """Deterministic, fictional demo data; never presented as actual monitoring."""
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return [((start + timedelta(minutes=i)).isoformat(), "demo-host", metric, value, "%")
            for metric, values in zip(METRICS, ([18, 30, 21, 44], [54, 56, 55, 58], [36, 36, 37, 37]))
            for i, value in reversed(list(enumerate(values)))]


def render_dashboard(rows, simulated):
    """Escape all host/time labels; generate a standalone static HTML report."""
    cards = []
    for metric in METRICS:
        valid = [(timestamp, host, float(value)) for timestamp, host, name, value, unit in rows
                 if name == metric and unit == "%" and isinstance(value, (int, float))
                 and isfinite(value) and 0 <= value <= 100]
        if not valid:
            cards.append(f"<section><h2>{metric.title()}</h2><p>No valid readings</p></section>")
            continue
        stamp, host, value = valid[0]
        bars = "".join(
            f'<li><span>{escape(str(t))} · {escape(str(h))}</span>'
            f'<meter min="0" max="100" value="{v:.2f}">{v:.1f}%</meter><b>{v:.1f}%</b></li>'
            for t, h, v in valid[:10]
        )
        cards.append(f"<section><h2>{metric.title()}</h2><strong>{value:.1f}%</strong>"
                     f"<p>Latest displayed: {escape(str(host))} · {escape(str(stamp))}</p>"
                     f"<ul>{bars}</ul></section>")
    label = "SYNTHETIC DEMO — not real monitoring evidence" if simulated else (
        "LOCAL HISTORY — private snapshot, not live Azure monitoring")
    return """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Knowledge Hub | Monitoring snapshot</title>
<style>
*{box-sizing:border-box}body{font-family:system-ui,sans-serif;background:#f1f5f9;color:#152239;margin:0;padding:32px}
main{max-width:1100px;margin:auto}h1{font-size:clamp(24px,4vw,36px);margin-bottom:8px}p{color:#475569}
aside{background:#e0eafa;border-radius:8px;padding:12px;margin:20px 0;font-weight:600}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:16px}
section{background:white;border:1px solid #d6e0ea;border-radius:12px;padding:20px}
h2{font-size:18px;margin:0 0 12px}strong{font-size:34px;color:#0b6580}
ul{list-style:none;padding:0}li{display:grid;grid-template-columns:1fr auto;gap:4px 10px;margin:12px 0}
li span{grid-column:1/-1;font-size:12px;overflow-wrap:anywhere}meter{width:100%;height:18px}
</style><main><h1>Knowledge Hub — monitoring snapshot</h1>
<p>Recent collector readings by metric. Newest inserted record first; up to ten displayed per metric.</p>
<aside>""" + label + "</aside><div class=\"grid\">" + "".join(cards) + "</div></main></html>"


def dashboard(target, source=None):
    target = Path(target)
    if target.suffix.lower() != ".html":
        raise ValueError("Dashboard destination must end in .html")
    html = render_dashboard(demo_rows() if source is None else read_history(source), source is None)
    with target.open("x", encoding="utf-8") as output:
        output.write(html)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    copy = commands.add_parser("backup", help="Snapshot or restore to a NEW database file")
    copy.add_argument("source", type=Path)
    copy.add_argument("target", type=Path)
    view = commands.add_parser("dashboard", help="Generate local HTML (synthetic demo by default)")
    view.add_argument("target", type=Path)
    view.add_argument("--source", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "backup":
            print(f"PASS  SQLite copy integrity verified; {backup(args.source, args.target)} measurement rows")
        else:
            dashboard(args.target, args.source)
            print("PASS  New local dashboard generated")
    except (OSError, sqlite3.Error, ValueError, RuntimeError) as error:
        parser.exit(1, f"History operation stopped: {type(error).__name__}\n")


if __name__ == "__main__":
    main()
