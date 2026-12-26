"""Document ingestion pipeline: extract → chunk → embed → store."""
import io
import logging
from typing import Generator
import fitz  # PyMuPDF
import docx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.models import Document, DocumentChunk, IngestionStatus
from app.services.bedrock import BedrockService
from app.services.s3 import S3Service

logger = logging.getLogger(__name__)

CHUNK_SIZE = 800        # characters per chunk
CHUNK_OVERLAP = 150     # overlap between chunks
EMBED_BATCH = 10        # chunks per embedding batch


def _extract_text(content: bytes, content_type: str, filename: str) -> str:
    ext = filename.rsplit(".", 1)[-1].lower()

    if ext == "pdf" or "pdf" in content_type:
        doc = fitz.open(stream=content, filetype="pdf")
        return "\n".join(page.get_text() for page in doc)

    if ext == "docx" or "docx" in content_type:
        doc_obj = docx.Document(io.BytesIO(content))
        return "\n".join(p.text for p in doc_obj.paragraphs if p.text.strip())

    # Plain text
    return content.decode("utf-8", errors="replace")


def _chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start += chunk_size - overlap
    return chunks


class DocumentIngestor:
    def __init__(self) -> None:
        self.bedrock = BedrockService()
        self.s3 = S3Service()

    async def ingest(self, document_id: str, project_id: str, s3_key: str, db: AsyncSession) -> int:
        # Update status to processing
        result = await db.execute(select(Document).where(Document.id == document_id))
        doc = result.scalar_one_or_none()
        if not doc:
            raise ValueError(f"Document {document_id} not found")

        doc.status = IngestionStatus.processing
        await db.commit()

        try:
            # Download from S3
            content = await self.s3.download_bytes(s3_key)
            text = _extract_text(content, doc.content_type, doc.filename)

            if not text.strip():
                raise ValueError("No text could be extracted from document")

            # Chunk
            chunks = _chunk_text(text)
            logger.info("Document %s: extracted %d chunks", document_id, len(chunks))

            # Embed and store in batches
            for i in range(0, len(chunks), EMBED_BATCH):
                batch = chunks[i : i + EMBED_BATCH]
                embeddings = await self.bedrock.embed_batch(batch)

                for j, (chunk_text, embedding) in enumerate(zip(batch, embeddings)):
                    db.add(DocumentChunk(
                        document_id=document_id,
                        project_id=project_id,
                        chunk_index=i + j,
                        content=chunk_text,
                        embedding=embedding,
                        metadata_={"source": doc.filename, "chunk": i + j},
                    ))
                await db.flush()

            doc.status = IngestionStatus.completed
            doc.chunk_count = len(chunks)
            await db.commit()
            logger.info("Ingestion complete: document %s, %d chunks", document_id, len(chunks))
            return len(chunks)

        except Exception as exc:
            logger.exception("Ingestion failed for document %s", document_id)
            doc.status = IngestionStatus.failed
            doc.error_message = str(exc)
            await db.commit()
            raise
