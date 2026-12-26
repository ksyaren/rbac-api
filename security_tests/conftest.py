"""Shared fixtures for the security tests (proposal Section 5.2).

Environment variables:
  RBAC_HOST   API base URL (default https://localhost)
  TLS_VERIFY  "1" to verify the certificate (default "0" for the self-signed one)
  JWT_SECRET  the server's secret, only used by ST2 to make a correctly signed but EXPIRED
              token (read from .env automatically when the tests run on the same machine)
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parent.parent
PASSWORD = os.getenv("SEED_PASSWORD", "Passw0rd!")
_RESULTS: list[dict] = []


def _env_file_value(key: str) -> str | None:
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.startswith(key + "="):
                return line.split("=", 1)[1].strip()
    return None


@pytest.fixture(scope="session")
def client():
    host = os.getenv("RBAC_HOST", "https://localhost")
    with httpx.Client(base_url=host, verify=os.getenv("TLS_VERIFY", "0") == "1", timeout=15) as c:
        yield c


@pytest.fixture(scope="session")
def version(client) -> str:
    return client.get("/health").json()["version"]


@pytest.fixture(scope="session")
def jwt_secret() -> str | None:
    return os.getenv("JWT_SECRET") or _env_file_value("JWT_SECRET")


@pytest.fixture(scope="session")
def login(client):
    def _login(username: str) -> dict:
        r = client.post("/auth/login", json={"username": username, "password": PASSWORD})
        assert r.status_code == 200, f"login {username}: {r.status_code} {r.text}"
        body = r.json()
        body["headers"] = {"Authorization": f"Bearer {body['access_token']}"}
        return body
    return _login


@pytest.fixture
def record(version):
    """record(test_id, name, expected, actual) -> stores the row and returns pass/fail."""
    def _record(test_id: str, name: str, expected: str, actual: int, passed: bool):
        _RESULTS.append({"version": version, "id": test_id, "test": name,
                         "expected": expected, "actual": actual, "passed": passed})
        return passed
    return _record


def pytest_sessionfinish(session, exitstatus):
    if not _RESULTS:
        return
    out = Path(os.getenv("SECURITY_RESULTS_DIR", ROOT / "results" / "security" / "manual"))
    out.mkdir(parents=True, exist_ok=True)
    version = _RESULTS[0]["version"]
    (out / f"security_{version}.json").write_text(json.dumps(_RESULTS, indent=2), encoding="utf-8")
