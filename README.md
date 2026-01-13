# text-segment-agent

Process docs from S3, segment with an LLM, write strict JSON to S3, and emit events to Redpanda.

## Quick start

```bash
cp .env.example .env           # fill credentials
make compose-up                # start Redpanda at localhost:19092
make install                   # venv + deps
make run-worker                # process a batch
```

Outputs are written to `s3://soniqx-stg-segment/{kind}/{basename}.json`.

## Layout
- `agents/worker.py` – async orchestrator (list → process concurrently).
- `capabilities/` – S3 I/O, Redpanda reporter, segmentation agent.
- `models/schemas.py` – strict Pydantic models for CV/Job JSON.
