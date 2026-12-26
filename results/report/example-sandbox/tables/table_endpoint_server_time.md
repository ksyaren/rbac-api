### Mean server-side time per endpoint (ms)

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
