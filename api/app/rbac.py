"""Step 3 of the request flow: RBAC check ("may this role call this endpoint?").

* V0: skipped (no access control, only login).
* V1: the user's role is read from the database on every request.
* V2, V3: the role is read from the signed token.

All versions that check use the same in-memory permission table below, so the only
difference between V1 and V2 is where the role comes from. A denied request returns 403.
"""
from dataclasses import dataclass
from typing import Optional

from fastapi import Depends, HTTPException, Request

from . import audit, db
from .config import settings
from .security import Principal, get_current_user

# RBAC policy (proposal Section 2). "*_any" = may act on documents owned by others.
PERMISSIONS: dict[str, frozenset[str]] = {
    "admin": frozenset({
        "documents:list", "documents:read", "documents:create",
        "documents:update", "documents:delete",
        "documents:update_any", "documents:delete_any",
        "users:create", "users:change_role",
    }),
    "editor": frozenset({
        "documents:list", "documents:read", "documents:create",
        "documents:update", "documents:delete",   # own documents only (FR4)
    }),
    "viewer": frozenset({"documents:list", "documents:read"}),
}
ROLES = tuple(PERMISSIONS)

ROLE_QUERY = "SELECT r.name FROM users u JOIN roles r ON r.id = u.role_id WHERE u.id = $1"


@dataclass(frozen=True)
class AuthContext:
    user_id: int
    username: str
    role: Optional[str]          # None in V0 (no RBAC)

    def can(self, permission: str) -> bool:
        if settings.rbac_version == "V0":
            return True
        return permission in PERMISSIONS.get(self.role or "", frozenset())


def require(permission: str):
    async def dependency(request: Request, principal: Principal = Depends(get_current_user)) -> AuthContext:
        version = settings.rbac_version
        if version == "V0":
            return AuthContext(principal.user_id, principal.username, None)

        if version == "V1":
            role = await db.pool().fetchval(ROLE_QUERY, principal.user_id)
            if role is None:  # user no longer exists
                audit.log_denied(request, 401, "unknown user", principal.user_id, principal.username)
                raise HTTPException(status_code=401, detail="unknown user",
                                    headers={"WWW-Authenticate": "Bearer"})
        else:  # V2, V3
            role = principal.token_role

        ctx = AuthContext(principal.user_id, principal.username, role)
        if not ctx.can(permission):
            audit.log_denied(request, 403, f"role '{role}' lacks '{permission}'",
                             principal.user_id, principal.username)
            raise HTTPException(status_code=403, detail="forbidden")
        return ctx

    return dependency
