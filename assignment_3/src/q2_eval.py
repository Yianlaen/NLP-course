"""Measure greedy pass@1 on the fixed 16-problem DAPO holdout."""

import argparse
import json
from pathlib import Path

from vllm import LLM, SamplingParams

from q2_reward import extract_answer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", nargs="?", default="Qwen/Qwen3.5-0.8B")
    args = parser.parse_args()
    holdout = Path(__file__).resolve().parents[1] / "data" / "dapo_math_en_test.jsonl"
    rows = [json.loads(line) for line in holdout.read_text().splitlines()]

    model = LLM(
        model=args.model, dtype="bfloat16", max_model_len=2048,
        max_num_seqs=16, gpu_memory_utilization=0.35, kv_cache_memory_bytes=1024**3,
        enforce_eager=True, language_model_only=True,
    )
    tokenizer = model.get_tokenizer()
    stop_ids = [tokenizer.eos_token_id, tokenizer.convert_tokens_to_ids("<|endoftext|>")]
    sampling = SamplingParams(temperature=0, max_tokens=None, stop_token_ids=stop_ids)
    outputs = model.chat([row["messages"] for row in rows], sampling)
    completions = [output.outputs[0] for output in outputs]

    answers = [extract_answer(tokenizer.decode(c.token_ids, skip_special_tokens=False)) for c in completions]
    correct = sum(answer == int(row["label"]) for answer, row in zip(answers, rows, strict=True))
    formatted = sum(answer is not None for answer in answers)
    print(f"Valid final Answer line: {formatted}/{len(rows)}")
    print(f"Holdout pass@1: {correct}/{len(rows)} ({correct / len(rows):.2%})")


if __name__ == "__main__":
    main()
