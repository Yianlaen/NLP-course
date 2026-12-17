"""Record a real API conversation using a synthetic profile, isolated from the live classroom."""
import asyncio
import json
import tempfile
from pathlib import Path

from agents import Team
from copilot import Copilot, Store

GOAL = '理解条件概率的分母。请用社团调查出题，已知参加摄影社，求同时参加绘画社的条件概率。'
BACKGROUND = '大学一年级，学过比例，常常把全班人数当成分母。'


async def main():
    team = Team()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            db = Store(Path(tmp)/'sample.sqlite3')
            tutor = Copilot(team, db)
            frames = [await tutor.start('sample', db.get('sample'), BACKGROUND, GOAL, 'easy')]
            print(frames[0]['item'])
            for action, text in [('answer', '我用两个社团都参加的人数除以调查总人数，应该就行了吧？'),
                                 ('hint', ''), ('answer', 'x')]:
                state = db.get('sample')
                if state['active']['finished']:
                    break
                if text == 'x':
                    # Demonstration of a corrected attempt. Use the exercise's generated numbers.
                    text = ('已知是摄影社成员，所以分母只算摄影社人数，分子算两社都参加的人数。我的结果是'
                            + state['active']['quiz']['answer'])
                frame = await tutor.respond('sample', state, text, action)
                print(frame['item']['turns'][-1])
                frames.append(frame)
            if not frames[-1]['item']['finished']:
                frames.append(await tutor.respond('sample', db.get('sample'), '', 'reveal'))
            frames.append(await tutor.start('sample', db.get('sample'), BACKGROUND, GOAL, 'auto'))
            print(frames[-1]['item'])
            path = Path(__file__).with_name('static')/'replay.json'
            path.write_text(json.dumps(frames, ensure_ascii=False, indent=2)+'\n')
    finally:
        await team.close()


if __name__ == '__main__':
    asyncio.run(main())
