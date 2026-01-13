import os, asyncio, logging, boto3
from dotenv import load_dotenv
from pyasn1_modules.rfc4683 import id_regEPEPSI

from capabilities.list_files import get_file_keys_from_s3
from capabilities.s3_io import get_object_text, put_result, move_to_archive, is_already_processed
from capabilities.reporter import emit, flush as reporter_flush
from capabilities.segmenter import segment_with_agent

load_dotenv()

MAX_CONCURRENCY = int(os.getenv("MAX_CONCURRENCY", "32"))
INPUT_BUCKET = os.getenv("INPUT_BUCKET", "soniqx-stg-extract")
RUN_FOREVER = os.getenv("RUN_FOREVER", "false").lower() == "true"
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "60"))

s3 = boto3.client("s3")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

def extract_id(filename: str) -> str:
    after_slash = filename.split('/')[-1]
    result = after_slash.split('.')[0]
    return result

async def process_key(key: str):
    kind = "cv" if "/cv/" in key else "job"
    try:
        text = await asyncio.to_thread(get_object_text, key)
        result = await segment_with_agent(kind, text)
        await asyncio.to_thread(put_result, kind, key, result)

        # Move processed source to archive within the same bucket
        await asyncio.to_thread(move_to_archive, key)
        idr = extract_id(key)
        emit({"id": idr, "file": key, "status": "SUCCEEDED", "content": kind,
         "process": "text-segmentation", "msg": ""})
    except Exception as e:
        logging.exception("Failed processing %s", key)
        idr = extract_id(key)
        emit({"id": idr, "file": key, "status": "FAILED", "content": kind,
              "process": "text-segmentation", "msg": str(e)})

async def run_batch():
    jobs, cvs = get_file_keys_from_s3(INPUT_BUCKET)
    keys = jobs + cvs
    logging.info("Discovered %d keys (jobs=%d, cvs=%d)", len(keys), len(jobs), len(cvs))

    sem = asyncio.Semaphore(MAX_CONCURRENCY)
    async def worker(k: str):
        async with sem:
            await process_key(k)

    await asyncio.gather(*(worker(k) for k in keys))

async def entry():
    try:
        if RUN_FOREVER:
            while True:
                await run_batch()
                # optional: flush per batch in long-running mode
                reporter_flush(2.0)
                await asyncio.sleep(POLL_INTERVAL)
        else:
            await run_batch()
    finally:
        # on shutdown, block until outstanding messages are delivered
        reporter_flush(10.0)

if __name__ == "__main__":
    asyncio.run(entry())
