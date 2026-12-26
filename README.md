# Security and Performance Evaluation of RBAC in Cloud Applications

Term project, *Advanced Topics in Cloud Computing* (Fall 2026).
A small **Document Management API** (FastAPI + PostgreSQL, behind Nginx/HTTPS) that runs in four
versions, plus the security tests, load tests, revocation-delay test and analysis scripts that
produce the figures and tables of the Final Report.

| Version | Access control | Where the role comes from |
|---|---|---|
| **V0** | none (login only) – performance baseline | – |
| **V1** | RBAC | read from PostgreSQL on every request |
| **V2** | RBAC | signed JWT + in-memory permission table |
| **V3** | RBAC + token-version check | JWT; a per-user version in server memory rejects old tokens after a role change (401) |

The version is chosen with **one setting**, `RBAC_VERSION` in `.env` (FR7).

## Request flow (matches Figure 1 of the proposal)

1. **Nginx** terminates HTTPS (TLS 1.2+); only 443 (and 22 on the VM) are open.
2. **JWT check** (`api/app/security.py`): signature (HS256 only), expiry, required claims.
   V3 also compares the token version with the in-memory table. Failure → **401**.
3. **RBAC check** (`api/app/rbac.py`): V0 skipped, V1 role from DB, V2/V3 role from token. Failure → **403**.
4. **Document service** (`api/app/routes_documents.py`): ownership rule for update/delete (FR4).
5. **PostgreSQL**: users, roles, documents – no published port.

Every 401/403 is written to the audit log as JSON lines (FR6): `python scripts/rbacctl.py audit`.

**Server-side timing:** a pure ASGI middleware (`api/app/timing.py`) measures each request with
`time.perf_counter()` and returns it as `X-Process-Time-Ms` (and `Server-Timing: app;dur=…`).
The Locust script records this header next to the end-to-end time of every request.

### RBAC policy

| Endpoint | Admin | Editor | Viewer |
|---|---|---|---|
| `POST /auth/login` | ✓ | ✓ | ✓ |
| `GET /documents`, `GET /documents/{id}` | ✓ | ✓ | ✓ |
| `POST /documents` | ✓ | ✓ | ✗ |
| `PUT /documents/{id}`, `DELETE /documents/{id}` | ✓ | own only | ✗ |
| `POST /users`, `PATCH /users/{id}/role` | ✓ | ✗ | ✗ |

Interactive API docs: `https://<host>/docs`.

## Seed data (reset before every run)

`db/init/02_seed.sql` (made by `scripts/generate_seed.py`): 100 users and 10,000 documents.
`admin01–admin10` (ids 1–10), `editor01–editor50` (11–60), `viewer01–viewer40` (61–100), all with
password `Passw0rd!` (synthetic test data). Document *i* is owned by user `((i−1) % 60) + 1`.
`python scripts/rbacctl.py reset` restores exactly this data and restarts the API (which also
clears the V3 version table).

## Repository layout

```
api/                  FastAPI application (Dockerfile, app/)
db/init/              schema + seed (also used for reset)
nginx/                reverse proxy config; certs/ (self-signed is generated if empty)
docker-compose.yml    db + api + nginx (+ one-shot certgen)
scripts/rbacctl.py            server control: prepare/reset/set-version/stats/audit
scripts/run_load_tests.py     the whole load-test plan (local or Azure over SSH)
scripts/run_security_tests.py ST1–ST8 on every version
loadtest/locustfile.py        Locust users (records X-Process-Time-Ms)
revocation/revocation_delay.py  revocation delay (ST8, Section 5.4)
security_tests/               pytest security tests
analysis/analyze.py           tables + figures for the report
results/                      raw results and generated report material
```

## 1. Run locally (laptop, Docker Desktop)

```bash
cp .env.example .env          # Windows: copy .env.example .env   — then edit the secrets
docker compose up -d --build  # NFR7: one command
curl -k https://localhost/health
```

Client tools (Python 3.10+):

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows   (Linux/macOS: source .venv/bin/activate)
pip install -r requirements-client.txt
```

### Pilot before going to Azure (implementation notes §2)

```bash
python scripts/run_load_tests.py --pilot --host https://localhost      # V0–V3, 10 and 50 users, 1 min each (~12 min)
python scripts/run_security_tests.py --host https://localhost --label pilot   # ST1–ST8 incl. the quick ST8 check
python analysis/analyze.py --label pilot
```

Look at `results/report/pilot/SUMMARY.md`: the server-side times show the size of the differences,
`401/403 (count)` must be 0 in the load tests, and in the security table V3/ST8 must be **401**.

## 2. Deploy on Azure (IaaS, one Ubuntu VM)

1. Create an Ubuntu 24.04 VM (2 vCPU, 4–8 GB, e.g. B2s) in *Azure for Students*. Give it a DNS name
   label (`<name>.<region>.cloudapp.azure.com`). NSG: allow **443** (and 80 only if you use Let's
   Encrypt), **22** only from your IP.
2. On the VM:
   ```bash
   sudo apt update && sudo apt install -y docker.io docker-compose-v2 git
   sudo usermod -aG docker $USER && newgrp docker
   git clone <your-repo-url> ~/rbac-api && cd ~/rbac-api
   cp .env.example .env && nano .env     # strong POSTGRES_PASSWORD and JWT_SECRET, TLS_CN=<dns name>
   docker compose up -d --build
   ```
3. TLS: a self-signed certificate is created automatically. For a trusted one:
   `sudo certbot certonly --standalone -d <dns name>` (with nginx stopped), copy `fullchain.pem` and
   `privkey.pem` to `nginx/certs/`, `docker compose restart nginx`, and add `--tls-verify` to the test commands.
4. **Stop (deallocate) the VM when you are not using it** (NFR6).

## 3. Run the experiments from the laptop

The laptop runs Locust/pytest; the VM is controlled over SSH (`--remote`), so every run gets a
database reset, an API restart in the right version, and `docker stats` collection on the VM.

```bash
# security tests ST1–ST8 on V0–V3 (JWT_SECRET from the VM's .env is needed for ST2)
python scripts/run_security_tests.py --host https://<dns> --remote azureuser@<dns> --label azure --jwt-secret <secret>

# load tests: V0–V3 × 10/50/100 users × 3 runs, 3 min + 30 s warm-up  (~2.5 h)
python scripts/run_load_tests.py --host https://<dns> --remote azureuser@<dns> --label azure

# revocation delay: V1, V2, V3 × 3 runs, 15-minute tokens  (~50 min, V2 waits for expiry)
python revocation/revocation_delay.py --host https://<dns> --remote azureuser@<dns> --label azure

# tables + figures
python analysis/analyze.py --label azure
```

Options: `--ssh-opts "-i C:\path\key.pem"`, `--versions V1 V3`, `--users 50`, `--runs 1`.
A finished run is skipped when the command is started again (resume after an interruption);
`--overwrite` re-runs it.

### Load-test design (proposal §5.3)

* User classes: `ViewerUser` (weight 4) only reads; `EditorUser` (5) and `AdminUser` (1) read 50 %,
  create 17 %, update 17 %, delete 17 % of **their own** documents. Overall mix: **70 % read,
  20 % create/update, 10 % delete**. Every simulated user logs in with its own account and sends
  only allowed requests, so no version gets cheap 403 answers.
* Think time 0.5–1.5 s, users started within 10 s, 30 s warm-up dropped, logins excluded.
* The order is interleaved (run 1 of all settings, then run 2, …) so drift on the VM affects all
  versions equally. The database is reset and the API restarted before **every** run.
* The API runs with **one Uvicorn worker** on purpose: the V3 version table lives in the memory of
  one process. DB pool: 10 connections (`DB_POOL_MAX`).

## 4. Report material (`results/report/<label>/`)

| File | Content |
|---|---|
| `fig01_server_time_vs_users` | **main result** – server processing time per version vs users (mean ± SD) |
| `fig02_rbac_overhead` | RBAC overhead % vs V0 (server time) |
| `fig03_e2e_latency_vs_users` | end-to-end mean and p95 latency (what the user feels) |
| `fig04_server_vs_e2e` | share of server time in the end-to-end time (explains the measurement method) |
| `fig05_throughput` | requests/s per version |
| `fig06_cpu_use` | API and PostgreSQL CPU use |
| `fig07_endpoint_server_time` | server time per endpoint at the highest load |
| `fig08_server_time_distribution` | box plots of server time |
| `fig09_revocation_delay` | revocation delay V1/V2/V3 (log scale) |
| `fig10_tradeoff` | overhead vs revocation delay – the trade-off in one picture |
| `fig11_security_matrix` | ST1–ST8 results per version |
| `tables/*.csv, *.md` | load summary, RBAC overhead, NFR3–5 check, resources, endpoints, revocation, trade-off, security |

Every figure is saved as PNG (300 dpi) and SVG. `SUMMARY.md` collects all tables.

### Notes for the Method section of the Final Report

* The network delay between the laptop and Azure is large and noisy compared with the RBAC check,
  so the versions are compared with the **server-side processing time** (`X-Process-Time-Ms`,
  measured inside the API from request arrival to response start); the end-to-end latency from
  Locust is reported alongside it (`fig04` shows the split).
* RBAC overhead = (server time Vx − server time V0) / server time V0, mean ± SD over 3 runs.
* V3's version table is kept in memory: it is lost on restart (all users must log in again, enforced
  by a per-boot epoch in the token) and it is not shared between several servers/workers
  (multi-server would need e.g. Redis).
