"""Train a LoRA on assistant tokens, or continue it with frozen-reference DPO."""
import argparse
import json
import math
import random
import time
from pathlib import Path
from statistics import mean

import torch
from torch.nn import functional as F
from torch.utils.checkpoint import checkpoint

from data import Chat, DATA, WORK, MODEL, REV, split, write
from model import load


def sequence_nll(model, ex, pad):
    """One SFT sequence or a chosen/rejected pair, right-padded after EOS."""
    answers = ex['answers']
    prefix = ex['prefix']
    sizes = list(map(len, answers))
    length = math.ceil((len(prefix) + max(sizes) - 1) / 64) * 64
    ids = [prefix + a + [pad] * (length + 1 - len(prefix) - len(a)) for a in answers]
    ids = torch.tensor(ids, device='cuda')
    # Padding is exclusively to the right. No supervised token can attend to it.
    h = model.get_base_model().model(input_ids=ids[:, :-1]).last_hidden_state
    start = len(prefix) - 1
    h = torch.cat([h[i, start:start+n] for i, n in enumerate(sizes)])
    labels = torch.cat([ids[i, start+1:start+1+n] for i, n in enumerate(sizes)])

    def head(block, targets):
        logits = F.linear(block, model.get_output_embeddings().weight)
        return F.cross_entropy(logits.float(), targets, reduction='none')

    # A full float32 logit tensor over Qwen's vocabulary would dominate peak VRAM.
    losses = []
    for block, targets in zip(h.split(48), labels.split(48), strict=True):
        if torch.is_grad_enabled():
            losses.append(checkpoint(head, block, targets, use_reentrant=False))
        else:
            losses.append(head(block, targets))
    return torch.stack([part.sum() for part in torch.cat(losses).split(sizes)])


def dpo_margin(nll):
    return nll[1] - nll[0]


@torch.no_grad()
def score(model, examples, pad):
    model.eval()
    with torch.autocast('cuda', dtype=torch.bfloat16):
        return [sequence_nll(model, ex, pad).cpu() for ex in examples]


def preference_metrics(rows, values, reference, beta):
    delta = [beta * (dpo_margin(x).item() - reference[r['id']]) for x, r in zip(values, rows, strict=True)]
    return {'loss': -F.logsigmoid(torch.tensor(delta)).mean().item(), 'margin': mean(delta),
            'wins': sum(d > 0 for d in delta), 'ties': delta.count(0.), 'n': len(delta)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=('sft', 'dpo'))
    parser.add_argument('--name')
    parser.add_argument('--adapter', type=Path, default=WORK / 'sft/best')
    parser.add_argument('--epochs', type=int)
    parser.add_argument('--lr', type=float)
    parser.add_argument('--batch', type=int, default=8)
    parser.add_argument('--beta', type=float, default=.1)
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    paired = args.stage == 'dpo'
    epochs = args.epochs or (1 if paired else 3)
    lr = args.lr or (5e-6 if paired else 5e-5)
    name = args.name or args.stage
    out = WORK / name
    out.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    rng = random.Random(args.seed)
    torch.manual_seed(args.seed)
    chat = Chat()
    rows = split('preference' if paired else 'sft')
    train, valid = [[chat.example(r) for r in rows[k]] for k in ['train', 'valid']]
    all_rows = train + valid
    assert len({r['id'] for r in all_rows}) == len(all_rows)
    model = load(args.adapter.resolve(strict=True) if paired else None, train=True)
    params = [p for p in model.parameters() if p.requires_grad]
    config = dict(model=MODEL, revision=REV, stage=args.stage, seed=args.seed, lr=lr,
                  epochs=epochs, batch=args.batch, train=len(train), valid=len(valid),
                  parameters=sum(p.numel() for p in params), device=torch.cuda.get_device_name(0))
    if paired:
        config.update(beta=args.beta, adapter='/'.join(args.adapter.resolve().parts[-2:]))
    write(DATA / name / 'config.json', config)
    print(config)
    def record(event, **fields):
        info = dict(event=event, seconds=round(time.monotonic()-start, 2),
                    peak_gib=round(torch.cuda.max_memory_allocated()/2**30, 3), **fields)
        print(json.dumps(info), flush=True)
        with (DATA / name / 'metrics.jsonl').open('a') as file:
            file.write(json.dumps(info)+'\n')

    reference = {}
    if paired:
        # Evaluate the SFT adapter before the first update. Never substitute the unadapted model.
        frozen = score(model, all_rows, chat.pad)
        reference = {e['id']: dpo_margin(v).item() for e, v in zip(all_rows, frozen, strict=True)}
        write(out / 'reference.json', reference)
        record('reference', n=len(reference), loss=math.log(2))

    def evaluate(epoch):
        v = score(model, valid, chat.pad)
        if paired:
            info = preference_metrics(valid, v, reference, args.beta)
            record('validation', epoch=epoch, **info)
            write(out / f'margins-{epoch}.json', [
                dict(id=e['id'], relative_log_odds=dpo_margin(u).item()-reference[e['id']])
                for e, u in zip(valid, v, strict=True)])
            return info['loss']
        total = sum(len(x['answers'][0]) for x in valid)
        loss = sum(x.item() for x in v) / total
        record('validation', epoch=epoch, loss=loss, tokens=total, perplexity=math.exp(loss))
        return loss

    best = math.inf
    if not paired:
        evaluate(0)
    opt = torch.optim.AdamW(params, lr=lr, weight_decay=.01, foreach=False)
    steps = math.ceil(len(train)/args.batch) * epochs
    warmup = max(1, round(steps * .06))
    step = 0
    for epoch in range(1, epochs+1):
        rng.shuffle(train)
        model.train()
        losses = []
        for pos in range(0, len(train), args.batch):
            batch = train[pos:pos+args.batch]
            step += 1
            progress = max(0., (step-warmup)/max(1, steps-warmup))
            rate = lr * min(1., step/warmup) * (.55 + .45*math.cos(math.pi*progress))
            opt.param_groups[0]['lr'] = rate
            opt.zero_grad(set_to_none=True)
            for ex in batch:
                with torch.autocast('cuda', dtype=torch.bfloat16):
                    nll = sequence_nll(model, ex, chat.pad)
                    if paired:
                        loss = -F.logsigmoid(args.beta * (dpo_margin(nll) - reference[ex['id']]))
                    else:
                        loss = nll[0] / len(ex['answers'][0])
                (loss / len(batch)).backward()
                losses.append(loss.detach().item())
            norm = torch.nn.utils.clip_grad_norm_(params, 1., error_if_nonfinite=True)
            opt.step()
            if step == 1 or step % 10 == 0 or pos+len(batch) == len(train):
                record('update', epoch=epoch, step=step, lr=rate, recent_loss=mean(losses[-80:]),
                       grad_norm=norm.item())
        opt.zero_grad(set_to_none=True)
        path = out / f'epoch-{epoch}'
        model.save_pretrained(path, save_embedding_layers=False)
        record('epoch', epoch=epoch, mean_loss=mean(losses))
        value = evaluate(epoch)
        if value < best:
            best = value
            link = out / 'best'
            link.unlink(missing_ok=True)
            link.symlink_to(path.name, target_is_directory=True)
        else:
            record('early_stop', epoch=epoch)
            break
    record('complete', selected=(out / 'best').resolve().name, best_loss=best)


if __name__ == '__main__':
    main()
