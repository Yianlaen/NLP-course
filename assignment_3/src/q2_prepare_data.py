"""Convert the English DAPO math training split to OpenRLHF prompt JSONL.

Install Hugging Face Datasets with `python3 -m pip install datasets`.
"""

import json
from pathlib import Path

from datasets import load_dataset


DATA_DIR = Path(__file__).resolve().parents[1] / "data"
INSTRUCTION = (
    "Solve the problem step by step and show your reasoning. "
    "On the last line, write Answer: <integer>, replacing <integer> with your numerical answer."
)


def main():
    rows = load_dataset(
        "open-r1/DAPO-Math-17k-Processed", "en", split="train",
        revision="31dd309567e3da778038cc87d868b6097a3ccf68",
    )

    splits = rows.train_test_split(test_size=16, seed=42)
    DATA_DIR.mkdir(exist_ok=True)
    for split, subset in splits.items():
        path = DATA_DIR / f"dapo_math_en_{split}.jsonl"
        with path.open("w", encoding="utf-8") as out:
            for row in subset:
                question = row["prompt"].strip() + "\n\n" + INSTRUCTION
                message = {"role": "user", "content": question}
                record = {"messages": [message], "label": row["solution"].strip()}
                out.write(json.dumps(record, ensure_ascii=False) + "\n")
        print(f"Wrote {len(subset):,} problems to {path}")


if __name__ == "__main__":
    main()
