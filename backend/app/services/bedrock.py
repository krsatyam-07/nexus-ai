"""Amazon Bedrock client — chat completion + embeddings."""
import json
import logging
import boto3
from tenacity import retry, stop_after_attempt, wait_exponential
from app.core.config import settings

logger = logging.getLogger(__name__)


class BedrockService:
    def __init__(self) -> None:
        self._client = boto3.client("bedrock-runtime", region_name=settings.aws_region)

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def chat(self, messages: list[dict], system: str = "") -> dict:
        """Invoke Claude via the Converse API."""
        body: dict = {"messages": messages}
        if system:
            body["system"] = [{"type": "text", "text": system}]

        response = self._client.converse(
            modelId=settings.bedrock_chat_model,
            messages=messages,
            inferenceConfig={"maxTokens": 4096, "temperature": 0.1},
            **({"system": [{"type": "text", "text": system}]} if system else {}),
        )

        content_block = response["output"]["message"]["content"][0]
        usage = response.get("usage", {})

        return {
            "content": content_block.get("text", ""),
            "input_tokens": usage.get("inputTokens", 0),
            "output_tokens": usage.get("outputTokens", 0),
        }

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def embed(self, text: str) -> list[float]:
        """Generate embeddings using Titan Embeddings V2."""
        body = json.dumps({"inputText": text, "dimensions": 1536, "normalize": True})
        response = self._client.invoke_model(
            modelId=settings.bedrock_embedding_model,
            contentType="application/json",
            accept="application/json",
            body=body,
        )
        result = json.loads(response["body"].read())
        return result["embedding"]

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Embed a list of texts sequentially (Titan has no batch API)."""
        embeddings = []
        for text in texts:
            embedding = await self.embed(text)
            embeddings.append(embedding)
        return embeddings
