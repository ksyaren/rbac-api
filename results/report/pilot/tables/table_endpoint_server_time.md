### Mean server-side time per endpoint (ms)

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
