"""NexusAI MCP Server — exposes knowledge base tools to AI agents."""

import json
import logging
import os

import httpx
from mcp.server.fastmcp import FastMCP

logger = logging.getLogger(__name__)

BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000")

# Initialize FastMCP server
mcp = FastMCP("nexus-ai-mcp")


# Tools

@mcp.tool()
async def search_knowledge_base(query: str, project_id: str, top_k: int = 5) -> str:
    """Search documents in a project knowledge base using semantic search."""
    async with httpx.AsyncClient(base_url=BACKEND_URL, timeout=30) as client:
        response = await client.post(
            "/api/v1/rag/query",
            json={
                "query": query,
                "project_id": project_id,
                "top_k": top_k,
            },
        )
        response.raise_for_status()
        return json.dumps(response.json())


@mcp.tool()
async def list_project_documents(project_id: str) -> str:
    """List all documents in a project."""
    async with httpx.AsyncClient(base_url=BACKEND_URL, timeout=30) as client:
        response = await client.get(f"/api/v1/projects/{project_id}/documents")
        response.raise_for_status()
        return json.dumps(response.json())


@mcp.tool()
async def get_document_details(document_id: str) -> str:
    """Get metadata and status of a specific document."""
    async with httpx.AsyncClient(base_url=BACKEND_URL, timeout=30) as client:
        response = await client.get(f"/api/v1/documents/{document_id}")
        response.raise_for_status()
        return json.dumps(response.json())

# Startup

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    # FastMCP provides a built-in run method that handles stdio transport automatically
    mcp.run(transport="stdio")