"""A learner-scoped state machine for exercise design, checking, assessment and coaching."""
import json
import re
import sqlite3
import time
from contextlib import closing
from pathlib import Path

from agents import WORK

WIKI = json.loads(Path(__file__).with_name('wiki.json').read_text())
LEVELS = ('easy', 'medium', 'hard')


def retrieve(goal):
    hits = [(max((len(t) for t in a['terms'] if t.casefold() in goal.casefold()), default=0), a)
            for a in WIKI]
    return [dict(title=a['title'], note=a['note']) for score, a in
            sorted(hits, key=lambda p: -p[0]) if score][:2]


class Conflict(Exception):
    pass


class Store:
    """Compare revisions after slow model calls so a stale tab cannot overwrite a newer turn."""
    def __init__(self, path=WORK / 'learners.sqlite3'):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(path)) as db:
            db.execute('CREATE TABLE IF NOT EXISTS learners (id TEXT PRIMARY KEY, rev INTEGER, data TEXT)')

    def get(self, key):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute('SELECT data FROM learners WHERE id=?', (key,)).fetchone()
        return json.loads(row[0]) if row else dict(rev=0, history=[], active=None, memory={})

    def put(self, key, state):
        rev = state['rev']
        state['rev'] += 1
        text = json.dumps(state, ensure_ascii=False)
        with closing(sqlite3.connect(self.path)) as db, db:
            if rev:
                cur = db.execute('UPDATE learners SET rev=?,data=? WHERE id=? AND rev=?',
                                 (rev+1, text, key, rev))
            else:
                cur = db.execute('INSERT OR IGNORE INTO learners VALUES (?,?,?)', (key, 1, text))
            if cur.rowcount != 1:
                raise Conflict('Conflicting activity. Refresh the page.')

    def forget(self, key):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('DELETE FROM learners WHERE id=?', (key,))


def public(state):
    """Only release the key after a correct answer or an explicit request to finish."""
    profile = state.get('profile', {})
    focus = profile.get('goal', '').casefold()
    slot = state['memory'].get(focus, {})
    current = state['active']
    item = None
    if current:
        q = current['quiz']
        item = dict(topic=q['topic'], question=q['question'], level=current['level'],
                    finished=current['finished'], turns=current['turns'], notes=current['notes'])
        if current['finished']:
            item.update(answer=q['answer'], reasoning=q['reasoning'])
    return dict(rev=state['rev'], profile=profile, item=item,
                memory={k: slot[k] for k in ('count','correct','next','observations') if k in slot},
                history=state['history'][-6:])


class Copilot:
    def __init__(self, team, db):
        self.team, self.db = team, db

    async def start(self, key, state, background, goal, level):
        # A memory belongs to a single learner and goal. Cross-goal evidence is not reused.
        slot = state['memory'].setdefault(goal.casefold(), dict(count=0, correct=0, next='medium',
                                                                observations=[], streak=0))
        level = slot['next'] if level == 'auto' else level
        profile = dict(background=background, goal=goal)
        notes = retrieve(goal)
        previous = state.get('active')
        context = {**profile, 'level': level, 'memory': slot['observations'][-3:],
                   'notes': notes, 'previous': previous['quiz']['question'] if previous and
                   state.get('profile', {}).get('goal','').casefold() == goal.casefold() else None}
        for attempt in range(2):
            quiz = await self.team.ask('Designer', context)
            review = await self.team.ask('Checker', dict(profile=profile, level=level, quiz=quiz))
            if review['valid']:
                break
            context['repair'] = dict(previous=quiz, reason=review['reason'])
        else:
            raise ValueError('Question failed both reviews. Please refine the learning goal.')
        state.update(profile=profile, active=dict(quiz=quiz, level=level, turns=[], finished=False,
                                                 notes=[a['title'] for a in notes], scored=False))
        self.db.put(key, state)
        return public(state)

    async def respond(self, key, state, text, action='answer'):
        item = state['active']
        if not item or item['finished']:
            raise Conflict('Start a new question first.')
        profile = state['profile']
        slot = state['memory'][profile['goal'].casefold()]
        if action == 'reveal':
            item['finished'] = True
            self.db.put(key, state)
            return public(state)
        # Explicit requests for help never count as a first attempt. These patterns
        # also cover students typing a direct request into the answer box.
        if action == 'answer':
            if re.search(r'(只.{0,5}提示|只.{0,4}引导问题|hint only|just (?:a |one )?hint)', text, re.I):
                action = 'hint'
            elif re.search(r'(只解释|这一步对不对|别告诉我|不要告诉我|不[要想]公布答案|do not (?:give|tell) me|only explain)', text, re.I):
                action = 'question'
        if action == 'hint' and not text:
            text = 'Hint only. Do not give the answer.' if profile['goal'].isascii() else '只给一个提示，先不要公布答案。'
        context = dict(profile=profile, history=item['turns'][-4:], student=text, level=item['level'])
        quiz = item['quiz']
        if action in ('hint', 'question'):
            decision = dict(verdict=action, evidence='', remember='')
        else:
            decision = await self.team.ask('Assessor', dict(**context, quiz=quiz))
        verdict = decision['verdict']
        teacher = dict(**context, question=quiz['question'], verdict=verdict,
                       memory=slot['observations'][-2:])
        if verdict not in ('question', 'hint'):
            teacher['evidence'] = decision['evidence']
        if verdict == 'correct':
            teacher['solution'] = quiz['reasoning']
        feedback = (await self.team.ask('Coach', teacher))['feedback']
        item['turns'].append(dict(student=text, feedback=feedback, verdict=verdict))
        item['finished'] = verdict == 'correct'
        if verdict in ('correct', 'incorrect', 'partial'):
            # Count one first attempt per exercise. A correction is useful evidence, not a second quiz.
            if not item['scored']:
                slot['count'] += 1
                slot['correct'] += int(verdict == 'correct')
                slot['streak'] = slot['streak']+1 if verdict == 'correct' else 0
                change = 1 if slot['streak'] >= 2 else (-1 if verdict == 'incorrect' else 0)
                slot['next'] = LEVELS[max(0, min(2, LEVELS.index(item['level'])+change))]
                if change > 0:
                    slot['streak'] = 0
                item['scored'] = True
            if decision['remember'].strip():
                slot['observations'] = (slot['observations'] + [decision['remember'][:220]])[-3:]
            state['history'] = (state['history']+[dict(topic=quiz['topic'], verdict=verdict,
                                                       time=int(time.time()), level=item['level'])])[-12:]
        self.db.put(key, state)
        return public(state)
