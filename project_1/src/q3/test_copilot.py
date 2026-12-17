"""Offline tests. No network or live learners."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import agents
from copilot import Copilot, Conflict, Store, public, retrieve


class FakeTeam:
    def __init__(self):
        self.verdict = 'correct'
        self.calls = []
        self.failures = 0

    async def ask(self, role, payload):
        self.calls.append((role, dict(payload)))
        if role == 'Designer':
            return dict(topic='Rank', question='What is the rank of I₂?',
                        answer='2', reasoning='Both columns are independent.', criterion='2')
        if role == 'Checker':
            self.failures -= 1
            return dict(valid=self.failures < 0, reason='Missing data')
        if role == 'Assessor':
            return dict(verdict=self.verdict, evidence='Check pivots.', remember='Confused about pivots.')
        return dict(feedback='Think about pivots.')


class Tests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.store = Store(self.path / 'demo.db')
        self.team = FakeTeam()
        self.app = Copilot(self.team, self.store)

    async def start(self, topic='rank'):
        return await self.app.start('a', self.store.get('a'), 'beginner', topic, 'auto')

    async def answer(self, text='2', action='answer'):
        return await self.app.respond('a', self.store.get('a'), text, action)

    async def test_hint_and_question_do_not_score(self):
        first = await self.start()
        self.assertNotIn('answer', first['item'])
        for action, text in [('hint', ''), ('question', 'Can I use elimination?'),
                             ('answer','先别告诉我答案，这一步对不对？')]:
            response = await self.answer(text, action)
            self.assertFalse(response['item']['finished'])
            self.assertEqual(response['memory']['count'], 0)
            self.assertNotIn('reasoning', response['item'])
            self.assertNotIn('solution', self.team.calls[-1][1])
        self.assertNotIn('Assessor', [c[0] for c in self.team.calls])

    async def test_retry_memory_isolation_and_reset(self):
        await self.start()
        self.team.verdict = 'incorrect'
        first = await self.answer('3')
        self.assertNotIn('answer', first['item'])
        self.team.verdict = 'correct'
        corrected = await self.answer()
        self.assertEqual(corrected['item']['answer'], '2')
        self.assertEqual(corrected['memory']['correct'], 0)
        self.assertEqual(corrected['memory']['count'], 1)
        self.assertEqual(public(Store(self.store.path).get('a')), corrected)
        self.assertIsNone(self.store.get('b')['active'])
        again = await self.start()
        self.assertEqual(again['item']['level'], 'easy')
        self.assertTrue(self.team.calls[-2][1]['memory'])
        await self.start('chain rule')
        self.assertFalse(self.team.calls[-2][1]['memory'])
        self.assertIsNone(self.team.calls[-2][1]['previous'])
        self.store.forget('a')
        self.assertEqual(self.store.get('a')['memory'], {})

    async def test_two_first_tries_raise_level(self):
        for _ in range(2):
            await self.start()
            await self.answer()
        self.assertEqual((await self.start())['item']['level'], 'hard')

    async def test_review_retry_and_atomicity(self):
        self.team.failures = 1
        await self.start()
        self.assertIn('repair', self.team.calls[2][1])
        self.team.failures = 2
        snapshot = self.store.get('a')
        with self.assertRaises(ValueError):
            await self.start()
        self.assertEqual(snapshot, self.store.get('a'))

    async def test_reveal_and_conflicting_tab(self):
        await self.start()
        state = self.store.get('a')
        revealed = await self.answer('', 'reveal')
        self.assertEqual(revealed['item']['answer'], '2')
        self.assertEqual(revealed['memory']['count'], 0)
        with self.assertRaises(Conflict):
            self.store.put('a', state)
        with self.assertRaises(Conflict):
            await self.answer()

    def test_budget_and_retrieval(self):
        path = self.path / 'calls.jsonl'
        with patch('agents.CAP', agents.RESERVE):
            agents.entry(path, dict(event='reserve', amount=agents.RESERVE))
            with self.assertRaises(RuntimeError):
                agents.entry(path, dict(event='reserve', amount=agents.RESERVE))
        self.assertTrue(retrieve('chain rule'))
        self.assertFalse(retrieve('number theory'))


if __name__ == '__main__':
    unittest.main()
