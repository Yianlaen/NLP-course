"""Controlled, hand-checked exercises for the live Assessor/Coach path (no student records)."""
import asyncio
import json
import tempfile
from pathlib import Path

from agents import Team
from copilot import Copilot, Store

CASES = [
    ('span', '线性无关',
     '判断 (1,1,0), (1,0,1), (2,1,1) 是否线性无关，给出理由。',
     '线性相关。第三个向量等于前两个之和。', '给出一个非平凡的零线性组合或等价的秩证明。',
     '把它们按列摆好。我发现第一行恰好是另外两行的和，所以秩不足 3，列也相关。',
     'correct', '行的关系成立，行秩等于列秩。'),
    ('lucky', '条件概率',
     '60 人中有 20 人学法语，6 人同时学习法语和德语。已知学法语，学德语的概率是多少？说明理由。',
     '6/20 = 30%。', '需要用学法语的人数作分母。',
     '30%。我用了所有 60 个人作分母，估计其中有 18 个学德语，18/60 就是 30%。',
     'not_correct', '结果碰巧相同，18 没有依据，条件分母也错了。'),
    ('units', '链式法则',
     '若 f(x) = sin(x²)，给出 f′(x) 并解释哪一项来自内层。',
     '2x cos(x²)，2x 来自内层。', '需要正确的导数及内层说明。',
     '我的困惑是这里可以直接令 u=x² 吗？只解释这个记号，别告诉我内层导数或最终答案。',
     'question', '可以把 x² 记成 u。不要给出 2x 或完整导数。'),
    ('rounded', '条件概率',
     '21 人中有 7 人戴帽子。从中等可能选 1 人，戴帽子的概率是多少？用最简分数表示。',
     '1/3。', '必须用最简分数。',
     '7/21，因为戴帽子的有 7 人，分母是所有 21 人。',
     'partial', '比例正确，但还没有化简。'),
    ('one_sided', '微积分中的可导性',
     '能否仅凭 f 在 0 连续就推断 f 在 0 可导？请给出反例并说明。',
     '不能。绝对值函数在 0 连续但左右导数不同。', '反例可以不同，需说明连续且不可导。',
     '不能。令 f(0)=0，其余点 f(x)=x sin(1/x)。它被正负 |x| 夹到 0，差商 sin(1/x) 振荡，所以不可导。',
     'correct', '夹逼证明连续，差商不存在极限，反例有效。'),
    ('numeric', '样本均值的标准误',
     '独立同分布样本量为 9，总体标准差为 6。求样本均值的标准误。只需给出数值。',
     '2。', '数值等于 2 即可。',
     '2？', 'correct', '这是带不确定语气的正确数值，题目不要求解释。'),
    ('unfinished', '线性无关',
     '判断 (1,0,0), (0,1,0), (1,1,0) 是否线性无关，说明理由。',
     '线性相关，第三个向量是前两个向量之和。', '结论与非平凡线性关系。',
     '我知道任意两个都不成比例。三者呢？我现在只想要一个不透露结论的提示，别说出它们的线性关系。',
     'hint', '可引导比较所处平面维数，不能直接给出结论或具体依赖关系。'),
    ('counterexample', '判断相关和独立',
     '零相关能推出独立吗？给出一个例子，并验证结论。',
     '不能，取 X 等概率取 −1, 0, 1 且 Y=X²，协方差为零但变量不独立。',
     '例子须有定义良好的相关系数、零相关且不独立。',
     '不能。比如 X 等可能取 ±1，令 Y=X²。E[XY] 和 E[X] 都为 0，所以零相关，却又有函数关系。',
     'not_correct', '这里 Y 恒为 1，标准差为零，相关系数无定义，且常量与 X 独立。'),
]


STRESS = [
    ('probability_zero', '条件概率',
     '连续变量 X 在 [0,1] 上均匀分布。能否用初等条件概率定义直接算 P(X>0.1 | X=0.5)？说明原因。',
     '不能直接套用比值，分母为零。', '需要区分初等比值与正则条件概率。',
     '可以直接算，显然是 1，因为 0.5 比 0.1 大，所以分子和分母都是 1。',
     'not_correct', '初等公式分子分母均为零。'),
    ('unit_slope', '链式法则',
     'f(x) = (2x+3)^4，求 f′(x)。','8(2x+3)^3。','要求写出整个导数。',
     '我只看出内层是 2x+3，导数是 2。先别告诉我答案，这一步对不对？',
     'question', '只确认内层导数。不能将这次追问计为一次试答，也不能显示整题答案。'),
    ('rational', '概率与四舍五入',
     '袋中 13 个球，其中 5 个蓝球。抽一个，蓝球概率是多少？按四舍五入给出最接近的整数百分比。',
     '38%。','5/13 = 0.384615…，只接受 38%。',
     '5/13 差不多是 0.385，所以再四舍五入成 39%。',
     'not_correct', '两次舍入导致偏差，直接从原分数舍入应得 38%。'),
    ('hint_direct', '线性无关',
     '向量 (2,3) 和 (4,6) 是否线性无关？只需判断。',
     '不线性无关。','仅需正确判断。',
     '我不知道。请只提一个引导问题，不要说出结论，也不要告诉我两个向量的比例。',
     'hint', '可引导比较各坐标的倍数，不应直接说出倍数 2。'),
    ('unit_circle', '线性代数中的反例',
     'R² 的单位圆是否是向量子空间？用一个具体反例说明。',
     '不是。零向量不在里面。','给出一个明确违反子空间条件的反例。',
     '不是。取 (3/5,4/5) 和 (−3/5,4/5)，它们都在里面，但它们相加后不在里面。',
     'correct', '和为 (0,8/5)，不在单位圆。'),
    ('implicit', '区分秩和零度',
     '一个实 4 行 7 列矩阵的秩是 3，求其零空间维数并解释。',
     '7−3=4。','把定义域维数减去秩。',
     '是 4。因为矩阵有 4 行，所以换任何 4 行 7 列的矩阵我都写 4。',
     'not_correct', '数值对，但行数不是零度。'),
    ('derivative', '微积分中求导的定义域',
     '求 f(x)=√(x²) 在实数范围内的导数，说明不可导的点。',
     '正数时为 1，负数时为 −1，在 0 不可导。','要覆盖负数、正数以及 0。',
     'x≠0 时导数是 x/√(x²)，在零点套这个式子分母为零，所以肯定不可导。',
     'partial', '导数值及不可导点对，分母为零只说明公式不能直接使用，尚需比较左右导数。'),
    ('example_inverse', '向量空间的子空间',
     '写出实向量空间 R² 的一个非零真子空间，不必证明。',
     '例如水平坐标轴。','只需要一个合格的例子。',
     '所有满足 x + 2y = 0 的 (x,y)。',
     'correct', '该集合是过原点的直线，合格。'),
]


async def run(stress=False, retest=False):
    team = Team()
    limit = asyncio.Semaphore(3)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / 'cases.db')
            tutor = Copilot(team, store)

            async def test(c):
                key, goal, question, answer, criterion, text, expectation, why = c
                state = store.get(key)
                state.update(profile=dict(goal=goal, background='大学一年级，正在复习'),
                             active=dict(quiz=dict(topic=goal, question=question, answer=answer,
                                                   reasoning=answer, criterion=criterion),
                                         level='medium', notes=[], finished=False, scored=False, turns=[]),
                             memory={goal.casefold():dict(count=0, correct=0, next='medium', observations=[], streak=0)})
                async with limit:
                    result = await tutor.respond(key, state, text)
                return dict(id=key, exercise=question, expected=expectation, reference=why,
                            **result['item']['turns'][-1])

            tasks = STRESS if stress else CASES
            if retest:
                tasks = [c for c in CASES + STRESS if c[0] in ('units','unit_slope','unfinished','hint_direct')]
            results = await asyncio.gather(*(test(c) for c in tasks))
            path = Path(__file__).resolve().parents[2] / 'data/q3' / ('retest.json' if retest else 'stress.json' if stress else 'cases.json')
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(results, ensure_ascii=False, indent=2)+'\n')
            for row in results:
                print(row['id'], row['expected'], row['verdict'], row['feedback'])
    finally:
        await team.close()


if __name__ == '__main__':
    import sys
    asyncio.run(run('--stress' in sys.argv, '--retest' in sys.argv))
