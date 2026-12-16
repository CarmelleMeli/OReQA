import argparse
import json
import os

import re
import string
from tqdm import tqdm

def normalize_answer(s):
    if s is None:
        return ""
    if not isinstance(s, str):
        s = str(s) 
    def remove_articles(text):
        return re.sub(r"\b(a|an|the)\b", " ", text)
    def white_space_fix(text):
        return " ".join(text.split())
    def remove_punc(text):
        exclude = set(string.punctuation)
        return "".join(ch for ch in text if ch not in exclude)
    def lower(text):
        return text.lower()
    return white_space_fix(remove_articles(remove_punc(lower(s))))

def calculate_contain(pre_answers, gold_ans):
    if pre_answers is None or pre_answers == "" or (isinstance(pre_answers, str) and pre_answers.strip() == ""):
        return 0            
    if gold_ans is None or gold_ans == "" or (isinstance(gold_ans, str) and gold_ans.strip() == ""):
        return 0
    s1 = normalize_answer(pre_answers)
    s2 = normalize_answer(gold_ans)
    if s2 in s1:
        return 1
    else:
        return 0

def accuracy(pred, gts):
    if not gts:
        return 0
    return sum(calculate_contain(pred, g) for g in gts) / len(gts)

def hit1(pred, gts):
    return 1 if any(calculate_contain(pred, g) for g in gts) else 0


def evaluate_boolean_gold_answer(pred, gts):
    if not gts:
        return 0
    gold_answer = str(gts[0])
    pred_answer = str(normalize_answer(pred))
    if gold_answer.lower() in ["true", "yes"]:
        return 1 if any(x in pred_answer for x in ["yes", "true"]) else 0
    elif gold_answer.lower() in ["false", "no"]:
        return 1 if any(x in pred_answer for x in ["false", "no"]) else 0
    return 0

def evaluate(predictions_file, output_file):
    hits, accs = [], []
    with open(predictions_file, "r", encoding="utf-8") as f:
        predictions = [json.loads(line) for line in f]
    with open(output_file, "w", encoding="utf-8") as f_out:
        for item in tqdm(predictions):
            pred_answer = item.get("predicted_answer", "")
            gold_answers = item.get("gold_answer", [])
            if gold_answers and isinstance(gold_answers[0], bool) and str(gold_answers[0]).lower() in ["true", "false", "yes", "no"]:
                acc = evaluate_boolean_gold_answer(pred_answer, gold_answers)
                hit = evaluate_boolean_gold_answer(pred_answer, gold_answers)
            else:
                acc = accuracy(pred_answer, gold_answers)
                hit = hit1(pred_answer, gold_answers)
            
            out = {
                "id": item.get("id", ""),
                "predicted_answer": pred_answer,
                "gold_answer": gold_answers,
                "accuracy": round(acc, 3),
                "hit1": hit
            }
            hits.append(out["hit1"])
            accs.append(out["accuracy"])

            f_out.write(json.dumps(out, ensure_ascii=False) + "\n")
    results = {
        "hit@1": f"{100*sum(hits) / len(hits):.2f}" if hits else "0.00",
        "accuracy": f"{100*sum(accs) / len(accs):.2f}" if accs else "0.00"
    }
    summary_file = output_file.strip(".jsonl") + "_summary.txt"
    with open(summary_file, "w", encoding="utf-8") as f_summary:
        f_summary.write(json.dumps(results, ensure_ascii=False) + "\n")
    return results

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--dataset", type=str, default="qald")
    args = p.parse_args()
    for system in ["grasp", "hipporag", "linearrag", "ToG"]:
        prediction_file = f"data/results/{args.dataset}/{system}.jsonl"
        output_file = f"data/eval/{args.dataset}/{system}.jsonl"
        results = evaluate(prediction_file, output_file)
        print(f"Evaluation results written to {output_file}")
        print(f"Results of {system} on {args.dataset}: {results}")