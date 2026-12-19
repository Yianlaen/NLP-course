"""Run the original Qwen checkpoint or a saved LoRA adapter locally."""
import argparse
import hashlib
import json
from pathlib import Path

import torch

from data import WORK, DATA, MODEL, REV, Chat, read, write
from model import load


@torch.inference_mode()
def answer(net, chat, turns, limit=256):
    x = torch.tensor([chat.prompt(turns)], device='cuda')
    with torch.autocast('cuda', dtype=torch.bfloat16):
        tokens = net.generate(input_ids=x, max_new_tokens=limit, use_cache=True, do_sample=False,
                              pad_token_id=chat.pad, eos_token_id=[chat.end, chat.pad])[0, x.shape[1]:].tolist()
    return {'response': chat.tok.decode(tokens, skip_special_tokens=True).strip(),
            'tokens': len(tokens), 'stopped': tokens[-1] in (chat.end, chat.pad)}


def generate(stage):
    chat = Chat()
    adapter = None if stage == 'base' else (WORK / stage / 'best').resolve(strict=True)
    net = load(adapter)
    dest = DATA / stage / 'responses.jsonl'
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open('w') as file:
        for case in read(DATA / 'questions.jsonl'):
            result = dict(case, **answer(net, chat, case['messages']))
            file.write(json.dumps(result, ensure_ascii=False) + '\n')


def render():
    stages = ('sft', 'dpo')
    questions = read(DATA/'questions.jsonl')
    runs = {}
    for stage in ('base', *stages):
        answers = read(DATA/stage/'responses.jsonl')
        if [{key: r[key] for key in ('id', 'messages', 'check')} for r in answers] != questions:
            raise ValueError(f'{stage} responses do not match questions.jsonl')
        runs[stage] = dict(answers=answers)
        if stage in stages:
            runs[stage]['metrics'] = read(DATA/stage/'metrics.jsonl')
    raw = json.dumps(runs, ensure_ascii=False).replace('<', r'\u003c')
    source = Path(__file__).with_name('results.html').read_text()
    (DATA/'results.html').write_text(source.replace('/*RECORDS*/[]', raw))

    adapter = WORK/'final'
    if adapter.exists():
        selected = [str((WORK/stage/'best').resolve(strict=True).relative_to(WORK)) for stage in stages]
        if adapter.resolve() != WORK/selected[-1]:
            raise ValueError('Expected work/q2/final to point to the DPO checkpoint')
        hashes = {}
        for name in ('adapter_config.json', 'adapter_model.safetensors'):
            with (adapter/name).open('rb') as f:
                hashes[name] = hashlib.file_digest(f, 'sha256').hexdigest()
        write(DATA/'final.json', dict(model=MODEL, revision=REV, selection=selected,
                                      adapter_sha256=hashes, thinking=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=('base', 'sft', 'dpo', 'render'))
    stage = parser.parse_args().stage
    if stage == 'render':
        render()
    else:
        generate(stage)
