from pathlib import Path

from common.types.exception import MyValueError
from storage.client.local_client import LocalClient
from storage.client.s3_client import S3Client
from storage.client.storage_client import ClientType, StorageClient


class StorageFactory:
    @staticmethod
    def create(
        client_type: ClientType,
        local_dir: str | Path | None = None,
        s3_bucket: str | None = None,
    ) -> StorageClient:
        if client_type == ClientType.LOCAL:
            if not local_dir:
                raise MyValueError(
                    "A data directory must be configured for local storage.",
                    local_dir=local_dir,
                )
            return LocalClient(data_dir=local_dir)

        if client_type == ClientType.S3:
            if not s3_bucket:
                raise MyValueError(
                    "An S3 bucket must be configured for S3 storage.",
                    s3_bucket=s3_bucket,
                )
            return S3Client(s3_bucket=s3_bucket)

        raise NotImplementedError(f"Client type {client_type} is not implemented.")
