# Prompts, guidelines and validation of the question annotation

This folder contains the prompts and annotation guidelines used to label 1,334 questions from QALD-10, KGQA-Gen, IfQA and WildGraphBench with one openness label and one or more reasoning-type labels, together with the results of their validation against a human annotation.

All LLM annotations were produced with **Claude Opus 5.5** through the **claude.ai web interface**. Each run started in a new conversation, with the prompt, the guidelines and the questions as the only input.

## Naming

| Name | Meaning |
| --- | --- |
| **G1**, **G2** | Annotation guidelines, first version and revised version |
| **Claude-G1** | Labels of the full corpus (1,334 questions) with G1, followed by a harmonisation pass across similar questions |
| **Claude-G1-rerun** | Independent second run with G1, on the 200 development questions only, to measure run-to-run stability (no harmonisation) |
| **Claude-G2** | Labels of the full corpus with G2: the final labels |
| **Dev gold** | Human annotation of the 200 development questions, with G1, blind to the LLM labels |
| **Test gold** | Human annotation of 100 new test questions, with G2, done before the Claude-G2 run and blind to the LLM labels |

## Files

| File | Content | Used for |
| --- | --- | --- |
| `annotation_prompt_v1.md` | Annotation prompt, with guidelines G1 attached | Claude-G1, Claude-G1-rerun |
| `annotation_prompt_v2.md` | Same prompt text, with guidelines G2 attached | Claude-G2 |
| `guidelines_v1.md` / `.csv` | Guidelines G1: definition, decision rule, assigned and not-assigned example per label, combination constraints | Claude-G1, Claude-G1-rerun, dev gold |
| `guidelines_v2.md` / `.csv` | Guidelines G2, revised after the development phase and frozen before the test phase | Claude-G2, test gold |

## Annotation protocol

1. **First annotation.** Claude labels the 1,334 questions with G1, then a harmonisation pass makes labels consistent across similar questions (Claude-G1).
2. **Development phase.** A stratified sample of 200 questions (50 per dataset; rare labels first, up to 5 questions per reasoning type and 5 Open-ended questions per dataset) is annotated blind by a human annotator (dev gold). A second run with G1 (Claude-G1-rerun) measures stability. Every disagreement is classified as an LLM error, a gold error or a gap in the guidelines, and the guidelines are revised (G2). The dev gold is then adjudicated against G2: 18 of the 200 questions (9%) are corrected; scores below use the raw dev gold.
3. **Test phase.** G2 is frozen. 100 new questions (25 per dataset; at least 2 per reasoning type and 2 Open-ended questions per dataset where available, according to Claude-G1 labels; the rest at random) are annotated blind with G2 (test gold). Claude then relabels the 1,334 questions with G2 (Claude-G2).

Questions used as examples in the guidelines or prompts are excluded from both samples.

## Label format

- Openness: `Closed-ended` or `Open-ended` (one label per question).
- Reasoning types: a list of label names in the order of the guidelines, e.g. `['Multi-hop', 'Temporal']`.
- Reasoning types: Simple lookup/Factual, Multi-hop, Temporal, Data analytics, Comparison, Exploratory/Descriptive, Analysis, Synthesis, Hypothesis.
- Constraints: Closed-ended excludes Exploratory/Descriptive, Analysis and Synthesis; Open-ended excludes Simple lookup/Factual, which combines only with Temporal and Data analytics; G2 adds that Analysis and Synthesis are mutually exclusive.

## Results

### Agreement with the human gold

EM = exact match of the reasoning-type sets. Macro κ = mean of the per-type Cohen's κ over the nine reasoning types.

| Set | Compared labels | Openness κ | Openness accuracy | EM | Mean Jaccard | Macro κ |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Dev (200) | Claude-G1 vs dev gold | 0.88 | 97.0% | 71.0% | 0.81 | 0.75 |
| Dev (200) | Claude-G1-rerun vs dev gold | 0.96 | 99.0% | 86.5% | 0.92 | 0.91 |
| Dev (200) | Claude-G1 vs Claude-G1-rerun | 0.91 | 98.0% | 73.5% | 0.84 | 0.76 |
| Test (100) | Claude-G1 vs test gold | 0.96 | 99.0% | 74.0% | 0.85 | 0.84 |
| **Test (100)** | **Claude-G2 vs test gold** | **0.96** | **99.0%** | **86.0%** | **0.91** | **0.92** |

The headline result is Claude-G2 against the test gold. As the test gold follows G2, the gap between Claude-G1 and Claude-G2 on the test set reflects both corrected errors and conventions changed in G2. Against the adjudicated dev gold, Claude-G1-rerun reaches 93.0% EM; this score is optimistic, since the adjudication was done after seeing the LLM labels.

### Per reasoning type, test set (100 questions)

| Reasoning type | Gold prevalence | κ Claude-G1 | κ Claude-G2 | Precision Claude-G2 | Recall Claude-G2 | F1 Claude-G2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Simple lookup/Factual | 17% | 0.83 | 0.83 | 0.83 | 0.88 | 0.86 |
| Multi-hop | 31% | 0.86 | 0.88 | 0.96 | 0.87 | 0.92 |
| Temporal | 25% | 0.75 | 0.85 | 0.83 | 0.96 | 0.89 |
| Data analytics | 26% | 0.72 | 0.92 | 0.93 | 0.96 | 0.94 |
| Comparison | 7% | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| Exploratory/Descriptive | 3% | 0.65 | 0.85 | 0.75 | 1.00 | 0.86 |
| Analysis | 2% | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| Synthesis | 9% | 0.78 | 0.94 | 1.00 | 0.89 | 0.94 |
| Hypothesis | 25% | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

Types with fewer than 10 positive test questions (Comparison, Exploratory/Descriptive, Analysis, Synthesis) have unstable per-type scores. Temporal is over-assigned by Claude-G2 (precision 0.83): about one question in six labelled Temporal is not.

### Label changes between Claude-G1 and Claude-G2 (full corpus)

| Dataset | Questions | Changed (at least one label) | Share |
| --- | ---: | ---: | ---: |
| QALD-10 | 381 | 11 | 2.9% |
| KGQA-Gen | 300 | 1 | 0.3% |
| IfQA | 292 | 125 | 42.8% |
| WildGraphBench | 361 | 64 | 17.7% |
| **All** | **1,334** | **201** | **15.1%** |

### Label distribution in the full corpus

A question can have several reasoning types, so shares do not sum to 100%.

| Label | Claude-G1 | Claude-G2 | Change (points) |
| --- | ---: | ---: | ---: |
| Open-ended | 10.5% | 10.5% | 0.0 |
| Simple lookup/Factual | 27.8% | 28.0% | +0.1 |
| Multi-hop | 29.0% | 27.4% | −1.6 |
| Temporal | 23.2% | 28.9% | +5.6 |
| Data analytics | 17.0% | 21.4% | +4.3 |
| Comparison | 5.9% | 6.5% | +0.6 |
| Exploratory/Descriptive | 4.4% | 1.6% | −2.8 |
| Analysis | 1.7% | 1.9% | +0.1 |
| Synthesis | 4.3% | 7.0% | +2.7 |
| Hypothesis | 22.0% | 22.0% | 0.0 |

## Notes

- Prompts are given verbatim, typos included, so that runs can be reproduced exactly.
- The prompt text is the same for all runs; only the attached guidelines differ (sheet `dev_guidelines_v1` for Claude-G1 and Claude-G1-rerun, sheet `guidelines_v2` for Claude-G2).
- A single human annotator produced both gold sets, so no human agreement ceiling is reported.
- Changes in the "Change (points)" column are computed from unrounded shares, so they may differ by 0.1 from the difference of the rounded shares.
