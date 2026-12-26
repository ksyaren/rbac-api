### Non-functional requirements (end-to-end latency, as defined in the proposal)

| Requirement | Check | Measured | Result |
|---|---|---|---|
| NFR3 | V2 p95 vs V0 at 50 users ≤ +10 % | -16.8 % | PASS |
| NFR3 | V3 p95 vs V0 at 50 users ≤ +10 % | -21.5 % | PASS |
| NFR4 | V0 read p95 at 50 users < 300 ms | 1103.7 ms | FAIL |
| NFR4 | V1 read p95 at 50 users < 300 ms | 904.0 ms | FAIL |
| NFR4 | V2 read p95 at 50 users < 300 ms | 937.9 ms | FAIL |
| NFR4 | V3 read p95 at 50 users < 300 ms | 847.6 ms | FAIL |
| NFR5 | 5xx/timeout rate < 1 % in every load test | max 0.023 % | PASS |
