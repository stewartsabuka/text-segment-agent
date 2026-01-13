import os
import boto3
from typing import Tuple, List

s3 = boto3.client("s3")

def get_file_keys_from_s3(bucket: str) -> Tuple[List[str], List[str]]:
    jobs: List[str] = []
    cvs: List[str] = []
    prefix = os.getenv("INPUT_PREFIX", "incoming/")

    paginator = s3.get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        for obj in page.get("Contents", []):
            key = obj["Key"]
            if key.endswith("/"):
                continue
            if "job/" in key:
                jobs.append(key)
                print(f"🔍 Found job file: s3://{bucket}/{key}")
            if "cv/" in key:
                cvs.append(key)
                print(f"🔍 Found cv file: s3://{bucket}/{key}")

    print(f"✅ got {len(jobs)} jobs and {len(cvs)} cvs from bucket {bucket}")
    return jobs, cvs
