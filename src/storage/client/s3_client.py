from io import BytesIO
from typing import Any

import boto3
import pandas as pd
from botocore.exceptions import ClientError
from storage.client.csv_client import CsvClient


class S3Client:
    def __init__(self, bucket: str) -> None:
        self.bucket = bucket
        self.client = boto3.client("s3")

    def write_csv(self, data: Any, key: str) -> None:
        content = (
            CsvClient.to_dataframe(data)
            .to_csv(index=False, lineterminator="\n")
            .encode("utf-8")
        )
        self.client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=content,
            ContentType="text/csv; charset=utf-8",
        )

    def read_csv(self, key: str) -> pd.DataFrame | None:
        """Returns None if the object does not exist or is empty."""
        try:
            response = self.client.get_object(Bucket=self.bucket, Key=key)
        except ClientError as error:
            if error.response["Error"]["Code"] == "NoSuchKey":
                return None
            raise

        body = response["Body"]
        try:
            return CsvClient.read(BytesIO(body.read()))
        finally:
            body.close()
