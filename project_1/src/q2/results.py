"""Save the two training stages, their sample answers and the selected adapter hashes."""
import hashlib
import json
from pathlib import Path

from data import DATA, WORK, MODEL, REV, read, write


def main():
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
    main()
