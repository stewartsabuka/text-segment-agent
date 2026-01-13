import asyncio

import orjson
from pydantic_ai import Agent
from models.schemas import CvResult, JobResult

MAX_LLM_ATTEMPTS = 3

cv_agent = Agent(
    model="gpt-4o-mini",
    system_prompt=(
        "You convert raw CV text into STRICT JSON matching the provided schema.\n"
        "Output ONLY JSON. No markdown, no comments, no extra keys."
    ),
)

job_agent = Agent(
    model="gpt-4o-mini",
    system_prompt=(
        "You convert raw job description text into STRICT JSON matching the provided schema.\n"
        "Output ONLY JSON. No markdown, no comments, no extra keys.\n"
        "RULES:\n"
        "- The 'meta' object MUST contain ONLY 'application_deadline' and 'seniority_level' as strings.\n"
        "- Do NOT put 'certifications' or 'languages' under 'meta'.\n"
        "- Put certifications under 'requirements.certifications' (array of strings).\n"
        "- Natural languages (e.g., English, Finnish) are NOT a top-level field; if present, place them under 'requirements.soft_skills'.\n"
        "- Do not output any fields not present in the schema."
    ),
)

CV_SCHEMA_STR = orjson.dumps(CvResult.model_json_schema()).decode()
JOB_SCHEMA_STR = orjson.dumps(JobResult.model_json_schema()).decode()

async def _one_pass(agent: Agent, text: str, schema_str: str) -> dict:
    prompt = (
        "Use this JSON Schema to shape the output exactly. If a field is unknown, use an empty string or empty list.\n"
        f"JSON_SCHEMA: {schema_str}\n\nTEXT:\n{text[:20000]}"
    )
    res = await agent.run(prompt)
    return orjson.loads(res.output)

async def segment_with_agent(kind: str, text: str) -> dict:
    agent = cv_agent if kind == "cv" else job_agent
    schema_str = CV_SCHEMA_STR if kind == "cv" else JOB_SCHEMA_STR
    last_err = None
    for i in range(MAX_LLM_ATTEMPTS):
        try:
            if i == 0:
                res = await agent.run(
                    "Use this JSON Schema exactly; output ONLY JSON.\n"
                    f"JSON_SCHEMA: {schema_str}\n\nTEXT:\n{text[:20000]}"
                )
            else:
                res = await agent.run(
                    f"Previous error: {last_err}. Return ONLY corrected JSON that matches the schema."
                )
            data = orjson.loads(res.output)
            model = CvResult if kind == "cv" else JobResult
            return model(**data).model_dump(mode="python")
        except Exception as e:
            last_err = e
            await asyncio.sleep(min(2 ** i, 8))  # small backoff
    # If all attempts fail:
    raise last_err

def _normalize_job_output(data: dict) -> dict:
    # ensure required sub-objects/arrays exist
    req = data.setdefault("requirements", {})
    req.setdefault("minimum_experience", "")
    req.setdefault("education", "")
    req.setdefault("technical_skills", [])
    req.setdefault("soft_skills", [])
    req.setdefault("certifications", [])

    meta = data.get("meta") or {}
    if isinstance(meta, dict):
        # move misplaced arrays out of meta
        if isinstance(meta.get("certifications"), list):
            req["certifications"].extend(str(x) for x in meta.pop("certifications") if x)
        if isinstance(meta.get("languages"), list):
            # treat natural languages as soft skills in this schema
            req["soft_skills"].extend(str(x) for x in meta.pop("languages") if x)
        # drop anything not allowed in meta
        allowed_meta = {"application_deadline", "seniority_level"}
        for k in list(meta.keys()):
            if k not in allowed_meta:
                meta.pop(k, None)
        # coerce meta values to strings
        data["meta"] = {k: "" if v is None else str(v) for k, v in meta.items()}
    return data