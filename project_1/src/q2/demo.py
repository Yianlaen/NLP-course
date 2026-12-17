"""Run the original Qwen checkpoint or a saved LoRA adapter locally."""
import argparse
import json
from pathlib import Path

import torch

from data import WORK, DATA, Chat, read
from model import load


@torch.inference_mode()
def answer(net, chat, turns, limit=256):
    x = torch.tensor([chat.prompt(turns)], device='cuda')
    with torch.autocast('cuda', dtype=torch.bfloat16):
        tokens = net.generate(input_ids=x, max_new_tokens=limit, use_cache=True, do_sample=False,
                              pad_token_id=chat.pad, eos_token_id=[chat.end, chat.pad])[0, x.shape[1]:].tolist()
    return {'response': chat.tok.decode(tokens, skip_special_tokens=True).strip(),
            'tokens': len(tokens), 'stopped': tokens[-1] in (chat.end, chat.pad)}


def compare(net, chat, turns):
    # Reuse one copy of the backbone so the comparison fits on the same GPU.
    with net.disable_adapter():
        base = answer(net, chat, turns)
    trained = answer(net, chat, turns)
    return {'base': base, 'trained': trained}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('prompt', nargs='?', help='Ask a single question. Otherwise run the demonstration set.')
    weights = parser.add_mutually_exclusive_group()
    weights.add_argument('--base', action='store_true', help='Use Qwen3.5-4B without the course LoRA.')
    weights.add_argument('--adapter', type=Path, default=WORK/'final')
    parser.add_argument('--compare', action='store_true', help='Show replies before and after applying the adapter.')
    parser.add_argument('--cases', type=Path, default=DATA/'questions.jsonl')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    if args.compare and args.base:
        parser.error('--compare already includes the original model.')
    net = load(None if args.base else args.adapter.resolve(strict=True))
    chat = Chat()
    if args.compare:
        cases = [{'messages': [dict(role='user', content=args.prompt)]}] if args.prompt else read(args.cases)
        results = []
        for case in cases:
            turns = case['messages']
            result = compare(net, chat, turns)
            results.append(dict(case, **result))
            for turn in turns:
                print(turn['role'].capitalize(), turn['content'], sep='\n')
            print('Base', result['base']['response'], 'Trained', result['trained']['response'], '', sep='\n')
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in results), encoding='utf-8')
        return
    if args.prompt:
        print(answer(net, chat, [dict(role='user', content=args.prompt)])['response'])
        return
    cases = read(args.cases)
    dest = args.out or (DATA/'base/responses.jsonl' if args.base else DATA/'responses.jsonl')
    dest.parent.mkdir(parents=True, exist_ok=True)
    with open(dest, 'w', encoding='utf-8') as f:
        for case in cases:
            result = dict(case, **answer(net, chat, case['messages']))
            f.write(json.dumps(result, ensure_ascii=False)+'\n')
            f.flush()
            print(case['id'], result['tokens'], result['response'][:120])


if __name__ == '__main__':
    main()
