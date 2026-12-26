from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Role = Literal["admin", "editor", "viewer"]


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user_id: int
    role: Role


class DocumentIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(default="", max_length=20000)


class DocumentSummary(BaseModel):
    id: int
    title: str
    owner_id: int
    updated_at: datetime


class Document(DocumentSummary):
    content: str
    created_at: datetime


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=64, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(min_length=8, max_length=128)
    role: Role


class RoleChange(BaseModel):
    role: Role


class UserOut(BaseModel):
    id: int
    username: str
    role: Role
