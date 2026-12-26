#!/usr/bin/env python3
"""Revocation delay test (proposal Section 5.4, security test ST8).

For each version and run:
  0. reset the database and restart the API as that version (fresh state)
  1. an Editor logs in and gets a token (default lifetime 15 minutes)
  2. at time t0 an Admin changes this user's role to Viewer
  3. with the OLD token, the script sends an update request for one of the user's own
     documents every second
  4. the time of the first denied response (401 or 403) is recorded
     revocation delay = that time - t0
It also counts how many requests were still ALLOWED after the role change.

    python revocation/revocation_delay.py --host https://localhost                      (local)
    python revocation/revocation_delay.py --host https://<vm-dns> --remote azureuser@<vm-ip>   (Azure)

V2 takes up to 15 minutes per run (until the token expires), so V1+V2+V3 x 3 runs is about
50 minutes. Output: results/revocation/<label>/revocation_results.csv (+ per-request log).
"""
import argparse
import csv
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from run_load_tests import server_cmd  # noqa: E402

SEED_PASSWORD = "Passw0rd!"
EDITOR = "editor50"       # user id 60
ADMIN = "admin01"
N_WRITERS = 60


def iso(t: float) -> str:
    return datetime.fromtimestamp(t, timezone.utc).isoformat(timespec="milliseconds")


def login(client: httpx.Client, username: str, password: str) -> dict:
    r = client.post("/auth/login", json={"username": username, "password": password})
    r.raise_for_status()
    return r.json()


def prepare(args, version: str) -> None:
    res = subprocess.run(server_cmd(args, "prepare", "--version", version), text=True, stdout=subprocess.PIPE)
    if res.returncode != 0:
        sys.exit(f"prepare {version} failed")


def one_run(args, version: str, run: int, log_writer) -> dict:
    prepare(args, version)
    with httpx.Client(base_url=args.host, verify=args.tls_verify, timeout=10) as client:
        for _ in range(30):
            try:
                if client.get("/health").json().get("version") == version:
                    break
            except httpx.HTTPError:
                pass
            time.sleep(1)
        else:
            sys.exit(f"API does not report {version}")

        editor = login(client, EDITOR, args.password)
        admin = login(client, ADMIN, args.password)
        t_login = time.time()
        old = {"Authorization": f"Bearer {editor['access_token']}"}
        adm = {"Authorization": f"Bearer {admin['access_token']}"}
        doc_id = editor["user_id"]               # first seed document owned by this editor
        assert doc_id <= N_WRITERS

        pre = client.put(f"/documents/{doc_id}", json={"title": "before role change"}, headers=old)
        if pre.status_code != 200:
            sys.exit(f"pre-check failed: editor could not update own document ({pre.status_code})")

        t0 = time.time()
        r = client.patch(f"/users/{editor['user_id']}/role", json={"role": "viewer"}, headers=adm)
        r.raise_for_status()

        allowed_after = 0
        first_denied = None
        status = None
        i = 0
        deadline = t0 + args.timeout
        while time.time() < deadline:
            t_send = time.time()
            resp = client.put(f"/documents/{doc_id}", json={"title": f"after role change {i}"}, headers=old)
            t_recv = time.time()
            log_writer.writerow([version, run, i, f"{t_send - t0:.3f}", f"{t_recv - t0:.3f}", resp.status_code])
            if resp.status_code in (401, 403):
                first_denied, status = t_recv, resp.status_code
                break
            if resp.status_code == 200:
                allowed_after += 1
            i += 1
            time.sleep(max(0.0, t0 + i * args.interval - time.time()))

    result = {
        "version": version,
        "run": run,
        "token_lifetime_s": editor.get("expires_in"),
        "login_utc": iso(t_login),
        "t0_utc": iso(t0),
        "denied_utc": iso(first_denied) if first_denied else "",
        "denied_status": status or "",
        "revocation_delay_s": round(first_denied - t0, 3) if first_denied else "",
        "allowed_requests_after_change": allowed_after,
        "timed_out": first_denied is None,
    }
    print(json.dumps(result), flush=True)
    return result


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--host", required=True)
    p.add_argument("--remote", help="user@host of the VM (server commands run over SSH)")
    p.add_argument("--remote-dir", default="~/rbac-api")
    p.add_argument("--ssh-opts", default="")
    p.add_argument("--label", default="azure")
    p.add_argument("--versions", nargs="+", default=["V1", "V2", "V3"])
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--interval", type=float, default=1.0, help="seconds between requests (default 1)")
    p.add_argument("--timeout", type=float, default=16 * 60, help="give up after N seconds (default 16 min)")
    p.add_argument("--password", default=SEED_PASSWORD)
    p.add_argument("--tls-verify", action="store_true")
    args = p.parse_args()
    if not args.tls_verify:
        import warnings
        warnings.filterwarnings("ignore")

    out_dir = ROOT / "results" / "revocation" / args.label
    out_dir.mkdir(parents=True, exist_ok=True)
    results_path = out_dir / "revocation_results.csv"
    fields = ["version", "run", "token_lifetime_s", "login_utc", "t0_utc", "denied_utc", "denied_status",
              "revocation_delay_s", "allowed_requests_after_change", "timed_out"]
    new_file = not results_path.exists()
    with open(results_path, "a", newline="", encoding="utf-8") as rf, \
         open(out_dir / "revocation_requests.csv", "a", newline="", encoding="utf-8") as lf:
        rw = csv.DictWriter(rf, fieldnames=fields)
        lw = csv.writer(lf)
        if new_file:
            rw.writeheader()
            lw.writerow(["version", "run", "request", "sent_s_after_t0", "received_s_after_t0", "status"])
        for run in range(1, args.runs + 1):
            for version in args.versions:
                print(f"=== {version} run {run} ({time.strftime('%H:%M:%S')}) ===", flush=True)
                rw.writerow(one_run(args, version, run, lw))
                rf.flush()
                lf.flush()
    print(f"Saved {results_path}")


if __name__ == "__main__":
    main()
