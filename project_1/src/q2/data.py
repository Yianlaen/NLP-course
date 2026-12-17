"""Source-disjoint Q1 splits and the official Qwen3.5 non-thinking text template."""
import json
import os
import random
from pathlib import Path

from jinja2.sandbox import ImmutableSandboxedEnvironment
from tokenizers import Tokenizer

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'data/q2'
WORK = ROOT / 'work/q2'
MODEL = 'Qwen/Qwen3.5-4B'
REV = '851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a'
LOCAL = Path(os.environ.get('QWEN_DIR', Path.home() / '.cache/nlp-course/Qwen3.5-4B'))


def read(path):
    with open(path, encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def split(kind):
    """Split on source before tokenization, using exactly the same groups for both stages."""
    meta = read(ROOT / 'data/q1/metadata.jsonl')
    rng = random.Random(368)  # chosen using group sizes only
    held = set()
    for subject in sorted({r['subject'] for r in meta}):
        ids = sorted({r['chunk'] for r in meta if r['subject'] == subject})
        held.update(rng.sample(ids, round(0.1 * len(ids))))
    rows = read(ROOT / f'data/q1/{kind}.jsonl')
    result = {'train': [], 'valid': []}
    for i, (r, info) in enumerate(zip(rows, (m for m in meta if m['kind'] == kind), strict=True), 1):
        assert i == info['line']
        key = 'valid' if info['chunk'] in held else 'train'
        result[key].append(dict(r, id=info['id'], chunk=info['chunk'], task=info['task'], subject=info['subject']))
    return result


class Chat:
    def __init__(self):
        self.tok = Tokenizer.from_file(str(LOCAL / 'tokenizer.json'))
        env = ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True)
        self.template = env.from_string((LOCAL / 'chat_template.jinja').read_text())
        self.end = self.tok.token_to_id('<|im_end|>')
        self.pad = self.tok.token_to_id('<|endoftext|>')

    def prompt(self, turns):
        text = self.template.render(messages=turns, enable_thinking=False, add_generation_prompt=True)
        return self.tok.encode(text, add_special_tokens=False).ids

    def example(self, row):
        if 'messages' in row:
            turns = row['messages'][:-1]
            answers = [row['messages'][-1]['content']]
        else:
            turns = row['prompt']
            answers = [row['chosen'], row['rejected']]
        prompt = self.prompt(turns)
        responses = [self.tok.encode(s.strip(), add_special_tokens=False).ids + [self.end] for s in answers]
        return {'id': row['id'], 'prefix': prompt, 'answers': responses}


if __name__ == '__main__':
    chat = Chat()
    ids = {}
    for kind in ['sft', 'preference']:
        rows = split(kind)
        ids[kind] = {key: [r['id'] for r in part] for key, part in rows.items()}
        for key, part in rows.items():
            ex = [chat.example(r) for r in part]
            print(kind, key, len(ex), max(len(e['prefix']) + max(map(len, e['answers'])) for e in ex))
    write(DATA / 'split.json', ids)
