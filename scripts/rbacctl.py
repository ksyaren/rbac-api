#!/usr/bin/env python3
"""Control the server side (run it on the machine where docker compose runs: laptop or Azure VM).
Works on Windows, macOS and Linux (only needs Python 3.9+ and Docker).

    python scripts/rbacctl.py prepare --version V1   # reset DB + start API as V1 (before every test run)
    python scripts/rbacctl.py reset                  # reset DB to the seed data, restart API (same version)
    python scripts/rbacctl.py set-version V3         # switch version (writes RBAC_VERSION to .env, restarts API)
    python scripts/rbacctl.py health                 # print the running version
    python scripts/rbacctl.py stats --duration 210   # docker stats as JSON lines (CPU / memory)
    python scripts/rbacctl.py audit --tail 20        # show the audit log (FR6)

Restarting the API also clears its memory (the V3 token-version table), so every run
starts from the same state. nginx is restarted too, so it picks up the new container.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT / ".env"
VERSIONS = ("V0", "V1", "V2", "V3")
SEED_SQL = "/docker-entrypoint-initdb.d/02_seed.sql"


def log(msg: str) -> None:
    print(f"[rbacctl] {msg}", file=sys.stderr, flush=True)


def compose(*args: str, capture: bool = False, check: bool = True) -> subprocess.CompletedProcess:
    cmd = ["docker", "compose", *args]
    return subprocess.run(cmd, cwd=ROOT, check=check, text=True,
                          stdout=subprocess.PIPE if capture else None,
                          stderr=subprocess.PIPE if capture else None)


def write_version(version: str) -> None:
    if not ENV_FILE.exists():
        sys.exit("no .env file: copy .env.example to .env first")
    text = ENV_FILE.read_text(encoding="utf-8")
    if re.search(r"^RBAC_VERSION=.*$", text, flags=re.M):
        text = re.sub(r"^RBAC_VERSION=.*$", f"RBAC_VERSION={version}", text, flags=re.M)
    else:
        text = text.rstrip("\n") + f"\nRBAC_VERSION={version}\n"
    ENV_FILE.write_text(text, encoding="utf-8", newline="\n")


def api_health() -> dict | None:
    probe = ("import urllib.request,sys;"
             "sys.stdout.write(urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=2).read().decode())")
    res = compose("exec", "-T", "api", "python", "-c", probe, capture=True, check=False)
    if res.returncode != 0:
        return None
    try:
        return json.loads(res.stdout)
    except json.JSONDecodeError:
        return None


def wait_api(timeout: float = 90) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        h = api_health()
        if h and h.get("status") == "ok":
            return h
        time.sleep(1)
    sys.exit("API did not become healthy in time (see: docker compose logs api)")


def seed_database() -> None:
    log("resetting database to the seed data (100 users, 10,000 documents)")
    compose("exec", "-T", "db", "sh", "-c",
            f'psql -v ON_ERROR_STOP=1 -q -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f {SEED_SQL} > /dev/null')


def restart_api() -> dict:
    compose("up", "-d", "--force-recreate", "--no-deps", "api")
    health = wait_api()
    compose("restart", "nginx")
    time.sleep(2)
    return health


def cmd_prepare(version: str | None) -> None:
    if version:
        write_version(version)
    compose("up", "-d", "db")
    compose("stop", "api")            # no open transactions while the tables are reset
    seed_database()
    health = restart_api()
    if version and health.get("version") != version:
        sys.exit(f"API reports {health.get('version')}, expected {version}")
    log(f"ready: {health}")
    print(json.dumps(health))


def cmd_stats(duration: float, interval: float) -> None:
    end = time.time() + duration
    while time.time() < end:
        t = time.time()
        res = subprocess.run(["docker", "stats", "--no-stream", "--format", "{{json .}}"],
                             cwd=ROOT, text=True, capture_output=True)
        for line in res.stdout.splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            row["ts"] = t
            print(json.dumps(row), flush=True)
        time.sleep(max(0.0, interval - (time.time() - t)))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("prepare", help="reset DB and (re)start the API, optionally as another version")
    sp.add_argument("--version", choices=VERSIONS)
    sub.add_parser("reset", help="reset DB to the seed data and restart the API")
    sv = sub.add_parser("set-version", help="switch the API version")
    sv.add_argument("version", choices=VERSIONS)
    sub.add_parser("health", help="print the running API version")
    st = sub.add_parser("stats", help="print docker stats as JSON lines")
    st.add_argument("--duration", type=float, default=210)
    st.add_argument("--interval", type=float, default=2)
    au = sub.add_parser("audit", help="print the audit log of denied requests")
    au.add_argument("--tail", type=int, default=0, help="only the last N lines")
    au.add_argument("--clear", action="store_true", help="empty the audit log")
    a = p.parse_args()

    if a.cmd == "prepare":
        cmd_prepare(a.version)
    elif a.cmd == "reset":
        cmd_prepare(None)
    elif a.cmd == "set-version":
        write_version(a.version)
        h = restart_api()
        log(f"ready: {h}")
        print(json.dumps(h))
    elif a.cmd == "health":
        print(json.dumps(api_health()))
    elif a.cmd == "stats":
        cmd_stats(a.duration, a.interval)
    elif a.cmd == "audit":
        if a.clear:
            compose("exec", "-T", "api", "sh", "-c", ": > /app/logs/audit.log")
            log("audit log cleared")
        else:
            tail = f"tail -n {a.tail}" if a.tail else "cat"
            compose("exec", "-T", "api", "sh", "-c", f"{tail} /app/logs/audit.log")


if __name__ == "__main__":
    main()
