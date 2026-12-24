# NLP Assignment 4

> Yihao Jiang

## Q1

I chose the second paper, which seems easier. I read the paper by myself, assisted by an agent, then I start a new Codex session to let it fill in Q1.1 and make slides for Q1.2. Model is GPT-6.3 Astra Medium.

### Q1.1 AI answers

**1. What problem does the paper address?**

In [*Weight-sparse transformers have interpretable circuits*](https://proceedings.mlr.press/v306/gao26w.html) (ICML 2026), Gao et al. ask whether we can trace a specific prediction back to a small set of computations inside a transformer. Given a trained model and examples with two possible next tokens, the authors search for a circuit that reaches a target loss on those examples. The output is a graph whose nodes include individual neurons and attention channels and whose edges are nonzero weights. For example, the graph should explain how the opening quote in a Python string affects the closing quote (§2).

**2. Is this a new problem, and why does it still matter?**

Mechanistic interpretability already asks how neural networks implement algorithms. One difficulty is that a dense model can represent several concepts along overlapping directions, a phenomenon called superposition. A researcher can learn a new set of features after training, but the resulting explanation may depend on that choice of features. Gao et al. ask whether changing training itself can make the model’s own computations easier to trace (§1).

**3. What hypothesis do the authors test?**

If each neuron can read from and write to only a few channels, the model has less freedom to spread a computation across many components. At comparable pretraining loss, a weight-sparse model should therefore need fewer edges to attain the same task loss after pruning. A further prediction is that researchers can assign meaningful roles to those components and use them to anticipate errors (§§1–3).

**4. Which researchers and prior work are most relevant?**

Elhage et al. (2022) studied superposition in toy models, motivating the concern about overlapping representations. Marks et al. (2024) traced circuits through sparse features, and Ameisen et al. (2025) used replacement models to trace computations. Gao and colleagues pursue a different intervention by restricting the original transformer’s connections during training. Their task-specific node masking also builds on the pruning approach of Cao et al. (2021) (§§1, 2.2, 6).

**5. What is the key technical idea?**

The authors separate two decisions. During pretraining, they gradually reduce the number of nonzero parameters. After each AdamW update, each matrix keeps the entries with the largest absolute values under its current budget. After training, a separate mask for each task selects which nodes to keep. Excluded nodes take their mean activation over pretraining data, so they can no longer transmit input-specific information (§§2.1–2.2).

**6. How are the experiments designed?**

The researchers compare dense and sparse transformers with similar pretraining loss on 20 handcrafted, binary next-token tasks. For each task, they search for a small circuit that meets a loss target (usually 0.15), then report the geometric mean of edge counts across tasks. They also vary model width and the nonzero parameter budget, remove the recovered circuits from otherwise intact models, and manually investigate three behaviors using activation patching (§§2.2, 3.1–3.2).

**7. What data are used, and what can readers access?**

GPT-4-base and GPT-4o-base generated two Python corpora. One contains 10 billion tokens of simple, repetitive code and the other contains 25 billion tokens of more varied code. Some smaller runs use only the first. The evaluation tasks are separate and include closing strings, tracking list depth and distinguishing sets from strings (Appendix A.6 and Table 1). The [public repository](https://github.com/openai/circuit_sparsity) provides tools to inspect trained models and pruned circuits. The paper does not specify how to download the full pretraining corpus.

**8. How strongly do the results support the hypothesis?**

At matched pretraining and task losses, sparse circuits use roughly one-sixteenth as many edges as dense circuits (Fig. 2). Removing the selected nodes sharply hurts performance (Fig. 32). The bracket circuit also predicts a specific failure. Averaging the opening-bracket signal over more tokens weakens it, and the unpruned model increasingly favors a single closing bracket on long nested lists (Fig. 8). These tests support the claim on the studied tasks. The authors chose three apparently simple cases for detailed inspection, so the evidence for human understanding is narrower than the edge-count comparison.

**9. What does the paper contribute overall?**

The study shows that a training choice can change how much of a model we need to inspect to explain a prediction. For instance, a 12-node, 9-edge circuit separates finding an opening quote from copying its type (Fig. 4). The authors also show that widening the model at a fixed nonzero parameter budget can improve both pretraining loss and circuit size (Fig. 3). Preliminary experiments use learned mappings called bridges to transfer interventions to dense models, leaving open how closely the two models’ algorithms correspond (§3.3).

**10. What should be studied next?**

A useful follow-up would test whether smaller circuits actually help people predict model behavior. Give independent readers dense or sparse circuits for unseen tasks, match the models’ losses, and ask readers to predict the effects of specific node interventions. Measure prediction accuracy and time, then check the predictions against the models. Repeating this on human-written code would test generalization. Reporting compute alongside those scores would help assess whether the benefit justifies the authors’ estimated 100–1,000× compute cost relative to comparably capable dense models (§5).

### Q1.2 Interpretation of slides

### Q1.3 Comments

## Q2

### Application scenario and event

### Three articles on the same event published within the past three months

| Document | Title and link | Publisher | Publication date |
| --- | --- | --- | --- |
| 1 | | | |
| 2 | | | |
| 3 | | | |

### Proprietary model and fusion prompt

### Fused article

### Analysis of omissions, factual errors, and hallucinations

| Paragraph | Issue | Evidence from the source articles |
| --- | --- | --- |

## Q3

### Key challenges and core ideas of [VISTA](https://arxiv.org/abs/2610.02200)

### AI-generated overview of the [VISTA repository](https://github.com/joshhhhhan/VISTA)

### Manual verification of the code structure
