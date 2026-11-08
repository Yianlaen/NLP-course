# NLP Assignment 2

> Yihao Jiang

## Q1

### (1)

I mainly used the [LoRA Without Regret blog](https://thinkingmachines.ai/blog/lora/) to answer this question.

For learning rate, I guess the question wants me to answer how to choose the best LR. If we treat a LoRA layer as

$$
W' = W + \frac \alpha r B A
$$

where $r$ is the chosen LoRA rank, or inner dimension of $A$ and $B$. In the blog's setup, with fixed $\alpha$ and initialization scale, the best LR is approximately stable across ranks, especially early in training.

The blog writes $BA$ as $r$ outer products with equal expected first updates. Their $1/r$-scaled sum has a rank-independent expectation. This concerns the first update, not the whole training trajectory.

In the blog's experiments, the best LoRA LR is about 10 times the FullFT LR on the same application. This is an empirical finding without an adequate theoretical explanation.

As $B$ grows from zero, updates to $A$ affect the output more. The blog finds higher optimal LR for very short runs; it does not require LR decay within every run.

For batch size, it says that LoRA is less tolerant of large batches in some settings: "This penalty is not mitigated by increasing the LoRA rank; it is a property of the product-of-matrices parametrization, which has different training dynamics than optimizing the original weight matrix."

"The likely reason is that the product-of-matrices parametrization (BA) has less favorable optimization dynamics on this dataset than the full matrix (W). However, both LoRA and FullFT achieve their best loss at smaller batch sizes, so this gap may not matter as much in practice."

### (2)

I asked Codex to implement the python script `src/q1_lora.py` for me, following the handout. It initializes A with Kaiming uniform using `a=sqrt(5)` and B with zeroes. It replaces the target linear layers with LoRA modules, keeping references to the original weights and biases. Merging adds the scaled `BA` update into the existing weight in place and disables the LoRA side path.

The output is (omitting loading phase debug messages):

```
=== INJECT ===
[LoRA] Replaced linear layers: 168

=== TRAINABLE MARK ===

=== PARAM STATS ===
[Params] trainable=4,399,104, total=498,431,872, ratio=0.8826%

=== FORWARD SMOKE TEST ===
Forward pass succeeded.

=== MERGE ===
[LoRA] merged modules: 168
```

### (3)

I let Codex import OpenRLHF and train [Qwen2-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2-0.5B-Instruct) with LoRA-based PPO on 32 prompts from [OpenRLHF's public dataset](https://huggingface.co/datasets/OpenRLHF/prompt-collection-v0.1). Its critic starts from a [Qwen2 reward checkpoint](https://huggingface.co/trl-lib/Qwen2-0.5B-Reward). I use LoRA rank 8, alpha 16 and dropout 0.05, smaller batches/token limits, actor/critic learning rates `2e-4`, two episodes, four PPO epochs per rollout, bf16 and gradient checkpointing. Other PPO parameters keep their defaults, including GAE.

I apply LoRA to the attention projections (`q_proj`, `k_proj`, `v_proj`, `o_proj`) and MLP projections (`gate_proj`, `up_proj`, `down_proj`) in every Transformer block of both the actor and critic, plus the critic's `score` head. Training took about 4 minutes.

To show a more significant difference, I encode a preference for shorter answers in `reward_func`.

The process is as follows: The actor generates an answer and `reward_func` scores it. Then the critic predicts the expected remaining reward from each partial answer. GAE combines the observed reward, KL penalty and critic value predictions to estimate each token's advantage. A positive advantage encourages the action and vice versa through the actor's loss. GAE also produces return targets for the critic's loss. The two losses update the LoRA matrices.

A demo of training and inference is:

```bash
python src/q1_ppo.py
python src/q1_ppo_demo.py --prompt "Explain what a Python list is in one sentence."
```

The replies are shown below, with word counts added:

```text
Question: Explain what a Python list is in one sentence.
Original (54 words): A Python list is an ordered collection of elements, typically stored as a sequence of values enclosed within square brackets [], which can hold any type of data including integers, strings, and other lists. Lists are used to store multiple items together, making it easy to access and manipulate the contents of a list.
PPO + LoRA (17 words): A Python list is an ordered collection of elements, typically stored in memory and accessed by index.
```

## Q2

### (1)

The project has a chat panel and a orchestrator. The chat interface helps turn a natural-language request into a runnable task. Its [Auto Builder](https://github.com/Optima-CityU/LLM4AD_Next/blob/main/docs/en/guides/auto-builder.md) extracts the task requirements, then uses an LLM to generate an initial algorithm, evaluator and configuration. It checks these files and attempts repairs if validation fails. Once the task is built and launched, the orchestrator runs the algorithm-improvement loop below.

```mermaid
flowchart TD
    T["Task, initial code and evaluation rules"] --> A["Population of candidate programs"]
    A --> O["Orchestrator: select parent programs"]
    O --> P["Planner: mutation or crossover ideas"]
    P --> C["Coder: implement offspring programs"]
    C --> E["Evaluator: check and score each offspring"]
    E --> F["Scores and error feedback"]
    F --> S["Select survivors and update the population"]
    S --> A
    O -->|Budget reached| B["Best valid program and its score"]
    P -.-> L["Provider: access to an LLM"]
    C -.-> L
```

The diagram shows the population-based workflow used by methods such as IslandGA, MEoH and DyCA. The orchestrator selects parents, the planner proposes changes, the coder implements them, and the evaluator returns scores or errors. Promising candidates survive for further search until the budget is reached.

The shared interface is [`BaseOrchestrator`](https://github.com/Optima-CityU/LLM4AD_Next/blob/f5395a133952398d6a7231dbfb18266ebb0ec9eb/src/llm4ad/orchestrator/base.py#L80-L185). Its main lifecycle methods are shown below, with annotations and abstract-method details omitted:

```python
class BaseOrchestrator(Registrable, ABC, registry_name="orchestrator"):
    async def initialize_population(self): ...
    async def run(self): ...
    async def evolve_generation(self, parent_population): ...
```

These define population initialization, the complete search and generation evolution. Concrete orchestrators implement their own search and selection rules.

### (2)

I created the task using the given template in the website. I run the "26-Circle Unit-Square Packing - Solver" task in "AlphaEvolve Math Challenges" suite.

![image-20261108215921193](./assets/image-20261108215921193.png)

![image-20261108221208974](./assets/image-20261108221208974.png)

![image-20261108221905296](./assets/image-20261108221905296.png)

I think the platform is not very easy to use. The run reached generation 20 and the runner reported successful completion, but the log showed an empty population and "Best score so far: N/A", so I could not verify any optimization improvement. The trajectory visualization alone does not show a valid packing result. I concern that this is not very efficient in token usage.

I have some ideas:

My first idea is to improve memory retrieval. LLM4AD already has long-term memory, but [reranking is not currently supported](https://github.com/Optima-CityU/LLM4AD_Next/blob/main/docs/en/guides/memory.md). An LLM could check whether retrieved lessons match the current task's constraints, reducing misleading advice from similar but different problems.

My second idea is to choose models dynamically. Instead of fixing a model for each role, I would use a cheaper model for routine edits and switch to a stronger model after repeated failures or several rounds without improvement.

My third idea is to reconsider which code to evolve when progress stops. The framework recommends wider or alternative regions, but evolves one selected block per run. I would let the agent expand or switch this region when needed, while keeping the evaluator and required input/output interface fixed.

With the help of Codex, I can come up with 3 ideas above. That is good.

I also think we should try to accelerate this process by running more code optimization agents in parallel. I think evaluation is much faster than coding phase.

Also, I think the platform is buggy, and hard to access the chat panel, which is hidden in the parameters page, I think this can also be improved.
