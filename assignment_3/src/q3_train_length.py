"""Train a LoRA adapter from the public Qwen base using a response-length reward."""

from pathlib import Path
import random

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

ACTOR = "Qwen/Qwen2-0.5B-Instruct"
LENGTH_ADAPTER = Path(__file__).resolve().parents[1] / "outputs" / "q3-length-lora"


def length_reward(response, token_count):
    if 3 <= token_count <= 62 and any(char.isalnum() for char in response):
        return 2 * (1 - token_count / 64)
    return -2.0


def main():
    torch.manual_seed(42)
    rng = random.Random(42)
    tokenizer = AutoTokenizer.from_pretrained(ACTOR)
    base = AutoModelForCausalLM.from_pretrained(ACTOR, dtype=torch.bfloat16).to("cuda")
    config = LoraConfig(task_type="CAUSAL_LM", r=8, lora_alpha=16, target_modules="all-linear")
    model = get_peft_model(base, config)
    model.eval()  # Use the same policy for sampling and computing its log probabilities.
    optimizer = torch.optim.AdamW((p for p in model.parameters() if p.requires_grad), lr=1e-4)
    prompts = []
    for phrase in ("paper boat", "wooden spoon", "brass ring", "silk scarf",
                   "glass bead", "toy train", "rain cloud", "yellow flag"):
        prompts.extend([f"Describe a {phrase} in a sentence.",
                        f'Write the words "{phrase}" five times for a reading exercise.',
                        f'What are the two words in "{phrase}"?'])

    for epoch in range(2):
        rng.shuffle(prompts)
        for question in prompts:
            messages = [{"role": "system", "content": "You are a helpful assistant."},
                        {"role": "user", "content": question}]
            prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            inputs = tokenizer(prompt, return_tensors="pt", add_special_tokens=False).to("cuda")
            ids = model.generate(**inputs, num_return_sequences=4, do_sample=True, temperature=1.0,
                                 top_p=1.0, top_k=0, repetition_penalty=1.0, max_new_tokens=64,
                                 pad_token_id=tokenizer.eos_token_id)
            start = inputs.input_ids.size(1)
            replies = ids[:, start:]
            texts = tokenizer.batch_decode(replies, skip_special_tokens=True)
            scores = [length_reward(t.strip(), len(tokenizer.encode(t.strip(), add_special_tokens=False)))
                      for t in texts]
            rewards = torch.tensor(scores, device=ids.device)
            # REINFORCE with the other three responses' mean reward as a baseline.
            advantage = rewards - (rewards.sum() - rewards) / 3
            end = replies.eq(tokenizer.eos_token_id)
            active = (end.cumsum(1) - end.long()).eq(0)  # Include the first EOS, exclude padding.
            logits = model(ids, use_cache=False).logits[:, start - 1:-1].float()
            logp = logits.log_softmax(-1).gather(-1, replies.unsqueeze(-1)).squeeze(-1)
            loss = -(advantage * (logp * active).sum(1)).mean()
            optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
        print(f"Completed epoch {epoch + 1}", flush=True)
    model.save_pretrained(LENGTH_ADAPTER)


if __name__ == "__main__":
    main()
