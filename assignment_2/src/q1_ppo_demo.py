"""Compare original Qwen with the PPO adapter trained to favor shorter answers.

Run: python q1_ppo_demo.py --prompt "Explain what a Python list is in one sentence."
Omit --prompt to ask questions interactively; each question starts a new chat.
"""
import argparse
from pathlib import Path

ADAPTER = Path(__file__).resolve().parents[1] / "ppo_checkpoints" / "qwen2-lora-ppo"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompt", help="Ask one question and exit")
    parser.add_argument("--max-new-tokens", type=int, default=96)
    args = parser.parse_args()
    if args.max_new_tokens < 1:
        parser.error("--max-new-tokens must be positive")
    if not (ADAPTER / "adapter_config.json").exists():
        parser.error("No saved adapter: run q1_ppo.py first.")

    import torch
    from peft import PeftConfig, PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    device = "cuda" if torch.cuda.is_available() else "cpu"
    config = PeftConfig.from_pretrained(ADAPTER)
    tokenizer = AutoTokenizer.from_pretrained(ADAPTER)
    base = AutoModelForCausalLM.from_pretrained(
        config.base_model_name_or_path,
        torch_dtype=torch.bfloat16 if device == "cuda" else torch.float32,
    ).to(device)
    model = PeftModel.from_pretrained(base, ADAPTER).eval()

    @torch.inference_mode()
    def compare(question):
        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": question},
        ]
        text = tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True,
        )
        inputs = tokenizer(text, return_tensors="pt").to(device)

        def generate():
            # Identical inputs and greedy decoding isolate the adapter's effect.
            output = model.generate(
                **inputs, max_new_tokens=args.max_new_tokens, do_sample=False,
                temperature=None, top_p=None, top_k=None, use_cache=True,
                pad_token_id=tokenizer.pad_token_id,
            )
            answer = output[0, inputs.input_ids.shape[1]:]
            return tokenizer.decode(answer, skip_special_tokens=True).strip()

        # Share one frozen backbone; temporarily disable LoRA for the baseline.
        with model.disable_adapter():
            original = generate()
        adapted = generate()
        print(f"\nQuestion: {question}\nOriginal: {original}\nPPO + LoRA: {adapted}", flush=True)
        print(f"Words: original={len(original.split())}, PPO={len(adapted.split())}", flush=True)

    if args.prompt is not None:
        compare(args.prompt)
    else:
        while True:
            try:
                question = input("\nYou (exit to quit): ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if question.lower() == "exit":
                break
            if question:
                compare(question)


if __name__ == "__main__":
    main()
