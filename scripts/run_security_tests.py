#!/usr/bin/env python3
"""Run the security tests ST1-ST8 against every version, each on a freshly reset database.

    python scripts/run_security_tests.py --host https://localhost
    python scripts/run_security_tests.py --host https://<vm-dns> --remote azureuser@<vm-ip> --label azure

ST2 needs the server's JWT_SECRET to build an expired token: it is read from .env, or pass
--jwt-secret / set JWT_SECRET when the tests run on the laptop and the server is on Azure.
Output: results/security/<label>/security_<V>.json and pytest JUnit XML reports.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from run_load_tests import server_cmd  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--host", required=True)
    p.add_argument("--remote")
    p.add_argument("--remote-dir", default="~/rbac-api")
    p.add_argument("--ssh-opts", default="")
    p.add_argument("--label", default="azure")
    p.add_argument("--versions", nargs="+", default=["V0", "V1", "V2", "V3"])
    p.add_argument("--jwt-secret", default=os.getenv("JWT_SECRET"))
    p.add_argument("--tls-verify", action="store_true")
    args = p.parse_args()

    out = ROOT / "results" / "security" / args.label
    out.mkdir(parents=True, exist_ok=True)
    failed = []
    for version in args.versions:
        print(f"\n=== security tests on {version} ===", flush=True)
        if subprocess.run(server_cmd(args, "prepare", "--version", version), stdout=subprocess.DEVNULL).returncode:
            sys.exit(f"prepare {version} failed")
        env = dict(os.environ, RBAC_HOST=args.host, SECURITY_RESULTS_DIR=str(out),
                   TLS_VERIFY="1" if args.tls_verify else "0")
        if args.jwt_secret:
            env["JWT_SECRET"] = args.jwt_secret
        res = subprocess.run([sys.executable, "-m", "pytest", str(ROOT / "security_tests"), "-q", "-p", "no:cacheprovider",
                              f"--junitxml={out / f'junit_{version}.xml'}"], env=env, cwd=ROOT)
        if res.returncode:
            failed.append(version)
    # leave the server clean
    subprocess.run(server_cmd(args, "reset"), stdout=subprocess.DEVNULL)
    print(f"\nResults in {out}. Versions with failed tests: {failed or 'none'}")
    print(f"Next: python analysis/analyze.py --label {args.label}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
