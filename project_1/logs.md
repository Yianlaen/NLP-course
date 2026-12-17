# Project 1 提示词日志

按任务保留用户指令原文、模型名和对应产物。记录生成内容、编写代码、分析实验和改变方案的请求，跳过仅调整措辞、排版或其他细节的往返。提交前依据题目要求整理到报告的 LLM Usage 一节。

## 2026-12-09 · 项目初始化

GPT-6 (Codex) 根据题目 PDF 建立了[报告提纲](12412807_Yihao_Jiang.md)，对应提交 `7cb5032`。

> 这里有一份 project pdf，你帮我像之前的作业一样整理一下，做一个初始 commit。

## 2026-12-09 · 项目参考资料调研

GPT-6 (Codex) 逐条调研题目 PDF 引用的 32 个不同网址，按章节整理为[参考资料摘要](reference_summaries.md)。

> 你打开 proj pdf 里的每一个连接，调研里面的内容，各自生成一段话的摘要，归纳所有摘要为一个 md 给我

## 2026-12-11 · 深化参考资料摘要

GPT-6 (Codex) 对照论文全文、项目文档与课堂调度源码，扩写了全部 32 条[参考资料笔记](reference_summaries.md)，补充方法细节、实验证据和项目用法。

> 这个一段话的摘要不够详细，你生成更细一个层次的摘要

## 2026-12-14 · 按研究问题、工作、结果与作者评价重写摘要

GPT-6.3 Astra（Codex）重写了 32 条[参考资料摘要](reference_summaries.md)，删除了项目用法。使用同一模型的低思考强度设置，分三批对照原文检查了实验数据、比较对象和观点归属。

> 我觉得你的 ref summary 很烂，你应该讲：
>
> 1. 文章是研究什么领域的什么问题
> 2. 文章做了什么
> 3. 文章得到了什么结果
> 4. 作者的评价是什么
>
> 至于怎么用，是多余的，你参考这四点，重新生成 ref summary，书写的时候，用低思考强度的模型检查

## 2026-12-14 · 重写研究背景与问题，检查每条摘要能否独立读懂

GPT-6.3 Astra（Codex）重写了 32 条[参考资料摘要](reference_summaries.md)。三个低思考强度的 GPT-6.3 Astra 子代理分组试读，仅凭摘要复述问题、做法、结果和作者判断。根据反馈补充了必要的背景和对照条件，再由第四个低思考强度子代理复读其中 17 条。

> 太短，领域和问题根本没讲清楚。你可以使用更长的文本，重做

> 首要任务是让低思考强度的 subagent 能完全理解，其次是精选需要展示的内容，不要太长，

## 2026-12-15 · 补充 NaturalThoughts 示例与实验结果

GPT-6（Codex）补全了[报告 Q1(1)](12412807_Yihao_Jiang.md#naturalthoughts) 中的两处 TODO。根据论文图 11 改写了物理题和简答，依据表 1 和表 4 总结了数据筛选与混合蒸馏的实验结果。

> 帮我把 TODO 填充一下

## 2026-12-15 · 绘制竖直圆周运动的受力图

GPT-6（Codex）用 SVG 绘制了[中文受力图](figures/vertical-circle-zh.svg)和[英文受力图](figures/vertical-circle-en.svg)，标出同一个小球在左右两端受到的拉力、重力及其合力。

> 你能给我画个画作为示意图吗，我没看懂

> 刚刚我没有提供 context，是：Question\
> A ball on a taut string moves in a vertical circle. At the leftmost\
> and rightmost points, which way does the net force point? Why doesn't\
> it point directly toward the center?\
> \
> Answer\
> At both points, the string pulls horizontally toward the center and\
> gravity pulls downward. The net force therefore points down and to\
> the right on the left side, and down and to the left on the right side.
> 这个的示意图，可以用 svg 画，就不用调用生图了

## 2026-12-16 · 补充 Matrix 实验并检查 Q1

GPT-6（Codex）根据 Matrix 论文图 8 和表 10 补充了报告 Q1(1) 的电信客服样例与实验对照，并对照题目和两篇论文检查了 Q1 的覆盖情况。方法段的修改建议留在对话中。

> 把 matrix 的 todo 也填充了，然后告诉我，我 q1 漏过了什么东西没讲吗？我感觉这两篇文章主体思想都挺简单的

## 2026-12-16 · 调研 Q1(2) 的模型接口与智能体框架

GPT-6（Codex）核对了 Codex CLI、OpenAI API 和 Microsoft Agent Framework 的调用方式，并在临时环境中通过微软框架调用本地 Qwen2.5-0.5B-Instruct。测试只验证接口连通性，输出未纳入训练集。

> 帮我看一下 q1(2) 的 api 怎么搞定，能不能用 codex，agent framework 用哪家的，我以前用微软的

本地接口测试使用了以下两条消息。

- Agent instructions — `You are a math tutor. Give a short answer.`
- User — `What is the derivative of x^2? Reply in one line.`

## 2026-12-16 · 确定训练数据配比与微积分泛化实验

GPT-6（Codex）将五类教学任务的配比、线性代数和概率统计的样本分配，以及用三门课的 Wiki 检验微积分教学能力的设想写入[实验计划](experiment_plan.md)。目前尚未生成数据或运行实验。

> 这些 data 需要是什么主题的？问答 pair？授课对话？

> 这个不错，就这么分配

> 我想知道科目应该保留多少？1500 条感觉不能提供很多科目，五门会不会也太多

> 你把这个记下来，记在仓库里，还有，我觉得到时候可以用 wiki 存储这两门课和微积分的知识，看看模型的泛化怎么样，能不能也教学微积分

## 2026-12-17 · Q1(2) 教材选取与原始素材试做

GPT-6（Codex）核对了题目、参考摘要和相关项目及论文原文。根据 Interactive Linear Algebra 与 OpenIntro Statistics 第四版整理了[两门课各 10 条原始素材](src/q1/seeds.json)，自拟误区、例题和参考答案，并在[实验计划](experiment_plan.md)中用条件概率演示五类任务的设计。此步未调用外部模型 API。

> 开始做 q1(2)，你 check 一下 ref summary，该怎么生成原始语料？比如说教科书？

## 2026-12-17 · Q1(2) 切分教材与生成请求

GPT-6（Codex）查阅了 LADR 第四版和 Harvard Stat 110 的公开配套练习，编写了[素材切分脚本](src/q1/prepare.py)、[概率知识点笔记](src/q1/stat110.json)、[生成脚本及提示词](src/q1/generate.py)与[离线测试](src/q1/test_q1.py)。由于 Blitzstein 与 Hwang 的官方教材禁止下载，概率笔记依据配套练习整理。仅生成了本地请求预览，未向模型发送。实际生成时按[脚本说明](src/q1/README.md)保留对应的请求文件、模型名及候选结果。

> 讲错了，我的意思是有没有更著名的教程，比如 LADR

> 可以，我们怎么切分它，并且喂给脚本生成呢

## 2026-12-17 · OpenIntro 切分及 Q1(2) 生成、评分和筛选

GPT-6（Codex）核对了 OpenIntro Statistics 的源码与授权，编写、执行并测试了[生成和筛选代码](src/q1/README.md)。生成和评审均使用 OpenAI API 的 `gpt-6-luna`，推理强度为 `low`，每次最多输出 2,048 个 token。产物见[训练集及对应元数据](data/q1/)。

> 有没有开源的 stats 教材

> openintro 吧，然后你给我介绍一下怎么切分，怎么 prompt gpt 去生成，就可以开始工作了，哦，你决定一个比较性价比的 gpt model，我只有这 100$ 额度

已按模型、阶段和请求 ID 在本地 `work/q1/call_prompts.jsonl` 复原 6,252 次请求的消息及所用输出结构名称，包含未完成的请求。具体提示词由 [generate.py](src/q1/generate.py)、[grade.py](src/q1/grade.py) 和 [audit.py](src/q1/audit.py) 构建。首批提示、原始材料、逐次评审与用量记录仅保存在本地，提交前依据报告要求整理。

| 阶段 | 请求数 | 提示内容 |
|---|---:|---|
| 教学示范 | 1,319 | 根据任务、难度和教材片段写学生输入及教师回答 |
| 偏好候选 | 854 | 根据同一段学生历史写两种教学回答 |
| 评分 | 2,123 | 检查题干与数学正确性，按照 0–9 分评价回答并选择较优者 |
| 复查 | 65 | 把任务说明移至系统消息，复查可能把元数据当成学生抄写内容的拒绝项 |
| 数学复核 | 1,891 | 隐去其他回答和评分，复算教师各轮的关键结论 |

前两项包含最早隔离的 20 次试跑。记录到用量的请求按保守费率估计 1.562644 美元，另外 21 次未拿到用量，按每次 0.005 美元预留，合计 1.667644 美元。实际费用以平台账单为准。

## 2026-12-17 · 撰写报告 Q1(2)

GPT-6（Codex）依据生成与筛选代码、请求和评审记录及导出的训练集，撰写了[报告 Q1(2)](12412807_Yihao_Jiang.md)。内容包括教材选取与切分、五类教学任务、提示词构造、偏好对排序、数学复核、去重、配额和筛选结果，并核对了条件概率示例及回复顺序统计。

> 好吧，可能 astra 是用来干活的里面最便宜的。你把我们的整个流程，从敲定 textbook，划分五个类型的 data，到如何生成，如何筛选，具体的算法或者代码是什么，写进报告

## 2026-12-17 · 评估 Q2 本地微调方案

GPT-6（Codex）核对了题目第 6 页和 OpenAI 自助微调服务的可用性，在本机 RTX 4070 Ti 上验证了 PyTorch 的 BF16 矩阵运算和反向传播。按 Qwen2.5-0.5B 默认对话模板统计，SFT 对话最长为 569 个 token，偏好数据中单个回答连同输入最长为 513 个 token。建议先在本机用 LoRA 试跑 SFT 和 DPO，再根据峰值显存确定批量大小。此次未训练模型。

> 我之后再微调报告，先想想 q2 怎么做？一定要租服务器微调吗？openai 有没有微调服务？

## 2026-12-17 · 测试本地 LoRA 显存需求

GPT-6（Codex）在 RTX 4070 Ti 上按 Qwen2.5 的 3B 和 7B 配置初始化随机权重，用模拟输入分别测试了 3 步 SFT 和 3 步 DPO。每条序列 576 个 token，每批 1 条示范或 1 对偏好回答，LoRA 秩为 16，启用梯度检查点并预计算 DPO 参考模型的对数概率。3B BF16 LoRA 的 PyTorch 峰值分配显存分别为 7.32 和 8.55 GiB，7B NF4 QLoRA 分别为 6.89 和 8.15 GiB。测试仅验证显存需求，未使用 Q1 数据或预训练权重。

> 我们本地支持更大的模型的 lora 吗？

## 2026-12-17 · 比较 Qwen3.5-4B 的微调方案

GPT-6（Codex）核对了前两次作业、项目第 6 页及官方模型卡。Qwen3.5-4B 和 Qwen3.5-4B-Base 的文本架构配置相同。使用后训练版分词器和聊天模板统计 Q1 的 1,000 条示范和 500 对偏好数据，最长序列分别为 569 和 504 个 token。按回答本身的 token 数统计，482 对的首选回答更长，评测应单独检查长度偏差。

在 RTX 4070 Ti 上仅用文本模型架构、随机权重及模拟输入测试训练步骤。LoRA 秩为 16，每批 1 条示范或 1 对回答，使用 Flash Linear Attention、梯度检查点、分块计算交叉熵和预计算的 DPO 参考对数概率。BF16 LoRA 和 NF4 QLoRA 的 PyTorch 峰值分配显存分别为 8.66 和 3.71 GiB。将实际序列长度向上归入测试长度，按预热后的耗时中位数推算，3 轮 SFT 和 1 轮 DPO 的计算时间分别约为 26 和 28 分钟。未加载实际模型权重，未测量收敛情况或教学效果。

> 能不能用 qwen 3.5 4b ? 我相信老师会允许我们用更新更大的模型，但是我想知道，这样的模型，我们还能不能有效地 lora 在这张 4070ti 上，以及，8h 能不能训练出比较好的收敛的结果

> 我觉得不对，qwen2.5 就是直接用 post trained model 开始做微调的，之前的作业任务也是这样，你直接用 base 会不会太慢了？还是说效果应该会更好？

## 2026-12-17 · Q2 正式训练、Q3 教学原型与 Q4 路演调研

> 老师不会对模型有严格要求，就用这个 qwen3.5 4b post trained，我要睡了，8h 后我要看到成功训练好的成果，如果你发现“这意味着模型只要学会偏好长回答，就有可能取得很高的偏好准确率，却未必真正改善教学质量。”这个问题实际出现，你可以重新生成数据，进行各种微调，只要别把 api 额度花光就行；我觉得不需要换模型做实验了；如果你很快就结束了，那也行。之后你查看一下 q3，先做一个原型出来，就用 Microsoft agent framework，然后告诉我，这个 q3 是用 api 好，还是直接用 q2 训练完的 model 好（作为展示用途的话），如果 q3 用 api 做，那 q2 你报告里再附上一些简单的训练完的模型的展示。然后你再调研一下 q4，roadshow 一般要做什么，q4 的 report 也由你建议写点什么，presentation 就先等我明天起来再说

GPT-6（Codex）编写训练、验证和生成脚本，检查 Q1 训练与验证片段的隔离情况，用相同数学题配上相反的篇幅要求诊断 DPO 偏好。训练模型为 Qwen/Qwen3.5-4B 后训练版，未更换模型。Q1 对话按官方非思考模板编码，演示和诊断输入分别见 `data/q2/questions.jsonl`、`data/q2/probe.jsonl`。首个训练进程在第二轮被中断，已分开归档。记录结果取自后台从头执行的完整实验。

Q3 使用 Microsoft Agent Framework 和 GPT-6 Luna。角色指令见 `src/q3/agents.py`，按角色传入的内容由 `copilot.py` 构造。模拟学生资料及回复见 `record.py`、`cases.py` 和 `static/replay.json`，测试结果保存在 `data/q3/`。每次模型调用的实际指令、输入和用量记录在本地 `work/q3/calls.jsonl` 中，包含修复前的案例，提交前再筛查其中的个人信息。

GPT-6（Codex）阅读 OpenMAIC 的说明和课堂调度实现，整理 Q3 的角色分工、记忆流程和四个案例。Q4 的路演调研、竞品比较、假设性预算和英文报告建议见 `q4_roadshow.md`。尚未制作 PPT。

初版 DPO 的 6 道单数字题都输出了额外步骤。Codex 用 `src/q2/contrast.py` 编写 18 类可验算的题型，补充 360 条示范和 594 对偏好回答，继续在同一模型上训练。指令和回复保存于 `data/q2/instruction.jsonl` 和 `contrast.jsonl`，独立的新题见 `data/q2/transfer.jsonl`。这一步没有发出额外的付费请求。

训练结束后使用 `demo.py` 对四个适配器分别做 12 次贪心生成，并对初版和调整版 DPO 分别做 16 次新题生成。打包后用解压文件复测一次特征值问题。最终权重选择见 `data/q2/final.json`。GPT-6（Codex）据实测输出补充 Q2 报告和示例，并给 Q4 写入一段包含假设性预算的英文草稿。Q3 研发和测试期间共 55 次 GPT-6 Luna 调用，记录到 22,643 个输入和 7,333 个输出 token，本地保守估计 0.006522 美元。

## 2026-12-17 · 简化 Q2 训练与报告

> 为什么 dpo 阶段和长度微调阶段都有长度相关的内容，我觉得 overly complicated，不需要这么精调效果，超出了 project 的范围，你尝试把它变得简单一些，允许你重新训练模型

Codex 将上一条记录中的长度诊断题、额外数据、补训脚本和旧权重包保存在本机 `work/q2/archive-length/`，该记录中的 Q2 旧文件路径相对于此目录。20 道长度诊断题和配套答案由 GPT 6.3 Astra 编写。正式流程仅用 Q1 的示范和偏好对，沿用最优的 SFT 第 2 轮权重，再做 1 轮 DPO。两个阶段共用的教学示例输入见 `data/q2/questions.jsonl`。

DPO 训练完成后，50 对验证样本的损失从 0.6931 降至 0.2773。Codex 依据 `data/q2/dpo/responses.jsonl` 更新报告中的两个示例和一个计算错误，另用解压后的适配器复现了条件概率示例。

## 2026-12-17 · Q2 微调前后对照

> 能不能比较一下 base 和 trained，在 demo 里

Codex 在 `src/q2/demo.py` 中加入微调前后的对照。Base 使用未加载本项目 LoRA 的后训练版 Qwen3.5-4B，Trained 使用 SFT 后继续做 DPO 的最终适配器。三组模型共用 `data/q2/questions.jsonl` 中的 6 个输入和相同的解码设置。回复原文保存在 `data/q2/` 下的 `base`、`sft` 和 `dpo` 目录中。报告选取零空间和条件概率两个例子。此次只进行本地推理。
