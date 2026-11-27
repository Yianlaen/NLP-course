"""Grade the final Answer: <integer> line of a DAPO math response."""

import re

import torch


def extract_answer(response):
    # OpenRLHF decodes Qwen's end-of-turn tokens along with the response.
    text = re.sub(r"(?:<\|(?:im_end|endoftext)\|>\s*)+\Z", "", response.rstrip())
    last_line = text.rstrip().rsplit("\n", 1)[-1].strip()
    match = re.fullmatch(r"Answer:[ \t]*([+-]?[0-9]+)", last_line)
    return int(match[1]) if match else None


def reward_func(queries, prompts, labels, **kwargs):
    answers = [
        extract_answer(query.removeprefix(prompt))
        for query, prompt in zip(queries, prompts, strict=True)
    ]
    correct = [answer == int(label) for answer, label in zip(answers, labels, strict=True)]
    scores = torch.tensor(correct, dtype=torch.float32)
    has_answer = torch.tensor([answer is not None for answer in answers], dtype=torch.float32)
    return {"rewards": scores, "scores": scores, "extra_logs": {"has_answer": has_answer}}
