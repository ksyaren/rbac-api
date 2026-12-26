"""Step 4: document service. Update and delete check ownership (FR4).

The ownership rule is put into the UPDATE/DELETE statement itself, so a successful
request costs one query in every version; the extra lookup (404 vs 403) runs only when
nothing was changed.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response

from . import audit, db
from .rbac import AuthContext, require
from .schemas import Document, DocumentIn, DocumentSummary

router = APIRouter(prefix="/documents", tags=["documents"])

DOC_COLUMNS = "id, title, content, owner_id, created_at, updated_at"


async def _owner_or_404(doc_id: int) -> int:
    owner = await db.pool().fetchval("SELECT owner_id FROM documents WHERE id = $1", doc_id)
    if owner is None:
        raise HTTPException(status_code=404, detail="document not found")
    return owner


@router.get("", response_model=list[DocumentSummary])
async def list_documents(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0, le=100000),
    ctx: AuthContext = Depends(require("documents:list")),
):
    rows = await db.pool().fetch(
        "SELECT id, title, owner_id, updated_at FROM documents ORDER BY id DESC LIMIT $1 OFFSET $2",
        limit, offset,
    )
    return [dict(r) for r in rows]


@router.get("/{doc_id}", response_model=Document)
async def read_document(doc_id: int, ctx: AuthContext = Depends(require("documents:read"))):
    row = await db.pool().fetchrow(f"SELECT {DOC_COLUMNS} FROM documents WHERE id = $1", doc_id)
    if row is None:
        raise HTTPException(status_code=404, detail="document not found")
    return dict(row)


@router.post("", response_model=Document, status_code=201)
async def create_document(body: DocumentIn, ctx: AuthContext = Depends(require("documents:create"))):
    row = await db.pool().fetchrow(
        f"INSERT INTO documents (title, content, owner_id) VALUES ($1, $2, $3) RETURNING {DOC_COLUMNS}",
        body.title, body.content, ctx.user_id,
    )
    return dict(row)


@router.put("/{doc_id}", response_model=Document)
async def update_document(
    doc_id: int, body: DocumentIn, request: Request,
    ctx: AuthContext = Depends(require("documents:update")),
):
    any_owner = ctx.can("documents:update_any")   # always True in V0
    row = await db.pool().fetchrow(
        f"""UPDATE documents SET title = $2, content = $3, updated_at = now()
            WHERE id = $1 AND ($4 OR owner_id = $5) RETURNING {DOC_COLUMNS}""",
        doc_id, body.title, body.content, any_owner, ctx.user_id,
    )
    if row is None:
        await _owner_or_404(doc_id)
        audit.log_denied(request, 403, "not the owner of the document", ctx.user_id, ctx.username)
        raise HTTPException(status_code=403, detail="forbidden")
    return dict(row)


@router.delete("/{doc_id}", status_code=204)
async def delete_document(
    doc_id: int, request: Request,
    ctx: AuthContext = Depends(require("documents:delete")),
):
    any_owner = ctx.can("documents:delete_any")
    deleted = await db.pool().fetchval(
        "DELETE FROM documents WHERE id = $1 AND ($2 OR owner_id = $3) RETURNING id",
        doc_id, any_owner, ctx.user_id,
    )
    if deleted is None:
        await _owner_or_404(doc_id)
        audit.log_denied(request, 403, "not the owner of the document", ctx.user_id, ctx.username)
        raise HTTPException(status_code=403, detail="forbidden")
    return Response(status_code=204)
