"""Step 2 of the request flow: JWT check ("who are you?").

* V0, V1: the token carries only the user id and name.
* V2:     the token also carries the user's role.
* V3:     like V2, plus a token version. The server keeps the current version of every
          user in memory (TokenVersionTable). A role change increases it, so a token with
          an older version is rejected with 401 on its next request.

A missing, expired, changed (bad signature) or old-version token returns 401.
"""
import secrets
import time
from dataclasses import dataclass
from typing import Optional

import bcrypt
import jwt
from fastapi import HTTPException, Request
from starlette.concurrency import run_in_threadpool

from . import audit
from .config import settings

# ---------------------------------------------------------------- passwords (bcrypt)


async def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=settings.bcrypt_rounds)
    hashed = await run_in_threadpool(bcrypt.hashpw, password.encode(), salt)
    return hashed.decode()


async def verify_password(password: str, password_hash: str) -> bool:
    return await run_in_threadpool(bcrypt.checkpw, password.encode(), password_hash.encode())


# A real hash that is checked when the username does not exist, so a wrong username
# and a wrong password take about the same time.
DUMMY_HASH = bcrypt.hashpw(b"dummy-password", bcrypt.gensalt(rounds=settings.bcrypt_rounds)).decode()


# ---------------------------------------------------------------- V3 version table


class TokenVersionTable:
    """In-memory token versions (V3). Lost on restart: BOOT_EPOCH changes, so every
    token issued before the restart is rejected and all users must log in again."""

    def __init__(self) -> None:
        self.boot_epoch = secrets.token_hex(4)
        self._versions: dict[int, int] = {}

    def current(self, user_id: int) -> int:
        return self._versions.get(user_id, 0)

    def bump(self, user_id: int) -> int:
        new = self._versions.get(user_id, 0) + 1
        self._versions[user_id] = new
        return new

    def is_current(self, user_id: int, epoch: Optional[str], version: Optional[int]) -> bool:
        return epoch == self.boot_epoch and version == self._versions.get(user_id, 0)


token_versions = TokenVersionTable()


# ---------------------------------------------------------------- tokens


def create_access_token(user_id: int, username: str, role: str) -> tuple[str, int]:
    now = int(time.time())
    expires_in = settings.jwt_expire_minutes * 60
    claims: dict = {"sub": str(user_id), "name": username, "iat": now, "exp": now + expires_in}
    if settings.rbac_version in ("V2", "V3"):
        claims["role"] = role
    if settings.rbac_version == "V3":
        claims["ver"] = token_versions.current(user_id)
        claims["vep"] = token_versions.boot_epoch
    token = jwt.encode(claims, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, expires_in


@dataclass(frozen=True)
class Principal:
    user_id: int
    username: str
    token_role: Optional[str]  # only set in V2/V3 (role inside the token)


def _deny_401(request: Request, reason: str, user_id=None, username=None) -> HTTPException:
    audit.log_denied(request, 401, reason, user_id, username)
    return HTTPException(status_code=401, detail=reason, headers={"WWW-Authenticate": "Bearer"})


async def get_current_user(request: Request) -> Principal:
    auth = request.headers.get("authorization", "")
    scheme, _, token = auth.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise _deny_401(request, "missing token")

    try:
        claims = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],  # never accept "none" or other algorithms
            options={"require": ["exp", "sub", "iat"]},
        )
    except jwt.ExpiredSignatureError:
        raise _deny_401(request, "expired token")
    except jwt.InvalidTokenError:
        raise _deny_401(request, "invalid token")

    try:
        user_id = int(claims["sub"])
    except (TypeError, ValueError):
        raise _deny_401(request, "invalid token")
    username = str(claims.get("name", ""))

    token_role = None
    if settings.rbac_version in ("V2", "V3"):
        token_role = claims.get("role")
        if not isinstance(token_role, str):
            raise _deny_401(request, "invalid token", user_id, username)

    if settings.rbac_version == "V3":
        # The version check is part of the JWT check (step 2) -> 401, not 403.
        if not token_versions.is_current(user_id, claims.get("vep"), claims.get("ver")):
            raise _deny_401(request, "stale token version", user_id, username)

    return Principal(user_id=user_id, username=username, token_role=token_role)
