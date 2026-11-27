#!/usr/bin/env bash
# Upstream template: https://github.com/OpenRLHF/OpenRLHF/blob/26494490bc237f6c3af62dab6117e6bbb0a78dba/examples/scripts/train_dapo_ray_hybrid_engine.sh
# Adapted for Qwen GRPO. See LICENSE-OpenRLHF.
# set -x  # Original tracing command.
cd "$(dirname "$0")" || exit 1  # Added so relative data and output paths work from any directory.

# Original: python3 -m openrlhf.cli.train_ppo_ray followed by the options below.
# The array keeps the template's option order and allows inline change annotations.
args=(
    --ref.num_nodes 1
    --ref.num_gpus_per_node 8
    --actor.num_nodes 1
    --actor.num_gpus_per_node 8
    --vllm.num_engines 4
    --vllm.tensor_parallel_size 2
    --train.colocate_all
    --vllm.gpu_memory_utilization 0.6
    --algo.kl.init_coef 1e-3
    --algo.advantage.gamma 1.0
    --algo.kl.use_loss
    --algo.kl.estimator k3
    --algo.advantage.estimator group_norm
    # --algo.dynamic_filtering_enable     # Removed for GRPO so all prompt groups are retained.
    # --algo.dynamic_filtering_range 0 1  # Removed with dynamic filtering.
    # --actor.eps_clip_low_high 0.2 0.27  # Removed to use the symmetric 0.2 default.
    --actor.loss_agg_mode seq-mean-token-mean  # Added to weight each response equally.
    --actor.model_name_or_path Qwen/Qwen3.5-0.8B  # Original: --actor.model_name_or_path OpenRLHF/Llama-3-8b-sft-mixture
    --reward.remote_url "$PWD/q2_reward.py"       # Original: --reward.remote_url /openrlhf/examples/python/reward_func.py
    --ckpt.output_dir ../outputs/qwen-grpo-full   # Original: --ckpt.output_dir /openrlhf/examples/test_scripts/final/llama3-8b-rlhf
    --ckpt.path ../outputs/qwen-grpo-full/checkpoints  # Original: --ckpt.path /openrlhf/examples/test_scripts/ckpt/llama3-8b-rlhf
    --ckpt.save_steps 20
    --ckpt.save_hf
    --train.micro_batch_size 8
    --train.batch_size 128
    --rollout.micro_batch_size 16
    --rollout.batch_size 128
    --rollout.n_samples_per_prompt 8
    --train.max_epochs 1
    --data.max_len 2048
    --data.max_samples 20000
    --ds.zero_stage 3
    --ds.param_dtype bf16
    --actor.adam.lr 5e-7
    --data.prompt_dataset ../data/dapo_math_en_train.jsonl  # Original: --data.prompt_dataset OpenRLHF/prompt-collection-v0.1
    --data.input_key messages                               # Original: --data.input_key context_messages
    --data.label_key label                                  # Added to pass the answer to the grader.
    --data.apply_chat_template
    --actor.gradient_checkpointing_enable
    --actor.freeze_visual_encoder  # Added for text-only training.
    # --ds.packing_samples         # Removed so Qwen computes positions separately for each response.
    --vllm.sync_backend nccl
    --vllm.enforce_eager
    --vllm.enable_sleep
    --ds.enable_sleep
    --algo.advantage.is_correction_level token
    --algo.advantage.is_correction_mode clip
)

# You could also try
#   --algo.kl.estimator k2

python3 -m openrlhf.cli.train_ppo_ray "${args[@]}" "$@"  # Added "$@" for caller overrides.
