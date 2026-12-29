"""One local validation entry point; no Azure credentials, deployments or Docker by default."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def validate(bicep=None, integration=False):
    commands = [
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
        [sys.executable, "scripts/package_check.py"],
    ]
    if integration:
        commands.append([sys.executable, "scripts/local_check.py"])
    if bicep:
        commands.append([sys.executable, "scripts/check_templates.py", "--bicep", bicep])
    for command in commands:
        print("CHECK  " + " ".join(command[1:]), flush=True)
        result = subprocess.run(command, cwd=ROOT, timeout=180, check=False)
        if result.returncode:
            print("STOP  Validation failed; subsequent checks were not run", flush=True)
            return result.returncode
    print("PASS  All selected offline checks completed")
    if not bicep:
        print("SKIP  Bicep compilation (supply --bicep <CLI path>)")
    if not integration:
        print("SKIP  Loopback collector integration (supply --integration)")
    print("SKIP  Docker, MySQL server, school tunnel and live Azure checks")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bicep", help="Path to an already installed Bicep CLI")
    parser.add_argument("--integration", action="store_true", help="Run disposable loopback SQLite integration")
    args = parser.parse_args()
    raise SystemExit(validate(args.bicep, args.integration))
