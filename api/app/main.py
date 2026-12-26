"""Document Management API with RBAC. The version (V0-V3) is chosen with RBAC_VERSION."""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from . import db
from .config import settings
from .routes_auth import router as auth_router
from .routes_documents import router as documents_router
from .routes_users import router as users_router
from .timing import ProcessTimeMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.open_pool()
    yield
    await db.close_pool()


app = FastAPI(
    title="RBAC Document Management API",
    version="1.0.0",
    description=f"Running as {settings.rbac_version}",
    lifespan=lifespan,
)
app.add_middleware(ProcessTimeMiddleware)

app.include_router(auth_router)
app.include_router(documents_router)
app.include_router(users_router)


@app.get("/health", tags=["meta"])
async def health():
    return {"status": "ok", "version": settings.rbac_version}
