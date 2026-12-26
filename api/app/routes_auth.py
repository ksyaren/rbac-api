from fastapi import APIRouter, HTTPException, Request

from . import audit, db
from .schemas import LoginRequest, TokenResponse
from .security import DUMMY_HASH, create_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])

LOGIN_QUERY = """
SELECT u.id, u.username, u.password_hash, r.name AS role
FROM users u JOIN roles r ON r.id = u.role_id
WHERE u.username = $1
"""


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, request: Request) -> TokenResponse:
    row = await db.pool().fetchrow(LOGIN_QUERY, body.username)
    ok = await verify_password(body.password, row["password_hash"] if row else DUMMY_HASH)
    if row is None or not ok:
        audit.log_denied(request, 401, "bad credentials", None, body.username)
        raise HTTPException(status_code=401, detail="bad credentials",
                            headers={"WWW-Authenticate": "Bearer"})
    token, expires_in = create_access_token(row["id"], row["username"], row["role"])
    return TokenResponse(access_token=token, expires_in=expires_in, user_id=row["id"], role=row["role"])
