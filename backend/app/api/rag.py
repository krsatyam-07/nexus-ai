import logging
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.engine import get_db
from app.auth.cognito import CurrentUser, get_current_user
from app.models.models import Document, IngestionStatus
from app.schemas.schemas import DocumentOut, RAGQueryRequest, RAGQueryResponse
from app.services.s3 import S3Service
from app.services.sqs import SQSService
from app.rag.retrieval import RAGRetriever

logger = logging.getLogger(__name__)
router = APIRouter()
s3 = S3Service()
sqs = SQSService()
retriever = RAGRetriever()

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB


@router.post("/documents", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    project_id: str,
    file: UploadFile = File(...),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Document:
    # Validate extension
    import os
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"File type {ext} not allowed")

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File exceeds 50 MB limit")

    # Upload to S3
    s3_key = f"projects/{project_id}/documents/{file.filename}"
    await s3.upload_bytes(s3_key, content, content_type=file.content_type or "application/octet-stream")

    # Create DB record
    doc = Document(
        project_id=project_id,
        filename=file.filename or "unknown",
        s3_key=s3_key,
        content_type=file.content_type or "",
        file_size_bytes=len(content),
        status=IngestionStatus.pending,
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)

    # Queue ingestion job
    await sqs.send_message({
        "job_type": "ingest_document",
        "document_id": doc.id,
        "project_id": project_id,
        "s3_key": s3_key,
    })

    logger.info("Document queued for ingestion: %s", doc.id)
    return doc


@router.get("/projects/{project_id}/documents", response_model=list[DocumentOut])
async def list_documents(
    project_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[Document]:
    result = await db.execute(
        select(Document)
        .where(Document.project_id == project_id)
        .order_by(Document.uploaded_at.desc())
    )
    return list(result.scalars().all())


@router.get("/documents/{document_id}", response_model=DocumentOut)
async def get_document(
    document_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Document:
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    await s3.delete_object(doc.s3_key)
    await db.delete(doc)
    await db.commit()


@router.post("/rag/query", response_model=RAGQueryResponse)
async def rag_query(
    body: RAGQueryRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RAGQueryResponse:
    return await retriever.query(
        query=body.query,
        project_id=body.project_id,
        top_k=body.top_k,
        db=db,
    )
