# Q1(2) 从教材合成教学对话

[训练数据](../../data/q1/)包含英文 SFT 对话和偏好对。正式训练读取 `sft.jsonl` 和 `preference.jsonl`。`metadata.jsonl` 按文件名和从 1 开始的行号对应原始出处、内容类别、生成请求 ID 和评审结果。模型输出有误的可能，评分属于自动评审。

## 1. 以完整的数学内容为单位切分

- **线性代数**选取 Sheldon Axler 的 [Linear Algebra Done Right 第四版](https://linear.axler.net/)（CC BY-NC）中的 13 个 HTML 小节。按定义或定理打开一个片段，合并紧接的证明或例题，保留中间的过渡段、公式和原文锚点。例如 [Definition 2.15](https://ladr.pretext.plus/x2spli.html#x2spli-4-6) 与 Example 2.16 形成 `ladr-2.15`。跳过依赖图片、超过 5,000 字符或出现部分跨段引用的块。本次得到 134 个片段。
- **概率统计**选取 Diez、Çetinkaya-Rundel 和 Barr 的 [OpenIntro Statistics 第四版](https://www.openintro.org/book/os/)（[CC BY-SA 3.0](https://github.com/OpenIntroStat/openintro-statistics/blob/master/LICENSE.md)）第 3–7 章。固定 Git 版本，读取每章主 TeX 文件，一个 `onebox` 结论框或一个含解答的 `nexample` 例题构成一块。保留源码行号，去除注释，跳过外部图表、未解析数据宏和人工确认缺少上下文的例题。例如 [条件概率](https://github.com/OpenIntroStat/openintro-statistics/blob/fee25091fb24e89c36296fd67c48c1fcf7a93b6e/ch_probability/TeX/ch_probability.tex#L1058-L1064) 对应 `os4-3-1058`。共保留 65 个结论框和 21 个例题。
- 两门课都过滤微积分关键词，微积分留作泛化评测。`seeds.json` 与 `stat110.json` 是早期试样，未混入本轮数据。原文片段、生成请求、评审和用量保存在本地 `project_1/work/q1/`，已由 Git 忽略。

## 2. 用 GPT 生成原始候选

[generate.py](generate.py) 中的 `SYSTEM` 指定模型同时编写师生双方的话，使用自拟的情境和数字，核对数学条件，避免原文、章节引用和生成指令进入学生发言。动态部分指定任务、难度、主题和一个背景片段。输出使用结构化字段，脚本再拼成对话。

例如用条件概率片段生成批改任务，要求学生在提问中写出完整题目和自己的错误尝试。教师先找出第一处错误，再解释如何修正。对多轮辅导，先写一至两轮历史，再让学生针对先前回答继续追问。SFT 生成一个教学示范。偏好任务为同一段历史和同一个最后问题提供两份候选回复，一份针对具体困难，另一份可以略去关键理由。优劣由下一步判定。

首批 20 条试样中出现学生原样输出指令的情况，已隔离在 `work/q1/pilot/`。随后在提示中明确区分作者、学生和教师，把背景片段用标签界定，并加入回显检查。

## 3. 评分、计算复核与配额

1. 检查轮次、空消息、指令回显、微积分关键词及同一对内完全相同的回复。
2. [grade.py](grade.py) 在新的请求中给出教学任务和对话，由同一型号模型检查上下文、数学与教学质量。对偏好对按 ID 打乱展示顺序，在同一次评审中分别给 0–9 分，再选择较好的一方或平局。最初有部分评审把任务元数据当成学生抄写的指令。新版把任务标准移到了系统提示中，旧版可疑拒绝项单独复查。
3. SFT 和优选回答须经模型判为数学正确、评分至少 7 分。偏好对要求两份回答均被判为正确，评判须与分差一致，排除平局。相差 2–3 分的组合在选取时加 1 分。[audit.py](audit.py) 仅向模型展示待学习的对话，再次复算教师的数学陈述，隐藏备选回答和先前评分。
4. [curate.py](curate.py) 排除与对应教材片段有连续 14 个英文词或数字重叠的样本，将数字归一化，按词三元组 Jaccard 相似度 0.72 排除近似问题或同对近似回复。按两门课和五类任务配额选取。三项难度是生成时指定的目标，无人工难度标定。

## 4. 运行

从仓库根目录使用项目虚拟环境。首次解析要下载教材。已缓存时可离线运行以下命令，无需 API key。

```bash
.venv/bin/python -m pip install -r project_1/src/q1/requirements.txt
.venv/bin/python project_1/src/q1/prepare.py
.venv/bin/python project_1/src/q1/test_q1.py
```

生成请求只写本地文件。以下命令可复建这批英文请求的计划。省略 `--per-subject` 时默认每科 5 条。用 `--language Chinese` 可切换语言。`--append` 保留原计划并按请求内容去重，省略时替换对应的请求文件。

```bash
.venv/bin/python project_1/src/q1/generate.py plan --per-subject 700
.venv/bin/python project_1/src/q1/generate.py plan --kind preference --seed 135 --per-subject 450
.venv/bin/python project_1/src/q1/generate.py plan --task dialogue --per-subject 40 --seed 218 --append
.venv/bin/python project_1/src/q1/generate.py plan --kind preference --task dialogue --per-subject 20 --seed 317 --append
.venv/bin/python project_1/src/q1/generate.py plan --task quiz --per-subject 14 --seed 92 --append
.venv/bin/python project_1/src/q1/generate.py plan --task solution --per-subject 12 --seed 93 --append
.venv/bin/python project_1/src/q1/generate.py plan --task concept --per-subject 10 --seed 94 --append
.venv/bin/python project_1/src/q1/generate.py plan --task solution --subject probability_statistics --per-subject 24 --seed 131 --append
.venv/bin/python project_1/src/q1/generate.py plan --task quiz --subject probability_statistics --per-subject 20 --seed 132 --append
```

下面的生成、评分和复核会把相应请求发给 OpenAI 并消耗额度。使用环境变量 `OPENAI_API_KEY`，`--limit` 控制当次最多新增的请求数。首次调试可将限制改为 2。脚本按阶段和请求 ID 跳过已尝试的条目，失败时同样跳过。模型输出、请求成功率及最终入选记录可能变化。若有缺口，按缺失任务追加请求并再次生成、评分和复核。

```bash
.venv/bin/python project_1/src/q1/generate.py run --limit 1309
.venv/bin/python project_1/src/q1/generate.py run --kind preference --limit 844
.venv/bin/python project_1/src/q1/grade.py --limit 2153
.venv/bin/python project_1/src/q1/grade.py --recheck --limit 100
.venv/bin/python project_1/src/q1/audit.py --limit 2153
```

`curate.py` 在本地运行，默认显示剩余配额，添加 `--export` 后在配额满足时写入数据文件。

```bash
.venv/bin/python project_1/src/q1/curate.py --export
```

[meter.py](meter.py) 固定使用 [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) 标准服务、低推理强度和每次最多 2,048 个输出 token。用 Linux 文件锁对本地 `usage.jsonl` 记账，每次预留 0.005 美元，拿到用量后按每百万输入 0.125 美元（全部按默认缓存写入价计）、输出 0.50 美元向上取整，未取得用量的请求保留预留额。累计估算上限为 5 美元，仅覆盖这份本地账本记录的调用。清理该文件会重置本地计数。实际费用与赠送额度扣减以平台账单为准。
