#!/usr/bin/env python3
"""Run the whole load-test plan from the laptop (proposal Section 5.3).

For every run: reset the database + restart the API as the wanted version, collect docker
stats on the server, run Locust headless for warm-up + measured time, save everything.
The order is interleaved (run 1 of every version/user level, then run 2, ...) so slow
drift on the VM (other tenants, caches) is spread over all versions instead of one.

Full plan on Azure (V0-V3 x 10/50/100 users x 3 runs, 3 min + 30 s warm-up, ~2.3 hours):
    python scripts/run_load_tests.py --host https://<vm-dns-name> --remote azureuser@<vm-ip> --label azure

Local pilot (implementation notes 2: 10 and 50 users, 1 minute, V0-V3):
    python scripts/run_load_tests.py --pilot --host https://localhost

Output: results/load/<label>/<V>_u<users>_r<run>.csv  (+ .meta.json, .stats.jsonl)
Then:   python analysis/analyze.py --label <label>
"""
import argparse
import json
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def server_cmd(args: argparse.Namespace, *ctl_args: str) -> list[str]:
    """Command that runs scripts/rbacctl.py on the server (local or over SSH)."""
    if args.remote:
        remote = f"cd {args.remote_dir} && python3 scripts/rbacctl.py {shlex.join(ctl_args)}"
        return ["ssh", *shlex.split(args.ssh_opts), args.remote, remote]
    return [sys.executable, str(ROOT / "scripts" / "rbacctl.py"), *ctl_args]


def prepare(args, version: str) -> None:
    res = subprocess.run(server_cmd(args, "prepare", "--version", version), text=True,
                         stdout=subprocess.PIPE)
    if res.returncode != 0:
        sys.exit(f"prepare {version} failed")
    health = json.loads(res.stdout.strip().splitlines()[-1])
    if health.get("version") != version:
        sys.exit(f"server reports {health}, expected {version}")


def check_host(args, version: str) -> None:
    import requests
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    for _ in range(30):
        try:
            h = requests.get(args.host.rstrip("/") + "/health", verify=args.tls_verify, timeout=5).json()
            if h.get("version") == version:
                return
        except Exception:  # noqa: BLE001
            pass
        time.sleep(1)
    sys.exit(f"{args.host}/health does not report {version}")


def run_one(args, version: str, users: int, run: int, out_dir: Path) -> None:
    stem = out_dir / f"{version}_u{users}_r{run}"
    if stem.with_suffix(".csv").exists() and not args.overwrite:
        print(f"skip {stem.name} (exists; use --overwrite)")
        return
    print(f"\n=== {version}  {users} users  run {run}  ({time.strftime('%H:%M:%S')}) ===", flush=True)
    prepare(args, version)
    check_host(args, version)
    total = args.warmup + args.duration

    stats_file = open(stem.with_suffix(".stats.jsonl"), "w", encoding="utf-8")
    stats = subprocess.Popen(server_cmd(args, "stats", "--duration", str(total + 5), "--interval", "2"),
                             stdout=stats_file, stderr=subprocess.DEVNULL, text=True)
    env = dict(os.environ,
               RESULTS_FILE=str(stem.with_suffix(".csv")),
               EXPECTED_VERSION=version,
               WARMUP_S=str(args.warmup),
               DURATION_S=str(args.duration),
               RUN_INDEX=str(run),
               WAIT_MIN=str(args.wait_min),
               WAIT_MAX=str(args.wait_max),
               TLS_VERIFY="1" if args.tls_verify else "0")
    spawn_rate = max(1.0, users / args.spawn_seconds)
    cmd = [sys.executable, "-m", "locust", "-f", str(ROOT / "loadtest" / "locustfile.py"),
           "--headless", "-u", str(users), "-r", f"{spawn_rate:g}", "--run-time", f"{total}s",
           "--host", args.host, "--only-summary", "--stop-timeout", "5", "--loglevel", "WARNING"]
    res = subprocess.run(cmd, env=env, cwd=ROOT)
    stats.wait(timeout=60)
    stats_file.close()
    if res.returncode not in (0, 1):     # 1 = some requests failed; kept and reported in the analysis
        sys.exit(f"locust exited with {res.returncode}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--host", required=True, help="API base URL, e.g. https://localhost or https://<vm-dns>")
    p.add_argument("--remote", help="user@host of the VM; server commands run there over SSH")
    p.add_argument("--remote-dir", default="~/rbac-api", help="project folder on the VM")
    p.add_argument("--ssh-opts", default="", help='extra ssh options, e.g. "-i ~/.ssh/azure.pem"')
    p.add_argument("--label", default="azure", help="results go to results/load/<label>")
    p.add_argument("--versions", nargs="+", default=["V0", "V1", "V2", "V3"])
    p.add_argument("--users", nargs="+", type=int, default=[10, 50, 100])
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--duration", type=int, default=180, help="measured seconds (default 180 = 3 min)")
    p.add_argument("--warmup", type=int, default=30, help="warm-up seconds, not counted (default 30)")
    p.add_argument("--spawn-seconds", type=float, default=10, help="start all users within N seconds")
    p.add_argument("--wait-min", type=float, default=0.5)
    p.add_argument("--wait-max", type=float, default=1.5)
    p.add_argument("--tls-verify", action="store_true", help="verify the TLS certificate (real certificate)")
    p.add_argument("--pilot", action="store_true",
                   help="pilot preset: 10 and 50 users, 1 run, 60 s + 15 s warm-up, label 'pilot'")
    p.add_argument("--overwrite", action="store_true")
    args = p.parse_args()

    if args.pilot:
        args.users, args.runs, args.duration, args.warmup = [10, 50], 1, 60, 15
        if args.label == "azure":
            args.label = "pilot"

    out_dir = ROOT / "results" / "load" / args.label
    out_dir.mkdir(parents=True, exist_ok=True)
    plan = [(v, u, r) for r in range(1, args.runs + 1) for v in args.versions for u in args.users]
    minutes = len(plan) * (args.warmup + args.duration + 20) / 60
    print(f"{len(plan)} runs, about {minutes:.0f} minutes. Results: {out_dir}")
    (out_dir / "plan.json").write_text(json.dumps(vars(args), indent=2, default=str), encoding="utf-8")
    for version, users, run in plan:
        run_one(args, version, users, run, out_dir)
    print(f"\nDone. Next: python analysis/analyze.py --label {args.label}")


if __name__ == "__main__":
    main()
