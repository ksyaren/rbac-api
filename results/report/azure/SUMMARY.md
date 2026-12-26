# Results summary: azure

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

### Load test summary (mean ± SD over 3 run(s))
`tables/table_load_summary.csv`

| Version | Users | Runs | Server mean (ms) | Server p95 (ms) | E2E mean (ms) | E2E p50 (ms) | E2E p95 (ms) | Throughput (req/s) | 5xx/timeout (%) | 401/403 (count) |
|---|---|---|---|---|---|---|---|---|---|---|
| V0 | 10 | 3 | 2.02 ± 0.07 | 3.70 ± 0.03 | 186.3 ± 82.3 | 134.7 ± 57.6 | 473.1 ± 265.4 | 8.4 ± 0.5 | 0.00 ± 0.00 | 0.0 |
| V1 | 10 | 3 | 2.45 ± 0.03 | 4.12 ± 0.01 | 372.9 ± 117.4 | 203.0 ± 64.2 | 1006.0 ± 288.0 | 7.3 ± 0.6 | 0.00 ± 0.00 | 0.0 |
| V2 | 10 | 3 | 1.98 ± 0.02 | 3.70 ± 0.07 | 474.6 ± 229.9 | 251.1 ± 80.0 | 1320.8 ± 752.8 | 6.8 ± 1.2 | 0.00 ± 0.00 | 0.0 |
| V3 | 10 | 3 | 2.02 ± 0.03 | 3.74 ± 0.15 | 313.1 ± 52.8 | 206.7 ± 28.3 | 949.3 ± 230.7 | 7.6 ± 0.3 | 0.00 ± 0.00 | 0.0 |
| V0 | 50 | 3 | 1.92 ± 0.02 | 3.63 ± 0.05 | 401.9 ± 266.0 | 203.2 ± 108.0 | 1087.9 ± 756.8 | 36.4 ± 7.6 | 0.00 ± 0.00 | 0.0 |
| V1 | 50 | 3 | 2.41 ± 0.03 | 4.47 ± 0.08 | 316.7 ± 110.2 | 199.3 ± 40.7 | 876.0 ± 351.1 | 37.8 ± 3.1 | 0.00 ± 0.00 | 0.0 |
| V2 | 50 | 3 | 1.92 ± 0.01 | 3.60 ± 0.09 | 307.0 ± 99.5 | 215.2 ± 58.0 | 905.6 ± 347.4 | 38.1 ± 2.9 | 0.00 ± 0.00 | 0.0 |
| V3 | 50 | 3 | 1.94 ± 0.05 | 3.71 ± 0.15 | 299.4 ± 82.5 | 197.6 ± 48.5 | 854.5 ± 246.5 | 38.3 ± 2.6 | 0.00 ± 0.00 | 0.0 |
| V0 | 100 | 3 | 1.90 ± 0.01 | 3.74 ± 0.03 | 215.9 ± 38.5 | 142.7 ± 32.1 | 545.2 ± 170.4 | 81.6 ± 2.5 | 0.00 ± 0.00 | 0.0 |
| V1 | 100 | 3 | 2.45 ± 0.03 | 4.88 ± 0.09 | 297.7 ± 168.7 | 172.0 ± 65.4 | 748.7 ± 420.7 | 77.2 ± 9.4 | 0.00 ± 0.00 | 0.0 |
| V2 | 100 | 3 | 1.91 ± 0.05 | 3.77 ± 0.11 | 254.9 ± 76.8 | 167.7 ± 34.9 | 697.0 ± 312.3 | 79.2 ± 4.8 | 0.00 ± 0.00 | 0.0 |
| V3 | 100 | 3 | 1.96 ± 0.03 | 3.84 ± 0.03 | 515.5 ± 363.1 | 193.2 ± 24.4 | 1032.5 ± 486.8 | 66.6 ± 16.9 | 0.01 ± 0.01 | 0.0 |

### RBAC overhead relative to V0 (server-side processing time = main comparison)
`tables/table_rbac_overhead.csv`

| Users | Version | Server time vs V0 (ms) | RBAC overhead, server time (%) | E2E p95 vs V0 (%) |
|---|---|---|---|---|
| 10 | V1 | +0.425 | +21.0 ± 1.4 | +112.6 ± 60.9 |
| 10 | V2 | -0.037 | -1.8 ± 1.2 | +179.2 ± 159.1 |
| 10 | V3 | +0.003 | +0.2 ± 1.6 | +100.7 ± 48.8 |
| 50 | V1 | +0.488 | +25.4 ± 1.8 | -19.5 ± 32.3 |
| 50 | V2 | +0.003 | +0.2 ± 0.5 | -16.8 ± 31.9 |
| 50 | V3 | +0.021 | +1.1 ± 2.4 | -21.5 ± 22.7 |
| 100 | V1 | +0.552 | +29.1 ± 1.6 | +37.3 ± 77.2 |
| 100 | V2 | +0.008 | +0.4 ± 2.5 | +27.8 ± 57.3 |
| 100 | V3 | +0.062 | +3.3 ± 1.7 | +89.4 ± 89.3 |

### Mean server-side time per endpoint (ms)
`tables/table_endpoint_server_time.csv`

| Users | Endpoint | V0 | V1 | V2 | V3 |
|---|---|---|---|---|---|
| 10 | GET /documents | 1.51 | 1.91 | 1.52 | 1.51 |
| 10 | GET /documents/{id} | 1.30 | 1.69 | 1.26 | 1.27 |
| 10 | POST /documents | 3.63 | 3.91 | 3.37 | 3.42 |
| 10 | PUT /documents/{id} | 3.59 | 3.92 | 3.47 | 3.54 |
| 10 | DELETE /documents/{id} | 3.32 | 3.70 | 3.31 | 3.35 |
| 50 | GET /documents | 1.47 | 1.94 | 1.49 | 1.47 |
| 50 | GET /documents/{id} | 1.23 | 1.68 | 1.24 | 1.24 |
| 50 | POST /documents | 3.24 | 3.82 | 3.27 | 3.30 |
| 50 | PUT /documents/{id} | 3.36 | 3.87 | 3.29 | 3.38 |
| 50 | DELETE /documents/{id} | 3.10 | 3.74 | 3.08 | 3.17 |
| 100 | GET /documents | 1.47 | 1.96 | 1.48 | 1.51 |
| 100 | GET /documents/{id} | 1.24 | 1.71 | 1.24 | 1.26 |
| 100 | POST /documents | 3.16 | 3.85 | 3.16 | 3.32 |
| 100 | PUT /documents/{id} | 3.24 | 3.97 | 3.28 | 3.31 |
| 100 | DELETE /documents/{id} | 3.07 | 3.77 | 3.11 | 3.18 |

### CPU and memory use (docker stats; 100 % = one full vCPU)
`tables/table_resources.csv`

| Version | Users | API CPU (%) | DB CPU (%) | API memory (MB) | DB memory (MB) |
|---|---|---|---|---|---|
| V0 | 10 | 8.8 ± 0.2 | 1.2 ± 0.0 | 42.9 ± 0.0 | 59.7 ± 0.9 |
| V1 | 10 | 8.8 ± 0.1 | 1.3 ± 0.0 | 42.8 ± 0.0 | 60.0 ± 0.2 |
| V2 | 10 | 8.6 ± 0.3 | 1.2 ± 0.1 | 42.5 ± 0.4 | 60.1 ± 0.1 |
| V3 | 10 | 8.7 ± 0.0 | 1.2 ± 0.0 | 42.5 ± 0.5 | 60.2 ± 0.2 |
| V0 | 50 | 11.6 ± 0.6 | 2.2 ± 0.3 | 43.4 ± 0.4 | 63.5 ± 0.5 |
| V1 | 50 | 12.5 ± 0.2 | 2.7 ± 0.1 | 43.9 ± 1.2 | 62.9 ± 0.8 |
| V2 | 50 | 11.9 ± 0.3 | 2.3 ± 0.1 | 43.9 ± 0.4 | 63.2 ± 1.4 |
| V3 | 50 | 11.9 ± 0.3 | 2.3 ± 0.1 | 43.6 ± 0.3 | 63.4 ± 1.1 |
| V0 | 100 | 15.3 ± 0.3 | 3.5 ± 0.1 | 46.3 ± 0.5 | 65.7 ± 0.5 |
| V1 | 100 | 16.5 ± 1.2 | 4.1 ± 0.4 | 47.3 ± 0.1 | 66.0 ± 0.4 |
| V2 | 100 | 15.2 ± 0.3 | 3.3 ± 0.1 | 46.9 ± 0.3 | 65.9 ± 0.2 |
| V3 | 100 | 14.1 ± 1.4 | 3.1 ± 0.4 | 47.1 ± 0.0 | 65.9 ± 0.2 |

### Non-functional requirements (end-to-end latency, as defined in the proposal)
`tables/table_nfr_check.csv`

| Requirement | Check | Measured | Result |
|---|---|---|---|
| NFR3 | V2 p95 vs V0 at 50 users ≤ +10 % | -16.8 % | PASS |
| NFR3 | V3 p95 vs V0 at 50 users ≤ +10 % | -21.5 % | PASS |
| NFR4 | V0 read p95 at 50 users < 300 ms | 1103.7 ms | FAIL |
| NFR4 | V1 read p95 at 50 users < 300 ms | 904.0 ms | FAIL |
| NFR4 | V2 read p95 at 50 users < 300 ms | 937.9 ms | FAIL |
| NFR4 | V3 read p95 at 50 users < 300 ms | 847.6 ms | FAIL |
| NFR5 | 5xx/timeout rate < 1 % in every load test | max 0.023 % | PASS |

### Revocation delay (ST8, Section 5.4)
`tables/table_revocation_delay.csv`

| Version | Runs | Token lifetime (s) | Revocation delay (s) | Requests still allowed after role change | First denial status |
|---|---|---|---|---|---|
| V1 | 3 | 900 | 0.152 ± 0.021 | 0.0 ± 0.0 | 403 |
| V2 | 3 | 900 | 899.404 ± 0.575 | 899.3 ± 0.6 | 401 |
| V3 | 3 | 900 | 0.145 ± 0.010 | 0.0 ± 0.0 | 401 |

### Security vs performance: RBAC overhead and revocation delay side by side
`tables/table_tradeoff.csv`

| Version | RBAC overhead at 50 users (%) | Extra server time (ms) | Revocation delay (s) |
|---|---|---|---|
| V1 | +25.4 | +0.488 | 0.152 |
| V2 | +0.2 | +0.003 | 899.404 |
| V3 | +1.1 | +0.021 | 0.145 |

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
