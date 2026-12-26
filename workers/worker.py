"""SQS consumer worker — polls for jobs and processes them."""
import asyncio
import json
import logging
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.core.config import settings
from app.core.logging import setup_logging
from app.db.engine import AsyncSessionLocal
from app.rag.ingest import DocumentIngestor
from app.services.sqs import SQSService

setup_logging()
logger = logging.getLogger(__name__)

sqs = SQSService()
ingestor = DocumentIngestor()

POLL_INTERVAL = 5  # seconds between empty-queue polls


async def handle_message(body: dict) -> None:
    job_type = body.get("job_type")

    if job_type == "ingest_document":
        document_id = body["document_id"]
        project_id = body["project_id"]
        s3_key = body["s3_key"]
        logger.info("Ingesting document %s", document_id)
        async with AsyncSessionLocal() as db:
            await ingestor.ingest(document_id, project_id, s3_key, db)

    else:
        logger.warning("Unknown job type: %s", job_type)


async def run_worker() -> None:
    logger.info("Worker started — polling SQS queue")
    while True:
        messages = sqs.receive_messages(max_messages=5, wait_seconds=20)

        if not messages:
            await asyncio.sleep(POLL_INTERVAL)
            continue

        for msg in messages:
            receipt = msg["ReceiptHandle"]
            try:
                body = json.loads(msg["Body"])
                await handle_message(body)
                sqs.delete_message(receipt)
                logger.info("Message processed and deleted")
            except Exception:
                logger.exception("Failed to process message — leaving in queue for retry")


if __name__ == "__main__":
    asyncio.run(run_worker())
