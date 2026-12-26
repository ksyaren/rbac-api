### Mean server-side time per endpoint (ms)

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
