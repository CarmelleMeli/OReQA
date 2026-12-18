# Running the Baselines

This section provides instructions for running  our four baseline methods used in our experiments: GRASP, HippoRAG2, LinearRAG, and ToG.

1. To run a baseline, follow its README for instructions. The baselines consume the benchmark questions in `data/` and, depending on the system, the Wikipedia page corpus in `data/wiki_pages/`. They write prediction files under: `data/results/<dataset>/<system>.jsonl`

2. The evaluation scripts are in `eval/`. The short-answer evaluator processes the four baseline prediction files for a selected dataset and writes the per-question results and summary under `data/eval/<dataset>/`:
For example, to evaluate the short-answer predictions for the QALD dataset, from the repository root, run:

```bash
python baselines/eval/eval_short_answer.py --dataset qald
```

For WildGraphBench, use its dedicated evaluator and select a system:

```bash
python baselines/eval/eval_wildgraphbench.py --dataset wildgraphbench --system hipporag
```

For label-based evaluation of the QALD dataset, run:

```bash
python baselines/eval/eval_by_label.py --dataset qald
```

Evaluation outputs including scored per-question files, summaries, and label-stratified results will be generated and stored in: `data/eval/<dataset>/`
