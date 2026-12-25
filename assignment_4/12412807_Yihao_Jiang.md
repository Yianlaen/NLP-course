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

It is presented in the files as `Q1.2_Weight-sparse_transformers.pptx`.

It generally follow the framework of the paper. First method of training and pruning is introduced. Then the results are presented, along with analysis of the results. Then introduced some other experiments on casual analysis. And limitations are explained. Finally a takeaway is given.

But it has its own logic. Figure 3 is put after main experiments. I found 3.3 very interesting but hard, and model almost omit it in the slides. It also made a takeaway. It has some trained design on making slides.

### Q1.3 Comments

For the answer to the 10 questions, I found that, although GPT-6.3 Astra has improved on generating readable texts, it still lacks something:

1. It will introduce some new words out of nowhere without defining them. This can be mitigated with a subagent revision, in my practice.
2. It tries to cover every subtle point and make no mistakes. But I want to see the most important point showed, and I do not want to see the remaining part. They are just useless texts.
3. It is not curious, or innovative. It just summarize facts, no new questions asked or fun facts found. This may be introduced with extra prompts.

It has some good points, like it will summarize the logics correctly. This helped me when I read the paper myself, and ask it about some factual checks and explanations.

The slides, has a BIG mistake in the first page: it used my name as the presenter. I do not know why. I just told it to solve Q1.2 and generate the slides in the prompt.

The slides show a greenish theme, which seems to be the default visual design for GPT-6.3 Astra. It keeps using as many elements as it can in one page, I don't like it.

As I said in Q1.2, it has its own logic and taste for making a presentation, which is not suiting my taste, i.e. it almost omits section 3.3 just to fit in the 10 page limit. To solve this problem, I always make a table of contents myself, and then ask Codex to make the slides for me.

The slides also has some minor context confusions, but they are already mentioned in the comments for the answers to the 10 questions.

I think, these problems are already beyond the model itself. My suggestion is that they require a harness to solve. For example, use prompts to check readability, pick out important details, and ask more questions. There are also some visual design problems, in the slides, that can be fixed with prompts.

I think these are, partly preferences, partly the defensive nature of the GPT series. So maybe using prompts and harness to tailor the agent to each user's taste, will be the best option.

## Q2

I chose 3 news articles about a "cost-of-living" protest in France on Dec 19. Below are experiments ran by Codex, GPT-6.3 Astra Medium. GPT-6 Luna generated the article.

### News fusion experiment

Codex ran `src/q2/fetch_news.py` to download the reports and save their titles, dates, URLs and body paragraphs in `articles.json`. The word counts below exclude headlines, subheadings and bylines.

| ID | Article | Publisher | Date | Words |
| --- | --- | --- | --- | ---: |
| D1 | [Small crowds in France defy bans on cost of living protests as 70,000 police are deployed](https://winnipeg.citynews.ca/2026/12/19/small-crowds-in-france-defy-bans-on-cost-of-living-protests-as-70000-police-are-deployed/) | Associated Press via CityNews | 2026-12-19 | 680 |
| D2 | [Police and courts crack down on France’s pre-Christmas protests](https://www.theguardian.com/world/2026/dec/19/police-courts-crack-down-on-france-pre-christmas-protests) | The Guardian | 2026-12-19 | 664 |
| D3 | [France: Hundreds arrested in cost-of-living protests](https://amp.dw.com/en/paris-protests-police-france/a-80266005) | Deutsche Welle | 2026-12-19 | 545 |

Codex reran `src/q2/fuse.py` with the same three documents in the same order and removed the earlier length and paragraph-numbering instructions. The script sent the prompt below followed by each document’s source, date, title and body to `gpt-6-luna` in one OpenAI Responses API request. The model received no previous conversation, tools or additional system instructions. The latest response is in `response.json` and the original article is in `fusion.txt`. Only the headline’s Markdown heading level was adjusted for this report.

### Fusion prompt

> You are a news editor. Integrate the following three news articles about the same event into a single coherent English news article.
>
> Preserve important facts and relevant details, eliminate redundancy, and ensure that the resulting article is accurate and logically consistent.
>
> Use only the information provided in the three documents.

### Fused article

#### France deploys 70,000 police as cost-of-living protests defy bans

**PARIS, Dec. 19, 2026** — French authorities deployed 70,000 police officers and restricted demonstrations in city centres on Saturday, as protesters took to the streets over the cost of living and other grievances. Police used tear gas to disperse some gatherings, but officials said no major outbreak of looting or violence had occurred by Saturday evening.

The Interior Ministry counted about 73,000 protesters nationwide, including 5,500 in Paris, a turnout lower than at earlier demonstrations. Officials gave differing arrest totals: ministry figures cited earlier put the number at 370, while Interior Minister Laurent Nuñez said later that police had arrested 662 people. Nuñez said officers would remain “extremely vigilant” overnight.

Authorities banned marches in central areas of several cities, including Paris, citing fears of a repeat of the Oct. 17 unrest, when shops were looted and public buildings and cars were attacked. An administrative court upheld the ban on a planned march through central Paris, while authorities permitted a stationary rally in the eastern part of the city, away from major shopping areas.

Small groups nevertheless gathered in Paris neighbourhoods including Montmartre and along the Canal Saint-Martin. Police surrounded some groups and used tear gas; officers also dispersed protesters with tear gas in Marseille, Lyon and Bordeaux. In Nantes, police used batons to push back demonstrators. In Marseille, Mayor Benoît Payan said several people had tried to loot and vandalize businesses and that municipal police and vehicles had been targeted.

The government’s security operation included stepped-up checks at transport hubs, and shopkeepers boarded up windows ahead of one of the busiest shopping weekends before Christmas. President Emmanuel Macron convened a crisis security meeting on Friday. Authorities said some online calls for action had urged looting or attacks on public buildings; Nuñez described the tone of some messages as “insurrectionist.”

The protests grew out of student demonstrations in September and October over school conditions and university reforms, and widened to include trade unions and other groups protesting rising living costs. The CGT union said the government should use public funds to meet social needs, support services and raise wages and pensions. Student groups said recent government measures—including changes to the university admissions platform and up to 4 billion euros in loans for school renovations—did not go far enough.

The Yellow Vests movement, which emerged during protests against planned fuel-tax increases eight years ago, also joined the demonstrations. It called the ban on its planned Paris march a “declaration of war.” Union and student activists said they planned to continue their campaign after the holidays.

The Oct. 17 violence caused damage to nearly 2,500 shops and businesses, according to chambers of commerce, and traders have warned of a damaging effect on sales during the Christmas season. Nuñez urged people to visit local businesses, while the head of the Mousquetaires/Intermarché supermarket group said retailers had hired private security because they could not rely on state protection alone.

### Source checks by Codex

The article has eight unnumbered body paragraphs. For the checks below, Codex counted paragraphs from 1, excluding the headline. The same convention applies to each source in `articles.json`.

| Output paragraph | Finding | Evidence |
| --- | --- | --- |
| 1–2 | The model distinguished the number of officers from the number of protesters. | D1 ¶¶1, 4, D2 ¶¶2, 5, 9 and D3 ¶¶2–3 report 70,000 officers, 73,000 protesters nationwide and 5,500 protesters in Paris. |
| 2 | The model retained both national arrest totals in chronological order. It omitted the separate Paris figure. | D1 ¶4 and D2 ¶2 give 370 arrests nationwide. D1 also reports 44 arrests in Paris. D3 ¶6 gives 662 nationwide at an evening press conference. |
| 3–4 | The article describes the authorized rally and the separate gatherings but leaves out who opposed the authorized format. | D1 ¶11 reports that a few hundred people attended the stationary rally peacefully. D1 ¶15 says the CGT, student organizations and some Yellow Vest activists rejected that proposal. |
| 4 | The account of police actions omits two cities. | D1 ¶3 also names Rennes and Montpellier among the cities where police used tear gas. D2 ¶10 confirms the separate use of batons in Nantes. |
| 5 | The account of security measures omits a restriction specific to minors. | D3 ¶14 reports an 8 p.m. curfew for minors in Bordeaux. |
| 6 | The article preserves the amount and form of the school funding but drops two student demands. | D1 ¶¶20–21 describe up to €4 billion in renovation loans. UNEF also sought higher grants and opposed selective university admissions. |
| 7 | The final sentence broadens the attribution and turns a call for action into a stated plan. | D2 ¶12 quotes one student union activist calling for protests to continue after the holidays. D1 ¶21 says UNEF would keep campaigning, without specifying when. Neither establishes that several groups announced plans for that period. |
| 8 | The damage estimate is correctly linked to October 17. | D2 ¶18 attributes the figure of nearly 2,500 damaged businesses to chambers of commerce. D2 ¶¶20–22 also support the contrasting views of the minister and the retail executive. |

**Independent check of paragraph 2.** Codex checked [Ouest-France’s live coverage](https://www.ouest-france.fr/societe/manifestation/direct-manifestations-du-19-decembre-un-total-de-662-interpellations-en-france-annonce-laurent-nunez-90c87ac9-c15e-43d5-9335-ebc98875a123) separately from the model input. At 17:00 local time, authorities reported 370 arrests nationwide, including 44 in Paris. The minister later reported 662 nationwide. This confirms the sequence in the article. The exact time of the earlier count comes from the external check.

### My comments

LLMs evolve fast, I believe a year ago I will find many errors using a small cost-effective model. But now there are not factual errors in such model, and I trust GPT-6.3 Astra to do the checks for me.

There are good things, like there are conflicting numbers. And the model did a good merge:

> Officials gave differing arrest totals: ministry figures cited earlier put the number at 370, while Interior Minister Laurent Nuñez said later that police had arrested 662 people.

But there are still problems, like it only retained specific comments from specific people. And the defensive nature of the GPT series, let it retain more official actions and loss reports, than critics against the government and comments from the protestors.

It seems that the model's alignment, is also a big problem, as harmful as hallucination.

## Q3

### Key challenges and core ideas of [VISTA](https://arxiv.org/abs/2610.02200)

### AI-generated overview of the [VISTA repository](https://github.com/joshhhhhan/VISTA)

### Manual verification of the code structure
