"""Amazon SQS client — send and receive messages."""
import json
import logging
import boto3
from app.core.config import settings

logger = logging.getLogger(__name__)


class SQSService:
    def __init__(self) -> None:
        self._client = boto3.client("sqs", region_name=settings.aws_region)
        self.queue_url = settings.sqs_queue_url

    async def send_message(self, body: dict, delay_seconds: int = 0) -> str:
        response = self._client.send_message(
            QueueUrl=self.queue_url,
            MessageBody=json.dumps(body),
            DelaySeconds=delay_seconds,
        )
        msg_id = response["MessageId"]
        logger.debug("Sent SQS message: %s", msg_id)
        return msg_id

    def receive_messages(self, max_messages: int = 1, wait_seconds: int = 20) -> list[dict]:
        response = self._client.receive_message(
            QueueUrl=self.queue_url,
            MaxNumberOfMessages=max_messages,
            WaitTimeSeconds=wait_seconds,
            AttributeNames=["All"],
        )
        return response.get("Messages", [])

    def delete_message(self, receipt_handle: str) -> None:
        self._client.delete_message(
            QueueUrl=self.queue_url,
            ReceiptHandle=receipt_handle,
        )
