# Q2 · Qwen3.5-4B 教学微调

使用 Q1 筛选的对话和偏好对，在本地对后训练版 `Qwen/Qwen3.5-4B` 做 SFT，再做 DPO。只训练文本主干的 LoRA 参数，关闭思考模式。训练和推理均不调用付费 API。

## 查看结果

打开 `project_1/data/q2/results.html`，逐题对比微调前后的回复。Base 是本项目选用的后训练版 Qwen3.5-4B，Trained 是对它做完 SFT 和 DPO 的版本。勾选「同时显示 SFT 中间结果」可查看只完成 SFT 时的回答。页面保留了原文，标明达到输出上限的回答，并提供独立的核对标准。

在仓库根目录执行以下命令。第一条对比自选问题，第二条运行全部 6 个示例，第三条运行测试。

```bash
./project_1/src/q2/run.sh demo.py --compare "I got 7/84 for P(art given Spanish). Seven students take both subjects, 28 take Spanish and the class has 84 students. What did I get wrong?"
./project_1/src/q2/run.sh demo.py --compare
./project_1/src/q2/run.sh test_q2.py -v
```

`--compare` 在同一份模型权重上先禁用 LoRA，再启用 LoRA。可用 `--out "$PWD/comparison.jsonl"` 保存结果。脚本会切换到 `src/q2/`，相对路径会从该目录解析。单独使用 `--base` 可以直接加载原模型。两者都省略时默认加载最终适配器。

## 训练流程

1. `data.py` 按教材片段划分 Q1 数据。两阶段共用 198 个训练片段和 22 个验证片段，分别得到 900/100 条对话和 450/50 对偏好回答。样本编号见 `data/q2/split.json`。
2. `model.py` 冻结原模型，在注意力和前馈投影上添加 LoRA（秩 16，缩放参数 32）。使用 BF16、AdamW、梯度检查点和每 8 条样本一次的参数更新。
3. `train.py sft` 只对最后一条教师回复和结束标记计算交叉熵。峰值学习率为 5e-5，共训练 3 轮。按验证集上每个目标 token 的平均损失选择第 2 轮。
4. `train.py dpo` 保存 SFT 对每对回答的对数概率差，以此为基准更新同一个适配器。峰值学习率为 5e-6，β 为 0.1，训练 1 轮。
5. `demo.py` 用同一组 6 道题分别测试原模型、SFT 模型和最终模型。贪心解码最多生成 256 个 token。只将 `questions.jsonl` 中的对话传给模型。`results.py` 核对三组输入，生成结果页并记录最终权重的 SHA-256。

## 从头复现

原实验使用 Linux、Python 3.14、PyTorch 2.13.0+cu130 和 RTX 4070 Ti 12 GB。新环境需要 Python 开发头文件、与驱动匹配的 PyTorch 和 `requirements.txt` 中的依赖。用 `Q2_PYTHON` 指定解释器的绝对路径。原模型默认缓存在 `~/.cache/nlp-course/Qwen3.5-4B`，可通过 `QWEN_DIR` 修改。

```bash
./project_1/src/q2/run.sh fetch.py
./project_1/src/q2/fit.sh
```

`fetch.py` 下载固定版本并校验两个权重分片。`fit.sh` 依次执行上述步骤，遇到已有实验会停止。复现时在新目录中保留 `src/q2/`、`data/q1/` 和 `data/q2/questions.jsonl` 即可。

本机的 `work/q2/final` 指向 `dpo/best`，已包含两阶段的更新。推理只需原模型和这一个适配器。选中的轮次及文件校验值见 `data/q2/final.json`。本地打包文件 `work/q2/qwen35-4b-teaching-lora.zip` 包含适配器、推理脚本和结果页，原模型另行下载。
