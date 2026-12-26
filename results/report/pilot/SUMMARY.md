# Results summary: pilot

> Load tests: only 1 run(s) per setting — the proposal plans 3 (pilot data?).

## Figures (PNG 300 dpi + SVG)

- `figures/fig01_server_time_vs_users.png`
- `figures/fig02_rbac_overhead.png`
- `figures/fig03_e2e_latency_vs_users.png`
- `figures/fig04_server_vs_e2e.png`
- `figures/fig05_throughput.png`
- `figures/fig06_cpu_use.png`
- `figures/fig07_endpoint_server_time.png`
- `figures/fig08_server_time_distribution.png`
- `figures/fig11_security_matrix.png`

## Tables (also as CSV)

### Load test summary (single run (no SD))
`tables/table_load_summary.csv`

| Version | Users | Runs | Server mean (ms) | Server p95 (ms) | E2E mean (ms) | E2E p50 (ms) | E2E p95 (ms) | Throughput (req/s) | 5xx/timeout (%) | 401/403 (count) |
|---|---|---|---|---|---|---|---|---|---|---|
| V0 | 10 | 1 | 3.95 ± 0.00 | 13.41 ± 0.00 | 17.6 ± 0.0 | 9.1 ± 0.0 | 59.3 ± 0.0 | 9.5 ± 0.0 | 0.00 ± 0.00 | 0.0 |
| V1 | 10 | 1 | 6.08 ± 0.00 | 19.14 ± 0.00 | 19.1 ± 0.0 | 12.6 ± 0.0 | 64.4 ± 0.0 | 9.7 ± 0.0 | 0.00 ± 0.00 | 0.0 |
| V2 | 10 | 1 | 4.88 ± 0.00 | 17.25 ± 0.00 | 18.4 ± 0.0 | 11.3 ± 0.0 | 60.6 ± 0.0 | 9.6 ± 0.0 | 0.00 ± 0.00 | 0.0 |
| V3 | 10 | 1 | 5.33 ± 0.00 | 18.93 ± 0.00 | 19.3 ± 0.0 | 11.6 ± 0.0 | 67.7 ± 0.0 | 9.6 ± 0.0 | 0.00 ± 0.00 | 0.0 |
| V0 | 50 | 1 | 2.51 ± 0.00 | 6.14 ± 0.00 | 14.3 ± 0.0 | 5.1 ± 0.0 | 52.6 ± 0.0 | 48.0 ± 0.0 | 0.00 ± 0.00 | 0.0 |
| V1 | 50 | 1 | 3.58 ± 0.00 | 9.01 ± 0.00 | 15.5 ± 0.0 | 6.8 ± 0.0 | 55.6 ± 0.0 | 48.1 ± 0.0 | 0.00 ± 0.00 | 0.0 |
| V2 | 50 | 1 | 3.10 ± 0.00 | 7.70 ± 0.00 | 15.9 ± 0.0 | 7.6 ± 0.0 | 55.9 ± 0.0 | 48.7 ± 0.0 | 0.00 ± 0.00 | 0.0 |
| V3 | 50 | 1 | 3.00 ± 0.00 | 7.73 ± 0.00 | 15.8 ± 0.0 | 7.1 ± 0.0 | 55.7 ± 0.0 | 48.2 ± 0.0 | 0.00 ± 0.00 | 0.0 |

### RBAC overhead relative to V0 (server-side processing time = main comparison)
`tables/table_rbac_overhead.csv`

| Users | Version | Server time vs V0 (ms) | RBAC overhead, server time (%) | E2E p95 vs V0 (%) |
|---|---|---|---|---|
| 10 | V1 | +2.128 | +53.9 ± 0.0 | +8.7 ± 0.0 |
| 10 | V2 | +0.933 | +23.6 ± 0.0 | +2.3 ± 0.0 |
| 10 | V3 | +1.385 | +35.1 ± 0.0 | +14.2 ± 0.0 |
| 50 | V1 | +1.069 | +42.6 ± 0.0 | +5.7 ± 0.0 |
| 50 | V2 | +0.584 | +23.3 ± 0.0 | +6.2 ± 0.0 |
| 50 | V3 | +0.485 | +19.3 ± 0.0 | +5.8 ± 0.0 |

### Mean server-side time per endpoint (ms)
`tables/table_endpoint_server_time.csv`

| Users | Endpoint | V0 | V1 | V2 | V3 |
|---|---|---|---|---|---|
| 10 | GET /documents | 2.82 | 4.40 | 3.15 | 3.25 |
| 10 | GET /documents/{id} | 2.32 | 3.76 | 2.77 | 2.98 |
| 10 | POST /documents | 7.78 | 10.25 | 9.79 | 10.26 |
| 10 | PUT /documents/{id} | 6.97 | 11.75 | 9.84 | 12.56 |
| 10 | DELETE /documents/{id} | 6.82 | 10.77 | 9.84 | 9.56 |
| 50 | GET /documents | 1.96 | 2.96 | 2.37 | 2.34 |
| 50 | GET /documents/{id} | 1.72 | 2.61 | 2.14 | 2.00 |
| 50 | POST /documents | 4.29 | 5.57 | 5.07 | 5.07 |
| 50 | PUT /documents/{id} | 4.34 | 5.85 | 5.49 | 5.20 |
| 50 | DELETE /documents/{id} | 3.75 | 5.14 | 4.46 | 4.37 |

### CPU and memory use (docker stats; 100 % = one full vCPU)
`tables/table_resources.csv`

| Version | Users | API CPU (%) | DB CPU (%) | API memory (MB) | DB memory (MB) |
|---|---|---|---|---|---|
| V0 | 10 | 9.2 ± 0.0 | 2.1 ± 0.0 | 44.2 ± 0.0 | 64.3 ± 0.0 |
| V1 | 10 | 9.9 ± 0.0 | 2.9 ± 0.0 | 45.3 ± 0.0 | 69.0 ± 0.0 |
| V2 | 10 | 10.7 ± 0.0 | 2.2 ± 0.0 | 45.4 ± 0.0 | 69.9 ± 0.0 |
| V3 | 10 | 10.2 ± 0.0 | 2.3 ± 0.0 | 44.6 ± 0.0 | 70.1 ± 0.0 |
| V0 | 50 | 15.0 ± 0.0 | 4.0 ± 0.0 | 45.6 ± 0.0 | 72.7 ± 0.0 |
| V1 | 50 | 16.5 ± 0.0 | 5.2 ± 0.0 | 45.0 ± 0.0 | 72.8 ± 0.0 |
| V2 | 50 | 15.2 ± 0.0 | 4.3 ± 0.0 | 45.7 ± 0.0 | 72.5 ± 0.0 |
| V3 | 50 | 15.8 ± 0.0 | 4.2 ± 0.0 | 45.0 ± 0.0 | 74.9 ± 0.0 |

### Non-functional requirements (end-to-end latency, as defined in the proposal)
`tables/table_nfr_check.csv`

| Requirement | Check | Measured | Result |
|---|---|---|---|
| NFR3 | V2 p95 vs V0 at 50 users ≤ +10 % | +6.2 % | PASS |
| NFR3 | V3 p95 vs V0 at 50 users ≤ +10 % | +5.8 % | PASS |
| NFR4 | V0 read p95 at 50 users < 300 ms | 11.6 ms | PASS |
| NFR4 | V1 read p95 at 50 users < 300 ms | 14.1 ms | PASS |
| NFR4 | V2 read p95 at 50 users < 300 ms | 12.2 ms | PASS |
| NFR4 | V3 read p95 at 50 users < 300 ms | 12.3 ms | PASS |
| NFR5 | 5xx/timeout rate < 1 % in every load test | max 0.000 % | PASS |

### Security tests: actual status code per version (expected in brackets)
`tables/table_security_tests.csv`

| ID | Test | V0 | V1 | V2 | V3 |
|---|---|---|---|---|---|
| ST1 | No token | 401 (pass; expected 401) | 401 (pass; expected 401) | 401 (pass; expected 401) | 401 (pass; expected 401) |
| ST2 | Expired token | 401 (pass; expected 401) | 401 (pass; expected 401) | 401 (pass; expected 401) | 401 (pass; expected 401) |
| ST3 | Tampered token (role changed, not re-signed) | 401 (pass; expected 401) | 401 (pass; expected 401) | 401 (pass; expected 401) | 401 (pass; expected 401) |
| ST3b | Unsigned token (alg=none) | 401 (pass; expected 401) | 401 (pass; expected 401) | 401 (pass; expected 401) | 401 (pass; expected 401) |
| ST4 | Viewer deletes a document | 204 (pass; expected 2xx (not blocked)) | 403 (pass; expected 403) | 403 (pass; expected 403) | 403 (pass; expected 403) |
| ST5 | Editor calls POST /users | 201 (pass; expected 2xx (not blocked)) | 403 (pass; expected 403) | 403 (pass; expected 403) | 403 (pass; expected 403) |
| ST6 | Editor deletes another user's document (IDOR/BOLA) | 204 (pass; expected 2xx (not blocked)) | 403 (pass; expected 403) | 403 (pass; expected 403) | 403 (pass; expected 403) |
| ST7 | Viewer changes own role | 200 (pass; expected 2xx (not blocked)) | 403 (pass; expected 403) | 403 (pass; expected 403) | 403 (pass; expected 403) |
| ST8 | Stale role: old token after role lowered | 200 (pass; expected 2xx (not blocked)) | 403 (pass; expected 403) | 200 (pass; expected 2xx (not blocked)) | 401 (pass; expected 401) |
| F1 | Viewer reads a document | 200 (pass; expected 200) | 200 (pass; expected 200) | 200 (pass; expected 200) | 200 (pass; expected 200) |
| F2 | Editor updates own document | 200 (pass; expected 200) | 200 (pass; expected 200) | 200 (pass; expected 200) | 200 (pass; expected 200) |
| F3 | Admin deletes any document | 204 (pass; expected 204) | 204 (pass; expected 204) | 204 (pass; expected 204) | 204 (pass; expected 204) |
| F4 | New login gets the new role (viewer cannot create) | 201 (pass; expected 2xx (not blocked)) | 403 (pass; expected 403) | 403 (pass; expected 403) | 403 (pass; expected 403) |
