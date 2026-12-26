### Non-functional requirements (end-to-end latency, as defined in the proposal)

| Requirement | Check | Measured | Result |
|---|---|---|---|
| NFR3 | V2 p95 vs V0 at 50 users ≤ +10 % | +6.2 % | PASS |
| NFR3 | V3 p95 vs V0 at 50 users ≤ +10 % | +5.8 % | PASS |
| NFR4 | V0 read p95 at 50 users < 300 ms | 11.6 ms | PASS |
| NFR4 | V1 read p95 at 50 users < 300 ms | 14.1 ms | PASS |
| NFR4 | V2 read p95 at 50 users < 300 ms | 12.2 ms | PASS |
| NFR4 | V3 read p95 at 50 users < 300 ms | 12.3 ms | PASS |
| NFR5 | 5xx/timeout rate < 1 % in every load test | max 0.000 % | PASS |
