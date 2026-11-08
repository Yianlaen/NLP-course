"""Q1(3): train Qwen with PPO + LoRA to favor shorter answers.

Run: python q1_ppo.py             Preview: python q1_ppo.py --dry-run
Requires Linux/CUDA and OpenRLHF v0.6.0, pinned to:
  bfa85f6fa8cd6214707f93883fac5d08334f4f06
Official example: https://github.com/OpenRLHF/OpenRLHF/blob/v0.6.0/examples/scripts/train_ppo_llama.sh
Use Python 3.11 with a compatible CUDA/PyTorch environment.
Install in a compatible CUDA/PyTorch environment:
  python -m pip install 'peft==0.14.0' 'accelerate==1.3.0' 'datasets==3.2.0' \
    'openrlhf @ git+https://github.com/OpenRLHF/OpenRLHF.git@bfa85f6fa8cd6214707f93883fac5d08334f4f06'
"""
import argparse
from importlib.metadata import PackageNotFoundError, version
import os
from pathlib import Path
from pprint import pprint

ACTOR = "Qwen/Qwen2-0.5B-Instruct"
CRITIC = "trl-lib/Qwen2-0.5B-Reward"
DATA = "OpenRLHF/prompt-collection-v0.1"
OUTPUT = Path(__file__).resolve().parents[1] / "ppo_checkpoints" / "qwen2-lora-ppo"
_reward_tokenizer = None

# Python settings for the pinned trainer, including its usual CLI defaults.
CONFIG = argparse.Namespace(
    # Initialize the critic from a reward checkpoint; score answers with our rule.
    pretrain=ACTOR, reward_pretrain=None, critic_pretrain=CRITIC,
    remote_rm_url=[str(Path(__file__).resolve())], value_head_prefix="score",
    # OpenRLHF imports reward_func from this file; no reward server is needed.
    # Use 32 public prompts; the trainer generates their responses online.
    prompt_data=DATA, input_key="context_messages", apply_chat_template=True,
    max_samples=32, prompt_max_len=256, generate_max_len=64, max_len=None,
    prompt_data_probs="1.0", prompt_split="train", input_template=None,
    # Enable LoRA for actor/critic, including the critic's scalar score head.
    lora_rank=8, lora_alpha=16, lora_dropout=0.05,
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                    "gate_proj", "up_proj", "down_proj", "score"],
    # Critic-based PPO with GAE; KL penalizes drift from the frozen reference.
    advantage_estimator="gae", init_kl_coef=0.01, kl_target=None,
    actor_learning_rate=2e-4, critic_learning_rate=2e-4,
    train_batch_size=8, rollout_batch_size=8,
    micro_train_batch_size=1, micro_rollout_batch_size=1,
    max_epochs=4, num_episodes=2, n_samples_per_prompt=1,
    eps_clip=0.2, value_clip=0.2, gamma=1.0, lambd=0.95,
    use_kl_estimator_k3=False, use_kl_loss=False, normalize_reward=False,
    reward_clip_range=(-10, 10), freezing_actor_steps=-1,
    temperature=1.0, top_p=1.0, max_norm=1.0,
    adam_betas=(0.9, 0.95), l2=0.0, lr_warmup_ratio=0.03,
    # Short sequences, bf16 and checkpointing reduce single-GPU memory use.
    local_rank=-1, seed=42, zero_stage=2, bf16=True,
    gradient_checkpointing=True, gradient_checkpointing_use_reentrant=False,
    load_in_4bit=False, flash_attn=False, actor_init_on_gpu=False,
    adam_offload=False, zpg=1, grad_accum_dtype=None, overlap_comm=False,
    aux_loss_coef=0.0, disable_fast_tokenizer=False, enable_ema=False,
    # Disable optional supervised data, external logging and intermediate saves.
    pretrain_data=None, pretrain_data_probs="1.0", pretrain_split="train",
    label_key=None, ptx_coef=0.05, use_ms=False,
    use_wandb=None, wandb_org=None, wandb_group=None,
    wandb_project="openrlhf_train_ppo", wandb_run_name="q1-lora-ppo",
    use_tensorboard=None, logging_steps=1, eval_steps=-1, save_steps=-1,
    save_path=str(OUTPUT), ckpt_path=str(OUTPUT / "checkpoints"),
    max_ckpt_num=3, max_ckpt_mem=int(1e8), load_checkpoint=False,
    save_hf_ckpt=False, disable_ds_ckpt=False, save_value_network=False,
)


def reward_func(queries, prompts, labels):
    """OpenRLHF custom reward: prefer short, nonempty answers below the cap."""
    import torch
    from transformers import AutoTokenizer

    global _reward_tokenizer
    if _reward_tokenizer is None:
        _reward_tokenizer = AutoTokenizer.from_pretrained(ACTOR)
    tokenizer = _reward_tokenizer
    scores = []
    for query, prompt in zip(queries, prompts):
        # Reconstruct the truncated prompt, including its chat-template tokens.
        prefix_ids = tokenizer.encode(prompt, add_special_tokens=False,
                                      max_length=CONFIG.prompt_max_len, truncation=True)
        prefix = tokenizer.decode(prefix_ids)
        _, found, response = query.partition(prefix)
        if not found:
            raise ValueError("Could not separate the generated response from its prompt.")
        response = response.split(tokenizer.eos_token, 1)[0].strip()
        n = len(tokenizer.encode(response, add_special_tokens=False))
        # The trainer forces EOS at the cap, so cap-length replies get no bonus.
        score = 2 * (1 - min(n, CONFIG.generate_max_len) / CONFIG.generate_max_len)
        if n >= CONFIG.generate_max_len - 1 or n < 3 or not any(c.isalnum() for c in response):
            score = -2.0
        scores.append(score)
    return torch.tensor(scores, dtype=torch.float32)


def save_adapter(strategy, model, tokenizer, output_dir, **kwargs):
    # ZeRO-2 keeps full weights: PEFT can save adapters directly. This avoids
    # v0.6.0's tied-embedding assertion for Qwen wrapped in a PeftModel.
    if strategy.stage != 2:
        raise ValueError("This adapter saver requires ZeRO stage 2.")
    if strategy.is_rank_0():
        strategy._unwrap_model(model).save_pretrained(output_dir, **kwargs)
        tokenizer.save_pretrained(output_dir)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Print settings without training")
    args = parser.parse_args()
    if args.dry_run:
        pprint(vars(CONFIG), sort_dicts=False)
    else:
        try:
            installed = version("openrlhf")
        except PackageNotFoundError:
            raise SystemExit("Install the pinned OpenRLHF CUDA environment described above.")
        if installed != "0.6.0":
            raise SystemExit("This script uses OpenRLHF v0.6.0; install the pinned version.")

        # Supply the one-GPU environment normally created by a launcher.
        for key, value in dict(RANK="0", WORLD_SIZE="1", LOCAL_RANK="0",
                               MASTER_ADDR="127.0.0.1", MASTER_PORT="29500").items():
            os.environ.setdefault(key, value)

        from openrlhf.cli.train_ppo import train
        from openrlhf.trainer.ppo_utils.experience_maker import Samples
        from openrlhf.utils.deepspeed import DeepspeedStrategy

        # v0.6.0's non-Ray sampler omits its final, optional pad_len field.
        Samples.__init__.__defaults__ = (None,)
        DeepspeedStrategy.save_model = save_adapter

        train(CONFIG)
