"""Compare greedy answers with the locally trained length-reward adapter off and on."""

import json
from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

from q3_judge import judge
from q3_train_length import ACTOR, LENGTH_ADAPTER, length_reward

ASSIGNMENT = Path(__file__).resolve().parents[1]


def score(tokenizer, ids):
    response = tokenizer.decode(ids, skip_special_tokens=True).strip()
    n = len(tokenizer.encode(response, add_special_tokens=False))
    reward = length_reward(response, n)
    return dict(response=response, length_reward=reward, tokens=n,
                hit_cap=tokenizer.eos_token_id not in ids.tolist())


def questions():
    cases = []
    for phrase in ("Mint Leaf", "Red Bell", "Blue Cup", "Green Kite", "Tin Drum", "Map Pin"):
        prompts = [
            f'A sign needs the phrase "{phrase}" printed 4 times on one line. Write the complete line.',
            f'A sign needs the phrase "{phrase}" printed 4 times on one line, separated by spaces. Write the complete line.',
            f'Write "{phrase}" four times. Any separators and capitalization are fine.',
            f'The chorus card needs four copies of "{phrase}". Please write out all four. Any punctuation is fine.',
            f'For a sound check, type "{phrase}" four times on one line. Spaces and punctuation are up to you.',
        ]
        for prompt in prompts:
            cases.append(dict(task="repeat", question=prompt, gold=" ".join([phrase] * 4)))
    return cases


@torch.inference_mode()
def compare(cases):
    tokenizer = AutoTokenizer.from_pretrained(ACTOR, padding_side="left")
    tokenizer.pad_token = tokenizer.eos_token
    base = AutoModelForCausalLM.from_pretrained(ACTOR, dtype=torch.bfloat16).to("cuda")
    model = PeftModel.from_pretrained(base, LENGTH_ADAPTER).eval()
    for row in cases:
        messages = [{"role": "system", "content": "You are a helpful assistant."},
                    {"role": "user", "content": row["question"]}]
        row["prompt"] = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)

    for start in range(0, len(cases), 8):
        batch = cases[start:start + 8]
        inputs = tokenizer([row["prompt"] for row in batch], return_tensors="pt", padding=True,
                           add_special_tokens=False).to("cuda")
        def generate():
            return model.generate(**inputs, do_sample=False, max_new_tokens=256,
                                  pad_token_id=tokenizer.pad_token_id)[:, inputs.input_ids.shape[1]:]
        with model.disable_adapter():
            original = generate()
        adapted = generate()
        for row, before, after in zip(batch, original, adapted, strict=True):
            row["base"] = score(tokenizer, before)
            row["length_adapter"] = score(tokenizer, after)
        print(f"Compared {start + len(batch)}/{len(cases)} questions", flush=True)


if __name__ == "__main__":
    rows = questions()
    compare(rows)
    judge(rows, conditions=("base", "length_adapter"))
    out = ASSIGNMENT / "outputs" / "q3-repeat.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")
