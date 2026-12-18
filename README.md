# OReQA: Which GraphRAG Strategies for Which Questions?

This repository contains the data and experimental code for **“Which GraphRAG Strategies for Which Questions? Evaluating Question Openness and Reasoning with OReQA.”**

OReQA is a benchmark of **1,334 question–answer pairs** from QALD-10, KGQAGen, IfQA, and WildGraphBench. Questions are annotated for openness (open-ended or closed-ended) and the reasoning types they require. The repository also contains the Wikipedia page corpus and implementations/instructions for evaluating the four GraphRAG systems used as baselines: GRASP, ToG, LinearRAG, and HippoRAG2.

## Project structure

```text
|
OReQA/
├── data/
│   ├── qald.jsonl                 # QALD-10 subset (381 questions)
│   ├── kgqa_gen.jsonl             # KGQA-Gen subset (300 questions)
│   ├── ifqa.jsonl                 # IfQA subset (292 questions)
│   ├── wildgraphbench.jsonl       # WildGraphBench subset (361 questions)
│   ├── wiki_pages/                # Shared Wikipedia page collection
│   ├── results/                   # will contain raw system predictions, organized by dataset
│   └── eval/                      # will contain per-question evaluation outputs and summaries
│
├── classification/
│   ├── question_annotation/       # Annotation prompts, guidelines (G1/G2),
│   │                              # and human validation protocol
│   └── utils.py                   # Dataset construction utilities:
│                                  # Wikipedia/Wikidata retrieval and prompt templates
│
└── baselines/
    ├── eval/                       # Overall and label-based evaluation scripts
    └── ...                         # Baseline implementations and setup instructions (GRASP, HippoRAG2, LinearRAG, ToG)
```

Each dataset file contains the questions, answers, and associated metadata, including openness and reasoning-type labels. The files also include source-specific fields where applicable, such as topic entities, Wikipedia page titles, and SPARQL queries. The repository provides the shared Wikipedia page corpus; Wikidata access is used by the KG-based systems as described in their baseline instructions.

## Question annotation

The final benchmark annotations are provided in the dataset JSONL files in `data/`. The two annotation dimensions are:

- **Openness:** one label per question (`Open-ended` or `Closed-ended`).
- **Reasoning type:** one or more labels per question, such as Simple lookup/Factual, Multi-hop, Temporal, Data analytics, Comparison, Exploratory/Descriptive, Analysis, Synthesis, and Hypothesis.

The annotation process was performed with an LLM (Claude Opus 5.5) guided by written annotation guidelines, followed by human validation to ensure quality and consistency.

For the complete protocol, label definitions and constraints, annotation prompts, and validation results, see [`classification/question_annotation/README.md`](classification/question_annotation/README.md).

## GraphRAG baselines

Run each system from the repository root and follow its README for instructions and steps.
- The baselines consume the benchmark questions and, depending on the system, the Wikipedia page corpus. They write prediction files under: `data/results/<dataset>/<system>.jsonl`


## Evaluation

Evaluation scripts are in [`baselines/eval/`](baselines/eval/). The short-answer evaluator processes the four baseline prediction files for a selected dataset and writes the per-question results and summary under `data/eval/<dataset>/`:

Refer to [`baselines/README.md`](baselines/README.md) for instructions on running and evaluating the baseline systems.