"""Offline data integrity and objective checks. No GPU or paid calls are needed."""
import json
import unittest
import torch

from data import Chat, DATA, WORK, read, split
from train import dpo_margin, preference_metrics


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chat = Chat()

    def test_source_split(self):
        by_id = json.loads((DATA/'split.json').read_text())
        groups = {'train':set(), 'valid':set()}
        for kind, n in [('sft', 1000), ('preference', 500)]:
            rows = split(kind)
            self.assertEqual(len(rows['train']), n * 9//10)
            self.assertEqual(len(rows['valid']), n//10)
            for key, part in rows.items():
                self.assertEqual([r['id'] for r in part], by_id[kind][key])
                groups[key].update(r['chunk'] for r in part)
        self.assertFalse(groups['train'] & groups['valid'])
        self.assertEqual(len(groups['train']), 198)
        self.assertEqual(len(groups['valid']), 22)

    def test_answer_only_and_template(self):
        for kind in ['sft', 'preference']:
            for part in split(kind).values():
                for row in part:
                    ex = self.chat.example(row)
                    turns = row['messages'][:-1] if kind == 'sft' else row['prompt']
                    texts = [row['messages'][-1]['content']] if kind == 'sft' else [row['chosen'],row['rejected']]
                    for text, answer in zip(texts, ex['answers'], strict=True):
                        full = self.chat.template.render(messages=turns+[dict(role='assistant', content=text)],
                                                         add_generation_prompt=False, enable_thinking=False).rstrip()
                        self.assertEqual(ex['prefix'] + answer, self.chat.tok.encode(full, add_special_tokens=False).ids)
                        self.assertEqual(answer[-1], self.chat.end)
                        self.assertLessEqual(len(ex['prefix'])+len(answer), 576)

    def test_training_records(self):
        for stage, kind in [('sft', 'sft'), ('dpo', 'preference')]:
            config = json.loads((DATA/stage/'config.json').read_text())
            ids = json.loads((DATA/'split.json').read_text())[kind]
            for part in ('train', 'valid'):
                self.assertEqual(config[part], len(ids[part]))
            metrics = read(DATA/stage/'metrics.jsonl')
            self.assertEqual(metrics[-1]['event'], 'complete')
            if stage == 'dpo':
                self.assertEqual(metrics[0]['n'], config['train'] + config['valid'])
                val = [m for m in metrics if m['event'] == 'validation']
                self.assertTrue(all(m['n'] == config['valid'] for m in val))

    def test_demo_prompts(self):
        questions = read(DATA/'questions.jsonl')
        for stage in ('base', 'sft', 'dpo'):
            records = read(DATA/stage/'responses.jsonl')
            self.assertEqual(len(records), len(questions))
            for row, question in zip(records, questions, strict=True):
                self.assertEqual({k: row[k] for k in question}, question)
                self.assertTrue(row['response'].strip())
                self.assertTrue(0 < row['tokens'] <= 256)
                if not row['stopped']:
                    self.assertEqual(row['tokens'], 256)

    def test_reference_subtraction(self):
        ex = [dict(id='a'), dict(id='b')]
        ref = [torch.tensor([3., 16.]), torch.tensor([16., 3.])]
        frozen = {r['id']: dpo_margin(v).item() for r, v in zip(ex, ref)}
        unchanged = preference_metrics(ex, ref, frozen, .1)
        self.assertEqual(unchanged['ties'], 2)
        shifted = preference_metrics(ex, [r+torch.tensor([-1., 0.]) for r in ref], frozen, .1)
        self.assertEqual(shifted['wins'], 2)
        self.assertLess(shifted['loss'], unchanged['loss'])

    @unittest.skipUnless((WORK/'final').exists(), 'Final adapter not selected yet')
    def test_saved_adapter_and_readback(self):
        from safetensors import safe_open
        with safe_open(str(WORK / 'final' / 'adapter_model.safetensors'), framework='pt', device='cpu') as f:
            self.assertEqual(sum(f.get_tensor(k).numel() for k in f.keys()), 30474240)
            self.assertTrue(all(torch.isfinite(f.get_tensor(k)).all() for k in f.keys()))
            self.assertTrue(any(f.get_tensor(k).count_nonzero() for k in f.keys() if 'lora_B' in k))
        self.assertEqual((WORK/'final').resolve(), (WORK/'dpo/best').resolve())
        manifest = json.loads((DATA/'final.json').read_text())
        self.assertEqual(manifest['selection'], [
            str((WORK/stage/'best').resolve().relative_to(WORK)) for stage in ('sft', 'dpo')
        ])


if __name__ == '__main__':
    unittest.main()
