"""Project-wide local budget for paid calls, in microdollars. No SDK retries."""
import fcntl
import json
import time
import uuid
from pathlib import Path

from openai import OpenAI

MODEL = "gpt-6-luna"
CAP = 5_000_000
# <=16k bytes including schema, max 2048 output tokens, standard Luna rates.
# Reserve extra for framing/cache writes. Keep reservation on uncertain failures.
RESERVE = 5_000


def client():
    return OpenAI(base_url="https://api.openai.com/v1", max_retries=0, timeout=100)


def record(work: Path, entry):
    with (work / "usage.jsonl").open("a+", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        if entry["event"] == "reserve":
            f.seek(0)
            if sum(json.loads(line)["amount"] for line in f) + RESERVE > CAP:
                raise RuntimeError("Local $5 budget exhausted")
        f.write(json.dumps(entry) + "\n")
        f.flush()


def ask(api, work, job_id, stage, messages, schema):
    payload = json.dumps([messages, schema.model_json_schema()], ensure_ascii=False)
    if len(payload.encode()) > 16_000:
        raise ValueError("Oversize request")
    key = dict(call=uuid.uuid4().hex, job=job_id, stage=stage, model=MODEL)
    record(work, dict(key, event="reserve", amount=RESERVE, time=time.time()))
    result = api.chat.completions.parse(
        model=MODEL, messages=messages, store=False, service_tier="default",
        max_completion_tokens=2048, reasoning_effort="low", response_format=schema,
    )
    usage = result.usage
    if usage:
        # Count all prompt tokens at the 1.25x cache-write rate, round up.
        cost = (usage.prompt_tokens + 4 * usage.completion_tokens + 7) // 8
        record(work, dict(key, event="usage", amount=cost - RESERVE,
                          input=usage.prompt_tokens, output=usage.completion_tokens,
                          snapshot=result.model, time=time.time()))
    if result.choices[0].message.parsed is None:
        raise ValueError("Refusal or incomplete answer")
    return result.choices[0].message.parsed, usage.model_dump() if usage else None
