# Prompts and guidelines used for the question annotation

This folder contains the prompts and annotation guidelines used to label 1,334 questions from QALD-10, KGQA-Gen, IfQA and WildGraphBench with an openness label and one or more reasoning-type labels.

All LLM annotations were produced with **Claude Opus 5.5** through the **claude.ai web interface**. Each run started in a new conversation, with the prompt, the guidelines and the questions as the only input.

## Files

| File | Content | Used for |
| --- | --- | --- |
| `annotation_prompt_v1.md` | Prompt of the first annotation of the full corpus, with guidelines v1 attached | V1 labels (1,334 questions) |
| `annotation_prompt_v2.md` | Prompt of the re-annotation: same text as V1, with guidelines v2 attached | V2 labels (1,334 questions) |
| `guidelines_v1.md` / `.csv` | Guidelines v1: definition, decision rule, assigned and not-assigned example per label, constraints | V1 labels, human development annotation |
| `guidelines_v2.md` / `.csv` | Guidelines v2, revised after the development phase and frozen before the test phase | V2 labels, human test annotation |

## Annotation protocol in brief

1. Guidelines v1 → V1 labels for the 1,334 questions, followed by a harmonisation pass.
2. Development phase: 200 questions annotated blind by a human annotator; a second LLM run with the V1 prompt measures stability; disagreements are analysed to revise the guidelines.
3. Guidelines v2 frozen → human test annotation of 100 new questions (blind), then V2 labels for the 1,334 questions.

## Label format

- Openness: `Closed-ended` or `Open-ended` (one label per question).
- Reasoning types: a list of label names in the order of the guidelines, e.g. `['Multi-hop', 'Temporal']`.
- Labels: Simple lookup/Factual, Multi-hop, Temporal, Data analytics, Comparison, Exploratory/Descriptive, Analysis, Synthesis, Hypothesis.

## Notes

- Prompts are given verbatim, typos included, so that runs can be reproduced exactly.
- The prompt text is the same for all runs; only the version of the attached guidelines differs (sheet `dev_guidelines_v1` for the V1 labels, sheet `guidelines_v2` for the V2 labels).
- Examples in the guidelines and prompts are excluded from the development and test samples.
