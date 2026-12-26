"""Locust load test (proposal Section 5.3, implementation notes 1 and 3).

* Three user classes. Each simulated user logs in with its OWN seed account and sends only
  requests its role is allowed to make, so every version does the same work and fast 403
  answers cannot make V1-V3 look faster than V0.
    ViewerUser (weight 4): list + read                       -> 100 % read
    EditorUser (weight 5), AdminUser (weight 1):             -> 50 % read, 33 % create/update, 17 % delete
  With 40 % viewers and 60 % writers the overall mix is 70 % read, 20 % create/update
  (10 % + 10 %), 10 % delete, as planned. Writers update/delete only their own documents.
* Every request is written to a CSV file (RESULTS_FILE) with the end-to-end time measured by
  Locust AND the server-side time from the X-Process-Time-Ms header.
* Usually started by scripts/run_load_tests.py, which also handles warm-up, DB reset and naming.

Environment variables:
  RESULTS_FILE      per-request CSV to write (default results/load/manual/requests.csv)
  SEED_PASSWORD     password of the seed accounts (default Passw0rd!)
  WAIT_MIN/WAIT_MAX think time between tasks in seconds (default 0.5 / 1.5)
  TLS_VERIFY        "0" for a self-signed certificate (default), "1" for a real one
  EXPECTED_VERSION  stop at once if the API runs another version
"""
import csv
import itertools
import json
import os
import random
import time
from pathlib import Path

import urllib3
from locust import HttpUser, between, events, task

SEED_PASSWORD = os.getenv("SEED_PASSWORD", "Passw0rd!")
WAIT_MIN = float(os.getenv("WAIT_MIN", "0.5"))
WAIT_MAX = float(os.getenv("WAIT_MAX", "1.5"))
TLS_VERIFY = os.getenv("TLS_VERIFY", "0") == "1"
EXPECTED_VERSION = os.getenv("EXPECTED_VERSION", "")
RESULTS_FILE = Path(os.getenv("RESULTS_FILE", "results/load/manual/requests.csv"))

# Must match scripts/generate_seed.py
N_DOCUMENTS = 10_000
N_WRITERS = 60            # users 1-60 (admins + editors) own the seed documents
N_ACCOUNTS = {"admin": 10, "editor": 50, "viewer": 40}

if not TLS_VERIFY:
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

DELETED_IDS: set[int] = set()     # seed documents deleted during this run (single Locust process)

# ------------------------------------------------------------------ per-request recording

_csv_file = None
_csv_writer = None
_test_start = None


@events.test_start.add_listener
def on_test_start(environment, **_):
    global _csv_file, _csv_writer, _test_start
    RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    _csv_file = open(RESULTS_FILE, "w", newline="", encoding="utf-8")
    _csv_writer = csv.writer(_csv_file)
    _csv_writer.writerow(["ts", "user_class", "name", "status", "e2e_ms", "server_ms", "bytes", "error"])
    _test_start = time.time()

    import requests  # the API's own version, recorded with the results
    try:
        health = requests.get(environment.host.rstrip("/") + "/health", verify=TLS_VERIFY, timeout=5).json()
    except Exception as exc:  # noqa: BLE001
        health = {"error": str(exc)}
    meta = {
        "start_epoch": _test_start,
        "host": environment.host,
        "api_version": health.get("version"),
        "expected_version": EXPECTED_VERSION or None,
        "users": environment.parsed_options.num_users if environment.parsed_options else None,
        "wait_min": WAIT_MIN,
        "wait_max": WAIT_MAX,
        "warmup_s": float(os.getenv("WARMUP_S", "0")),
        "duration_s": float(os.getenv("DURATION_S", "0")),
        "run": os.getenv("RUN_INDEX"),
    }
    RESULTS_FILE.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    if EXPECTED_VERSION and health.get("version") != EXPECTED_VERSION:
        environment.process_exit_code = 2
        print(f"ERROR: API runs {health.get('version')}, expected {EXPECTED_VERSION}. Stopping.")
        environment.runner.quit()


@events.request.add_listener
def on_request(request_type, name, response_time, response_length, response=None,
               context=None, exception=None, start_time=None, **_):
    if _csv_writer is None:
        return
    status = getattr(response, "status_code", 0) or 0
    server_ms = ""
    if response is not None and getattr(response, "headers", None) is not None:
        server_ms = response.headers.get("X-Process-Time-Ms", "")
    ts = start_time if start_time else time.time() - response_time / 1000.0
    user_class = (context or {}).get("user_class", "")
    _csv_writer.writerow([f"{ts:.4f}", user_class, name, status, f"{response_time:.3f}",
                          server_ms, response_length or 0, type(exception).__name__ if exception else ""])


@events.test_stop.add_listener
def on_test_stop(environment, **_):
    if _csv_file is not None:
        _csv_file.flush()
        _csv_file.close()


# ------------------------------------------------------------------ users


class _BaseUser(HttpUser):
    abstract = True
    wait_time = between(WAIT_MIN, WAIT_MAX)
    role = ""
    _counter = None

    def context(self):
        return {"user_class": self.role}

    def on_start(self):
        self.client.verify = TLS_VERIFY
        index = next(type(self)._counter) % N_ACCOUNTS[self.role] + 1
        username = f"{self.role}{index:02d}"
        with self.client.post("/auth/login", json={"username": username, "password": SEED_PASSWORD},
                              name="POST /auth/login", catch_response=True) as r:
            if r.status_code != 200:
                r.failure(f"login failed for {username}: {r.status_code}")
                raise RuntimeError(f"login failed for {username}")
            body = r.json()
        self.user_id = body["user_id"]
        self.client.headers["Authorization"] = f"Bearer {body['access_token']}"
        # Seed documents owned by this account (see generate_seed.py)
        self.own_ids = list(range(self.user_id, N_DOCUMENTS + 1, N_WRITERS)) if self.user_id <= N_WRITERS else []
        random.shuffle(self.own_ids)

    # ---- helpers
    def _check(self, r, ok_codes):
        if r.status_code in ok_codes:
            r.success()
        else:
            r.failure(f"unexpected status {r.status_code}")

    def _random_doc_id(self) -> int:
        for _ in range(20):
            doc_id = random.randint(1, N_DOCUMENTS)
            if doc_id not in DELETED_IDS:
                return doc_id
        return doc_id

    # ---- requests
    def list_documents(self):
        offset = random.randint(0, 9) * 20
        with self.client.get(f"/documents?limit=20&offset={offset}", name="GET /documents",
                             catch_response=True) as r:
            self._check(r, (200,))

    def read_document(self):
        with self.client.get(f"/documents/{self._random_doc_id()}", name="GET /documents/{id}",
                             catch_response=True) as r:
            self._check(r, (200,))

    def create_document(self):
        body = {"title": f"Load test {random.randint(0, 10**9)}", "content": "x" * 512}
        with self.client.post("/documents", json=body, name="POST /documents", catch_response=True) as r:
            self._check(r, (201,))
            if r.status_code == 201:
                self.own_ids.append(r.json()["id"])

    def update_document(self):
        if not self.own_ids:
            return self.create_document()
        doc_id = random.choice(self.own_ids)
        body = {"title": f"Updated {random.randint(0, 10**9)}", "content": "y" * 512}
        with self.client.put(f"/documents/{doc_id}", json=body, name="PUT /documents/{id}",
                             catch_response=True) as r:
            self._check(r, (200,))

    def delete_document(self):
        if not self.own_ids:
            return self.create_document()
        doc_id = self.own_ids.pop()
        DELETED_IDS.add(doc_id)
        with self.client.delete(f"/documents/{doc_id}", name="DELETE /documents/{id}",
                                catch_response=True) as r:
            self._check(r, (204,))


class ViewerUser(_BaseUser):
    weight = 4
    role = "viewer"
    _counter = itertools.count()

    @task(1)
    def t_list(self):
        self.list_documents()

    @task(1)
    def t_read(self):
        self.read_document()


class _WriterUser(_BaseUser):
    abstract = True

    @task(3)
    def t_list(self):
        self.list_documents()

    @task(3)
    def t_read(self):
        self.read_document()

    @task(2)
    def t_create(self):
        self.create_document()

    @task(2)
    def t_update(self):
        self.update_document()

    @task(2)
    def t_delete(self):
        self.delete_document()


class EditorUser(_WriterUser):
    weight = 5
    role = "editor"
    _counter = itertools.count()


class AdminUser(_WriterUser):
    weight = 1
    role = "admin"
    _counter = itertools.count()
