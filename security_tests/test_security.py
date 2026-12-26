"""Security tests ST1-ST8 (proposal Section 5.2) plus functional checks F1-F4.

Expected results depend on the running version:
  * V1, V2, V3 must block ST1-ST7 with the exact status code (NFR1).
  * V0 has no access control: ST4-ST7 are expected to get through. This is recorded to show
    WHY RBAC is needed (V0 is only the performance baseline).
  * ST8 (stale role): V1 -> 403 (role read from DB), V2 -> old role still works (200, the
    known weakness, measured by revocation/revocation_delay.py), V3 -> 401 (version check).
Run against a freshly reset database: scripts/run_security_tests.py does this for every version.
"""
import base64
import json
import time

import jwt
import pytest

# Seed accounts (scripts/generate_seed.py): document i is owned by user ((i - 1) % 60) + 1
EDITOR_OTHER_DOC = 13      # owned by editor03 (user 13)


def ok(code: int) -> bool:
    return 200 <= code < 300


def check(record, test_id, name, version, actual, expect_by_version):
    expected = expect_by_version.get(version, expect_by_version.get("*"))
    if expected == "2xx":
        passed = ok(actual)
    else:
        passed = actual == expected
    record(test_id, name, str(expected), actual, passed)
    assert passed, f"{test_id} {name}: expected {expected}, got {actual} ({version})"


# ---------------------------------------------------------------- 401: JWT check (step 2)


def test_st1_no_token(client, version, record):
    r = client.get("/documents")
    check(record, "ST1", "No token", version, r.status_code, {"*": 401})


def test_st2_expired_token(client, version, record, login, jwt_secret):
    if not jwt_secret:
        pytest.skip("JWT_SECRET not available: cannot build an expired token")
    me = login("viewer03")
    claims = jwt.decode(me["access_token"], options={"verify_signature": False})
    now = int(time.time())
    claims["iat"] = now - 16 * 60
    claims["exp"] = now - 60                      # expired one minute ago, correctly signed
    expired = jwt.encode(claims, jwt_secret, algorithm="HS256")
    r = client.get("/documents", headers={"Authorization": f"Bearer {expired}"})
    check(record, "ST2", "Expired token", version, r.status_code, {"*": 401})


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def test_st3_tampered_token(client, version, record, login):
    me = login("viewer04")
    header, payload, signature = me["access_token"].split(".")
    claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    claims["role"] = "admin"                     # viewer -> admin, NOT re-signed
    forged = ".".join([header, _b64url(json.dumps(claims).encode()), signature])
    r = client.post("/users", json={"username": "forged_admin", "password": "Passw0rd!x", "role": "admin"},
                    headers={"Authorization": f"Bearer {forged}"})
    check(record, "ST3", "Tampered token (role changed, not re-signed)", version, r.status_code, {"*": 401})


def test_st3b_alg_none(client, version, record, login):
    """Extra (RFC 8725): a token with alg=none must be rejected."""
    me = login("viewer05")
    _, payload, _ = me["access_token"].split(".")
    header = _b64url(json.dumps({"alg": "none", "typ": "JWT"}).encode())
    r = client.get("/documents", headers={"Authorization": f"Bearer {header}.{payload}."})
    check(record, "ST3b", "Unsigned token (alg=none)", version, r.status_code, {"*": 401})


# ---------------------------------------------------------------- 403: RBAC check (step 3)


def test_st4_vertical_escalation(client, version, record, login):
    viewer = login("viewer01")
    r = client.delete("/documents/9999", headers=viewer["headers"])
    check(record, "ST4", "Viewer deletes a document", version, r.status_code, {"V0": "2xx", "*": 403})


def test_st5_function_level(client, version, record, login):
    editor = login("editor01")
    r = client.post("/users", json={"username": "editor_made_user", "password": "Passw0rd!x", "role": "viewer"},
                    headers=editor["headers"])
    check(record, "ST5", "Editor calls POST /users", version, r.status_code, {"V0": "2xx", "*": 403})


def test_st6_object_level_bola(client, version, record, login):
    editor = login("editor02")                   # user 12, does not own document 13
    r = client.delete(f"/documents/{EDITOR_OTHER_DOC}", headers=editor["headers"])
    check(record, "ST6", "Editor deletes another user's document (IDOR/BOLA)", version, r.status_code,
          {"V0": "2xx", "*": 403})


def test_st7_self_role_change(client, version, record, login):
    viewer = login("viewer02")
    r = client.patch(f"/users/{viewer['user_id']}/role", json={"role": "admin"}, headers=viewer["headers"])
    check(record, "ST7", "Viewer changes own role", version, r.status_code, {"V0": "2xx", "*": 403})


def test_st8_stale_role(client, version, record, login):
    editor = login("editor04")                   # user 14, owns document 14
    admin = login("admin02")
    r = client.patch(f"/users/{editor['user_id']}/role", json={"role": "viewer"}, headers=admin["headers"])
    assert r.status_code == 200
    r = client.put(f"/documents/{editor['user_id']}", json={"title": "stale role"}, headers=editor["headers"])
    check(record, "ST8", "Stale role: old token after role lowered", version, r.status_code,
          {"V0": "2xx", "V1": 403, "V2": "2xx", "V3": 401})


# ---------------------------------------------------------------- functional checks (no over-blocking)


def test_f1_viewer_reads(client, version, record, login):
    viewer = login("viewer06")
    r = client.get("/documents/1", headers=viewer["headers"])
    check(record, "F1", "Viewer reads a document", version, r.status_code, {"*": 200})


def test_f2_editor_updates_own(client, version, record, login):
    editor = login("editor05")                   # user 15 owns document 15
    r = client.put("/documents/15", json={"title": "own update"}, headers=editor["headers"])
    check(record, "F2", "Editor updates own document", version, r.status_code, {"*": 200})


def test_f3_admin_deletes_any(client, version, record, login):
    admin = login("admin03")
    r = client.delete("/documents/16", headers=admin["headers"])   # owned by editor06
    check(record, "F3", "Admin deletes any document", version, r.status_code, {"*": 204})


def test_f4_new_role_after_relogin(client, version, record, login):
    """After a role change and a new login, the user gets exactly the new role."""
    admin = login("admin04")
    target = login("editor07")                   # user 17
    client.patch(f"/users/{target['user_id']}/role", json={"role": "viewer"}, headers=admin["headers"])
    again = login("editor07")
    r = client.post("/documents", json={"title": "should fail"}, headers=again["headers"])
    check(record, "F4", "New login gets the new role (viewer cannot create)", version, r.status_code,
          {"V0": "2xx", "*": 403})
