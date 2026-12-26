### Security tests: actual status code per version (expected in brackets)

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
