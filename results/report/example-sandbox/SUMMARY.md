# Results summary: sandbox

> Load tests: only 2 run(s) per setting — the proposal plans 3 (pilot data?).

## Figures (PNG 300 dpi + SVG)

- `figures/fig01_server_time_vs_users.png`
- `figures/fig02_rbac_overhead.png`
- `figures/fig03_e2e_latency_vs_users.png`
- `figures/fig04_server_vs_e2e.png`
- `figures/fig05_throughput.png`
- `figures/fig06_cpu_use.png`
- `figures/fig07_endpoint_server_time.png`
- `figures/fig08_server_time_distribution.png`
- `figures/fig09_revocation_delay.png`
- `figures/fig10_tradeoff.png`
- `figures/fig11_security_matrix.png`

## Tables (also as CSV)

### Load test summary (mean ± SD over 2 run(s))
`tables/table_load_summary.csv`

| Version | Users | Runs | Server mean (ms) | Server p95 (ms) | E2E mean (ms) | E2E p50 (ms) | E2E p95 (ms) | Throughput (req/s) | 5xx/timeout (%) | 401/403 (count) |
|---|---|---|---|---|---|---|---|---|---|---|
| V0 | 10 | 2 | 1.85 ± 0.06 | 2.64 ± 0.05 | 4.3 ± 0.2 | 4.2 ± 0.1 | 5.8 ± 0.2 | 9.8 ± 0.5 | 0.00 ± 0.00 | 0.0 |
| V1 | 10 | 2 | 2.14 ± 0.11 | 3.32 ± 0.04 | 4.4 ± 0.2 | 4.3 ± 0.4 | 6.1 ± 0.1 | 9.7 ± 0.1 | 0.00 ± 0.00 | 0.0 |
| V2 | 10 | 2 | 1.88 ± 0.25 | 2.80 ± 0.60 | 4.4 ± 0.5 | 4.3 ± 0.5 | 5.8 ± 0.8 | 9.9 ± 0.1 | 0.00 ± 0.00 | 0.0 |
| V3 | 10 | 2 | 1.75 ± 0.12 | 2.52 ± 0.24 | 4.1 ± 0.3 | 4.0 ± 0.2 | 5.5 ± 0.6 | 10.0 ± 0.2 | 0.00 ± 0.00 | 0.0 |
| V0 | 50 | 2 | 1.44 ± 0.02 | 2.16 ± 0.05 | 3.4 ± 0.0 | 3.3 ± 0.1 | 4.9 ± 0.0 | 49.8 ± 0.1 | 0.00 ± 0.00 | 0.0 |
| V1 | 50 | 2 | 1.79 ± 0.12 | 2.76 ± 0.21 | 3.7 ± 0.2 | 3.6 ± 0.2 | 5.4 ± 0.5 | 50.2 ± 0.1 | 0.00 ± 0.00 | 0.0 |
| V2 | 50 | 2 | 1.54 ± 0.14 | 2.38 ± 0.26 | 3.6 ± 0.3 | 3.5 ± 0.3 | 5.4 ± 0.7 | 49.8 ± 0.5 | 0.00 ± 0.00 | 0.0 |
| V3 | 50 | 2 | 1.49 ± 0.18 | 2.28 ± 0.35 | 3.5 ± 0.4 | 3.4 ± 0.4 | 5.1 ± 0.7 | 49.9 ± 0.5 | 0.00 ± 0.00 | 0.0 |

### RBAC overhead relative to V0 (server-side processing time = main comparison)
`tables/table_rbac_overhead.csv`

| Users | Version | Server time vs V0 (ms) | RBAC overhead, server time (%) | E2E p95 vs V0 (%) |
|---|---|---|---|---|
| 10 | V1 | +0.293 | +15.8 ± 5.7 | +5.3 ± 1.1 |
| 10 | V2 | +0.027 | +1.5 ± 13.7 | +0.6 ± 14.6 |
| 10 | V3 | -0.103 | -5.6 ± 6.6 | -5.5 ± 10.8 |
| 50 | V1 | +0.349 | +24.2 ± 8.4 | +10.2 ± 9.6 |
| 50 | V2 | +0.096 | +6.7 ± 9.9 | +10.5 ± 13.4 |
| 50 | V3 | +0.051 | +3.5 ± 12.7 | +3.5 ± 15.2 |

### Mean server-side time per endpoint (ms)
`tables/table_endpoint_server_time.csv`

| Users | Endpoint | V0 | V1 | V2 | V3 |
|---|---|---|---|---|---|
| 10 | GET /documents | 1.84 | 2.16 | 1.89 | 1.72 |
| 10 | GET /documents/{id} | 1.59 | 1.89 | 1.64 | 1.55 |
| 10 | POST /documents | 2.17 | 2.36 | 2.24 | 2.02 |
| 10 | PUT /documents/{id} | 2.20 | 2.69 | 2.29 | 2.09 |
| 10 | DELETE /documents/{id} | 2.00 | 2.32 | 1.94 | 1.87 |
| 50 | GET /documents | 1.45 | 1.80 | 1.56 | 1.49 |
| 50 | GET /documents/{id} | 1.24 | 1.58 | 1.32 | 1.28 |
| 50 | POST /documents | 1.67 | 2.07 | 1.77 | 1.75 |
| 50 | PUT /documents/{id} | 1.74 | 2.09 | 1.86 | 1.83 |
| 50 | DELETE /documents/{id} | 1.54 | 1.90 | 1.64 | 1.66 |

### CPU and memory use (docker stats; 100 % = one full vCPU)
`tables/table_resources.csv`

| Version | Users | API CPU (%) | DB CPU (%) | API memory (MB) | DB memory (MB) |
|---|---|---|---|---|---|
| V0 | 10 | 7.8 ± 0.4 | 1.6 ± 0.2 | 41.9 ± 0.8 | 77.3 ± 0.9 |
| V1 | 10 | 8.2 ± 0.6 | 1.5 ± 0.1 | 42.2 ± 1.1 | 77.5 ± 0.7 |
| V2 | 10 | 8.5 ± 0.4 | 1.7 ± 0.3 | 42.1 ± 0.1 | 77.5 ± 0.6 |
| V3 | 10 | 8.0 ± 0.6 | 1.8 ± 0.1 | 42.4 ± 0.5 | 77.8 ± 0.5 |
| V0 | 50 | 12.4 ± 0.8 | 3.0 ± 0.1 | 42.2 ± 0.5 | 80.2 ± 1.4 |
| V1 | 50 | 13.1 ± 0.8 | 3.5 ± 0.4 | 43.3 ± 0.1 | 80.4 ± 0.2 |
| V2 | 50 | 12.8 ± 0.9 | 3.1 ± 0.2 | 42.3 ± 0.6 | 80.2 ± 0.7 |
| V3 | 50 | 12.7 ± 1.3 | 3.3 ± 0.8 | 42.3 ± 0.7 | 80.5 ± 1.0 |

### Non-functional requirements (end-to-end latency, as defined in the proposal)
`tables/table_nfr_check.csv`

| Requirement | Check | Measured | Result |
|---|---|---|---|
| NFR3 | V2 p95 vs V0 at 50 users ≤ +10 % | +10.5 % | FAIL |
| NFR3 | V3 p95 vs V0 at 50 users ≤ +10 % | +3.5 % | PASS |
| NFR4 | V0 read p95 at 50 users < 300 ms | 4.8 ms | PASS |
| NFR4 | V1 read p95 at 50 users < 300 ms | 5.2 ms | PASS |
| NFR4 | V2 read p95 at 50 users < 300 ms | 5.3 ms | PASS |
| NFR4 | V3 read p95 at 50 users < 300 ms | 4.9 ms | PASS |
| NFR5 | 5xx/timeout rate < 1 % in every load test | max 0.000 % | PASS |

### Revocation delay (ST8, Section 5.4)
`tables/table_revocation_delay.csv`

| Version | Runs | Token lifetime (s) | Revocation delay (s) | Requests still allowed after role change | First denial status |
|---|---|---|---|---|---|
| V1 | 1 | 900 | 0.006 ± 0.000 | 0.0 ± 0.0 | 403 |
| V2 | 1 | 60 | 60.003 ± 0.000 | 60.0 ± 0.0 | 401 |
| V3 | 1 | 900 | 0.008 ± 0.000 | 0.0 ± 0.0 | 401 |

### Security vs performance: RBAC overhead and revocation delay side by side
`tables/table_tradeoff.csv`

| Version | RBAC overhead at 50 users (%) | Extra server time (ms) | Revocation delay (s) |
|---|---|---|---|
| V1 | +24.2 | +0.349 | 0.006 |
| V2 | +6.7 | +0.096 | 60.003 |
| V3 | +3.5 | +0.051 | 0.008 |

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
