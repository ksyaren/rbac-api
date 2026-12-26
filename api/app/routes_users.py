import asyncpg
from fastapi import APIRouter, Depends, HTTPException

from . import db
from .config import settings
from .rbac import AuthContext, require
from .schemas import RoleChange, UserCreate, UserOut
from .security import hash_password, token_versions

router = APIRouter(prefix="/users", tags=["users"])


@router.post("", response_model=UserOut, status_code=201)
async def create_user(body: UserCreate, ctx: AuthContext = Depends(require("users:create"))):
    password_hash = await hash_password(body.password)
    try:
        row = await db.pool().fetchrow(
            """INSERT INTO users (username, password_hash, role_id)
               SELECT $1, $2, id FROM roles WHERE name = $3
               RETURNING id, username""",
            body.username, password_hash, body.role,
        )
    except asyncpg.UniqueViolationError:
        raise HTTPException(status_code=409, detail="username already exists")
    return UserOut(id=row["id"], username=row["username"], role=body.role)


@router.patch("/{user_id}/role", response_model=UserOut)
async def change_role(user_id: int, body: RoleChange, ctx: AuthContext = Depends(require("users:change_role"))):
    row = await db.pool().fetchrow(
        """UPDATE users SET role_id = (SELECT id FROM roles WHERE name = $2)
           WHERE id = $1 RETURNING id, username""",
        user_id, body.role,
    )
    if row is None:
        raise HTTPException(status_code=404, detail="user not found")
    if settings.rbac_version == "V3":
        token_versions.bump(user_id)   # old tokens of this user now fail the JWT check (401)
    return UserOut(id=row["id"], username=row["username"], role=body.role)
