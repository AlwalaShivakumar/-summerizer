from __future__ import annotations

from typing import Any

import boto3

from app.core.config import get_settings


def _client():
    s = get_settings()
    return boto3.client(
        "s3",
        endpoint_url=s.s3_endpoint,
        aws_access_key_id=s.s3_access_key_id,
        aws_secret_access_key=s.s3_secret_access_key,
        region_name=s.s3_region,
    )


def create_multipart_upload(*, object_key: str, content_type: str) -> str:
    s = get_settings()
    cli = _client()
    resp = cli.create_multipart_upload(Bucket=s.s3_bucket, Key=object_key, ContentType=content_type)
    return resp["UploadId"]


def presign_upload_part(*, object_key: str, upload_id: str, part_number: int, expires_seconds: int = 900) -> str:
    s = get_settings()
    cli = _client()
    return cli.generate_presigned_url(
        ClientMethod="upload_part",
        Params={"Bucket": s.s3_bucket, "Key": object_key, "UploadId": upload_id, "PartNumber": part_number},
        ExpiresIn=expires_seconds,
    )


def complete_multipart_upload(*, object_key: str, upload_id: str, parts: list[dict[str, Any]]):
    s = get_settings()
    cli = _client()
    # parts format: [{"PartNumber": 1, "ETag": "..."}, ...]
    cli.complete_multipart_upload(
        Bucket=s.s3_bucket,
        Key=object_key,
        UploadId=upload_id,
        MultipartUpload={"Parts": parts},
    )


def download_to_file(*, object_key: str, local_path: str) -> None:
    s = get_settings()
    cli = _client()
    cli.download_file(s.s3_bucket, object_key, local_path)


def upload_file(*, local_path: str, object_key: str, content_type: str):
    s = get_settings()
    cli = _client()
    cli.upload_file(local_path, s.s3_bucket, object_key, ExtraArgs={"ContentType": content_type})


def presign_get(object_key: str, expires_seconds: int = 3600) -> str:
    s = get_settings()
    cli = _client()
    return cli.generate_presigned_url(
        ClientMethod="get_object",
        Params={"Bucket": s.s3_bucket, "Key": object_key},
        ExpiresIn=expires_seconds,
    )
