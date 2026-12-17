# Project 1 · 个性化数学辅导

[课程报告草稿](12412807_Yihao_Jiang.md) · [实验计划](experiment_plan.md) · [参考资料摘要](reference_summaries.md) · [LLM 提示词记录](logs.md)

| 任务 | 实现与资料 | 实验产物 |
|---|---|---|
| Q1 教学数据合成 | [教材切分、生成与筛选](src/q1/README.md) | [1,000 条教学对话和 500 对偏好回答](data/q1/) |
| Q2 模型微调 | [Qwen3.5-4B 的 SFT 和 DPO](src/q2/README.md) | [微调前后回答对比](data/q2/results.html) |
| Q3 教学助手 | [Microsoft Agent Framework 原型](src/q3/README.md) | [课堂回放](data/q3/replay.html)和[案例记录](data/q3/) |
| Q4 商业计划 | [路演调研与竞品比较](q4_roadshow.md) | 报告第 4 节的融资方案草稿 |

在本地浏览器打开两个 HTML 文件即可离线查看。Q2 使用本地模型。Q3 的实时辅导通过 OpenAI API 调用 GPT-6 Luna，课堂回放使用已记录的回复。

各部分的运行命令从仓库根目录执行。LoRA 权重、API 调用明细和本地学习记录保存在 Git 忽略的 `project_1/work/` 中。
