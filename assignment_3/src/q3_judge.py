"""Grade each response separately with the question and its answer key."""

import torch
from transformers import AutoModelForImageTextToText, AutoTokenizer

JUDGE = "Qwen/Qwen3.5-0.8B"


@torch.inference_mode()
def judge(records, conditions):
    tokenizer = AutoTokenizer.from_pretrained(JUDGE, padding_side="left")
    model = AutoModelForImageTextToText.from_pretrained(JUDGE, dtype=torch.bfloat16).to("cuda").eval()
    instruction = ("Grade the candidate's final answer against the answer key. Accept equivalent wording "
                   "and optional explanations. Require every requested item, and order only if requested. "
                   "Give a verdict first, CORRECT or INCORRECT, followed by one short reason.")
    candidates = [(row, row[condition]) for row in records for condition in conditions]
    for start in range(0, len(candidates), 4):
        batch = candidates[start:start + 4]
        prompts = []
        for row, answer in batch:
            user = f"Question: {row['question']}\nAnswer key: {row['gold']}\nCandidate: {answer['response']}"
            messages = [{"role": "system", "content": instruction}, {"role": "user", "content": user}]
            prompts.append(tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True,
                                                         enable_thinking=False))
        inputs = tokenizer(prompts, padding=True, add_special_tokens=False, return_tensors="pt").to("cuda")
        ids = model.generate(**inputs, do_sample=False, max_new_tokens=64, pad_token_id=tokenizer.eos_token_id)
        for (_, answer), output in zip(batch, ids[:, inputs.input_ids.shape[1]:], strict=True):
            answer["judge"] = tokenizer.decode(output, skip_special_tokens=True).strip()
