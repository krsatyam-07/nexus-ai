"""NexusAI MCP Server — exposes knowledge base tools to AI agents."""
import asyncio
import json
import logging
import os
import httpx
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

logger = logging.getLogger(__name__)

BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000")
app = Server("nexus-ai-mcp")


@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="search_knowledge_base",
            description="Search documents in a project knowledge base using semantic search.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The search query"},
                    "project_id": {"type": "string", "description": "Project ID to search in"},
                    "top_k": {"type": "integer", "default": 5},
                },
                "required": ["query", "project_id"],
            },
        ),
        types.Tool(
            name="list_project_documents",
            description="List all documents in a project.",
            inputSchema={
                "type": "object",
                "properties": {
                    "project_id": {"type": "string"},
                },
                "required": ["project_id"],
            },
        ),
        types.Tool(
            name="get_document_details",
            description="Get metadata and status of a specific document.",
            inputSchema={
                "type": "object",
                "properties": {
                    "document_id": {"type": "string"},
                },
                "required": ["document_id"],
            },
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    async with httpx.AsyncClient(base_url=BACKEND_URL, timeout=30) as client:
        if name == "search_knowledge_base":
            resp = await client.post(
                "/api/v1/rag/query",
                json={
                    "query": arguments["query"],
                    "project_id": arguments["project_id"],
                    "top_k": arguments.get("top_k", 5),
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return [types.TextContent(type="text", text=json.dumps(data))]

        elif name == "list_project_documents":
            resp = await client.get(f"/api/v1/projects/{arguments['project_id']}/documents")
            resp.raise_for_status()
            return [types.TextContent(type="text", text=json.dumps(resp.json()))]

        elif name == "get_document_details":
            resp = await client.get(f"/api/v1/documents/{arguments['document_id']}")
            resp.raise_for_status()
            return [types.TextContent(type="text", text=json.dumps(resp.json()))]

        else:
            return [types.TextContent(type="text", text=f"Unknown tool: {name}")]


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
