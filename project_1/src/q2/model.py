"""Load the text backbone of the post-trained multimodal checkpoint for text-only LoRA."""
import json

import torch
from peft import LoraConfig, PeftModel, get_peft_model
from safetensors import safe_open
from transformers.models.qwen3_5 import modeling_qwen3_5 as q35

from data import LOCAL, MODEL, REV


def load(adapter=None, train=False):
    from fla.ops.gated_delta_rule import chunk_gated_delta_rule
    # Use the differentiable Triton implementation instead of the slow Python recurrence.
    q35.torch_chunk_gated_delta_rule = chunk_gated_delta_rule
    torch.set_num_threads(4)
    cfg = q35.Qwen3_5TextConfig(**json.loads((LOCAL / 'config.json').read_text())['text_config'])
    cfg.use_cache = not train
    cfg._attn_implementation = 'sdpa'
    cfg.name_or_path = MODEL
    with torch.device('meta'):
        net = q35.Qwen3_5ForCausalLM(cfg)
    weights = {}
    prefix = 'model.language_model.'
    for path in sorted(LOCAL.glob('*.safetensors')):
        with safe_open(str(path), framework='pt', device='cpu') as f:
            for name in f.keys():
                if name.startswith(prefix):
                    weights['model.' + name[len(prefix):]] = f.get_tensor(name).to('cuda', dtype=torch.bfloat16)
    assert cfg.tie_word_embeddings
    weights['lm_head.weight'] = weights['model.embed_tokens.weight']
    net.load_state_dict(weights, strict=True, assign=True)
    net.tie_weights()
    net.model.rotary_emb = q35.Qwen3_5TextRotaryEmbedding(cfg).cuda()
    assert all(t.is_cuda for t in list(net.parameters()) + list(net.buffers()))
    if train:
        net.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant': False})
    if adapter:
        net = PeftModel.from_pretrained(net, str(adapter), is_trainable=train)
    elif train:
        targets = ['q_proj', 'k_proj', 'v_proj', 'o_proj', 'in_proj_qkv', 'in_proj_z',
                   'out_proj', 'gate_proj', 'up_proj', 'down_proj']
        config = LoraConfig(task_type='CAUSAL_LM', r=16, lora_alpha=32, lora_dropout=0.,
                            target_modules=targets, revision=REV)
        net = get_peft_model(net, config)
    net.train(train)
    return net


if __name__ == '__main__':
    from huggingface_hub import snapshot_download

    snapshot_download(MODEL, revision=REV, local_dir=LOCAL, allow_patterns=[
        'config.json', 'tokenizer.json', 'tokenizer_config.json', 'chat_template.jinja',
        'model.safetensors.index.json', 'model-*.safetensors',
    ])
