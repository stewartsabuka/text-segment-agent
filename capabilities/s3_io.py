import os, botocore, boto3, orjson
from typing import Dict

s3 = boto3.client("s3")

def get_object_text(key: str) -> str:
    bucket = os.getenv("INPUT_BUCKET")
    resp = s3.get_object(Bucket=bucket, Key=key)
    body = resp["Body"].read()
    return body.decode("utf-8", errors="replace")

def result_key_for(source_key: str, kind: str) -> str:
    base = source_key.rsplit("/", 1)[-1]
    base_no_ext = base.rsplit(".", 1)[0]
    return f"{kind}/{base_no_ext}.json"

def put_result(kind: str, source_key: str, payload: dict) -> str:
    out_bucket = os.getenv("OUTPUT_BUCKET")
    rkey = result_key_for(source_key, kind)
    s3.put_object(
        Bucket=out_bucket,
        Key=rkey,
        Body=orjson.dumps(payload),
        ContentType="application/json",
        Metadata={"source_key": source_key},
    )
    return rkey

def is_already_processed(kind: str, key: str) -> bool:
    out_bucket = os.getenv("OUTPUT_BUCKET")
    rkey = result_key_for(key, kind)
    try:
        s3.head_object(Bucket=out_bucket, Key=rkey)
        return True
    except botocore.exceptions.ClientError:
        return False

def archive_key_for(source_key: str) -> str:
    # Map "cv/... -> cv-archive/..." and "job/... -> job-archive/..."
    if source_key.startswith("cv/"):
        return "cv-archive/" + source_key[len("cv/"):]
    if source_key.startswith("job/"):
        return "job-archive/" + source_key[len("job/"):]
    # Fallback: generic archive/ prefix
    return "archive/" + source_key

def move_to_archive(key: str) -> str:
    """Move a processed source object to an archive prefix within the same INPUT bucket."""
    in_bucket = os.getenv("INPUT_BUCKET")
    dst_key = archive_key_for(key)
    # S3 "move" = copy then delete
    s3.copy_object(Bucket=in_bucket, Key=dst_key, CopySource={"Bucket": in_bucket, "Key": key})
    s3.delete_object(Bucket=in_bucket, Key=key)
    return dst_key
