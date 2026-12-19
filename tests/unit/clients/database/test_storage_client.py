from dataclasses import dataclass
from io import BytesIO
from unittest.mock import patch

import boto3
import pandas as pd
import pytest
from botocore.exceptions import ClientError
from botocore.response import StreamingBody
from botocore.stub import Stubber
from storage.client.storage_client import ClientType, FileType
from storage.client.storage_factory import StorageFactory


@dataclass
class Item:
    name: str
    quantity: int


def map_item(row: pd.Series) -> Item:
    return Item(row["name"], row["quantity"])


@pytest.fixture
def s3():
    client = boto3.client(
        "s3",
        region_name="us-east-1",
        aws_access_key_id="testing",
        aws_secret_access_key="testing",
    )
    with (
        Stubber(client) as stubber,
        patch(
            "storage.client.s3_client.boto3.client", return_value=client
        ) as boto_client,
    ):
        yield stubber
        boto_client.assert_called_once_with("s3")
        stubber.assert_no_pending_responses()


def test_s3_saves_and_loads_csv_rows(s3, tmp_path):
    storage = StorageFactory.create(ClientType.S3, tmp_path, s3_bucket="test-bucket")
    content = b"name,quantity\napple,2\n"
    s3.add_response(
        "put_object",
        {},
        {
            "Bucket": "test-bucket",
            "Key": "nested/items.csv",
            "Body": content,
            "ContentType": "text/csv; charset=utf-8",
        },
    )
    s3.add_response(
        "get_object",
        {"Body": StreamingBody(BytesIO(content), len(content))},
        {"Bucket": "test-bucket", "Key": "nested/items.csv"},
    )

    storage.save_data([Item("apple", 2)], "nested/items.csv")
    assert storage.get_data("nested/items.csv", map_item) == [Item("apple", 2)]
    assert not (tmp_path / "nested").exists()


def test_s3_missing_and_empty_objects_load_as_empty(s3):
    storage = StorageFactory.create(ClientType.S3, s3_bucket="test-bucket")
    s3.add_client_error(
        "get_object",
        service_error_code="NoSuchKey",
        http_status_code=404,
        expected_params={"Bucket": "test-bucket", "Key": "missing.csv"},
    )
    s3.add_response(
        "get_object",
        {"Body": StreamingBody(BytesIO(b""), 0)},
        {"Bucket": "test-bucket", "Key": "empty.csv"},
    )
    assert storage.get_data("missing.csv", map_item) == []
    assert storage.get_data("empty.csv", map_item) == []


@pytest.mark.parametrize("error_code", ["AccessDenied", "NoSuchBucket"])
def test_s3_errors_propagate(s3, error_code):
    storage = StorageFactory.create(ClientType.S3, s3_bucket="test-bucket")
    s3.add_client_error(
        "get_object",
        service_error_code=error_code,
        expected_params={"Bucket": "test-bucket", "Key": "items.csv"},
    )
    with pytest.raises(ClientError, match=error_code):
        storage.get_data("items.csv", map_item)


def test_s3_requires_bucket():
    with pytest.raises(ValueError, match="bucket"):
        StorageFactory.create(ClientType.S3)


def test_local_csv_and_txt_behavior(tmp_path):
    storage = StorageFactory.create(ClientType.LOCAL, tmp_path)
    storage.save_data([Item("apple", 2)], "nested/items.csv")
    assert storage.get_data("nested/items.csv", map_item) == [Item("apple", 2)]
    assert storage.get_data("missing.csv", map_item) == []
    storage.save_data([], "empty.csv")
    assert storage.get_data("empty.csv", map_item) == []
    storage.save_data("hello", "nested/note.txt", FileType.TXT)
    assert (tmp_path / "nested" / "note.txt").read_text() == "hello"
    with pytest.raises(NotImplementedError):
        storage.get_data("nested/note.txt", map_item, FileType.TXT)
