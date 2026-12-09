# NLP Project 1

> Yihao Jiang

Submit `12412807_Yihao_Jiang.pdf` on Blackboard by December 20 at 23:59.

## Q1. Data Synthesis

### (1) Explain the NaturalThoughts and Matrix data synthesis frameworks (3 points)

[NaturalThoughts](https://arxiv.org/abs/2507.01921) · [Matrix](https://arxiv.org/abs/2511.21686)

### (2) Generate and filter training data for an educational LLM (3 points)

Describe the generation code and filtering criteria. Retain at least 1,000 SFT samples and 500 preference pairs after filtering.

## Q2. LLM Post-Training

### (1) Implement SFT followed by DPO on Qwen2.5-0.5B (3 points)

Start from the base model, train on the filtered Q1 SFT samples, then use the Q1 preference pairs for DPO.

## Q3. Educational Copilot

### (1) Analyze OpenMAIC’s multi-agent design (2 points)

Explain the key design choices using the [OpenMAIC source code and documentation](https://github.com/THU-MAIC/OpenMAIC).

### (2) Implement a simplified educational multi-agent system (4 points)

Document the code and agent prompts. Show how the copilot uses a college student’s background and learning objective to generate quizzes and answers at different difficulty levels, assess learning through quizzes and conversation, and give feedback.

### (3) Design and integrate personalized agent memory (3 points)

Diagram the memory pipeline, explain the strategy, and show where the Q3(2) implementation uses it.

### (4) Analyze two unexpected successes and two unexpected failures (2 points)

| Case | Task description | Agent response | Reference response | Why the outcome was unexpected |
| --- | --- | --- | --- | --- |
| Success 1 | | | | |
| Success 2 | | | | |
| Failure 1 | | | | |
| Failure 2 | | | | |

## Q4. Startup Business Plan

### (1) Prepare a fundraising pitch deck (2 points)

Use an LLM to brainstorm a profitable educational product. Present the business plan to investors and compare the product with two main competitors.

## Project Presentation (3 points)

Prepare and submit a ten-minute slide deck covering Q1–Q4. Twenty selected students will present in class in Week 16. All students must submit a presentation video by the project deadline.

## LLM Usage

Record each model and the exact prompts used for the project.

| Model | Purpose | Prompt |
| --- | --- | --- |
| GPT-6 (Codex) | Repository and report outline setup | 这里有一份 project pdf，你帮我像之前的作业一样整理一下，做一个初始 commit。 |
