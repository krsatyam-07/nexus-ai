"""RAG retrieval: embed query → vector search → assemble context → LLM."""
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.services.bedrock import BedrockService
from app.schemas.schemas import RAGQueryResponse

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a helpful assistant that answers questions based strictly on the provided context.
Always cite your sources using [Source: filename, chunk N] notation.
If the context does not contain the answer, say so explicitly — do not hallucinate."""


class RAGRetriever:
    def __init__(self) -> None:
        self.bedrock = BedrockService()

    async def _search(
        self, query_embedding: list[float], project_id: str, top_k: int, db: AsyncSession
    ) -> list[dict]:
        """pgvector cosine similarity search."""
        sql = text("""
            SELECT
                dc.id,
                dc.content,
                dc.chunk_index,
                dc.metadata,
                d.filename,
                1 - (dc.embedding <=> CAST(:embedding AS vector)) AS score
            FROM document_chunks dc
            JOIN documents d ON d.id = dc.document_id
            WHERE dc.project_id = :project_id
            ORDER BY dc.embedding <=> CAST(:embedding AS vector)
            LIMIT :top_k
        """)
        result = await db.execute(
            sql,
            {"embedding": str(query_embedding), "project_id": project_id, "top_k": top_k},
        )
        rows = result.fetchall()
        return [
            {
                "id": r.id,
                "content": r.content,
                "filename": r.filename,
                "chunk_index": r.chunk_index,
                "score": float(r.score),
            }
            for r in rows
        ]

    async def query(
        self, query: str, project_id: str, top_k: int, db: AsyncSession
    ) -> RAGQueryResponse:
        # Embed the query
        query_embedding = await self.bedrock.embed(query)

        # Retrieve relevant chunks
        chunks = await self._search(query_embedding, project_id, top_k, db)
        if not chunks:
            return RAGQueryResponse(
                answer="No relevant documents found in this knowledge base.",
                sources=[],
                input_tokens=0,
                output_tokens=0,
            )

        # Build context
        context_parts = [
            f"[Source: {c['filename']}, chunk {c['chunk_index']}]\n{c['content']}"
            for c in chunks
        ]
        context = "\n\n---\n\n".join(context_parts)

        messages = [
            {
                "role": "user",
                "content": f"Context:\n{context}\n\nQuestion: {query}",
            }
        ]

        response = await self.bedrock.chat(messages, system=SYSTEM_PROMPT)

        return RAGQueryResponse(
            answer=response["content"],
            sources=[{"filename": c["filename"], "chunk": c["chunk_index"], "score": c["score"]} for c in chunks],
            input_tokens=response["input_tokens"],
            output_tokens=response["output_tokens"],
        )
