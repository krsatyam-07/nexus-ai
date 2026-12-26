"""Amazon S3 client — upload, download, delete, presigned URLs."""
import logging
import boto3
from app.core.config import settings

logger = logging.getLogger(__name__)


class S3Service:
    def __init__(self) -> None:
        self._client = boto3.client("s3", region_name=settings.aws_region)
        self.bucket = settings.s3_bucket

    async def upload_bytes(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        self._client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=data,
            ContentType=content_type,
        )
        logger.debug("Uploaded s3://%s/%s", self.bucket, key)
        return key

    async def upload_text(self, key: str, text: str) -> str:
        return await self.upload_bytes(key, text.encode("utf-8"), content_type="text/plain")

    async def upload_json(self, key: str, data: dict) -> str:
        import json
        return await self.upload_bytes(key, json.dumps(data).encode(), content_type="application/json")

    async def download_bytes(self, key: str) -> bytes:
        response = self._client.get_object(Bucket=self.bucket, Key=key)
        return response["Body"].read()

    async def download_text(self, key: str) -> str:
        data = await self.download_bytes(key)
        return data.decode("utf-8")

    async def delete_object(self, key: str) -> None:
        self._client.delete_object(Bucket=self.bucket, Key=key)
        logger.debug("Deleted s3://%s/%s", self.bucket, key)

    def presigned_download_url(self, key: str, expires_in: int = 3600) -> str:
        return self._client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": key},
            ExpiresIn=expires_in,
        )

    def presigned_upload_url(self, key: str, content_type: str, expires_in: int = 900) -> str:
        return self._client.generate_presigned_url(
            "put_object",
            Params={"Bucket": self.bucket, "Key": key, "ContentType": content_type},
            ExpiresIn=expires_in,
        )
