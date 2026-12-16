""""
Script to add question label and calculate score by openness and qreasoning type
"""

import argparse
import json
import os

from glob import glob

def add_labels(folder_name):
    folder_path = f"data/eval/{folder_name}"

    files = glob(f"{folder_path}/*.jsonl")

    for file in files:
        data_dict = {}
        with open(f"classification/data/classified/{folder_name}.jsonl", "r", encoding="utf-8") as f:
            for line in f:
                record = json.loads(line)
                data_dict[record["id"]] = (record["openness"], record["reasoning_type"])

        with open(file, "r", encoding="utf-8") as f:
            data = [json.loads(line) for line in f]

        for record in data:
            record_id = record["id"]
            if record_id in data_dict:
                record["openness"] = data_dict[record_id][0]
                record["reasoning_type"] = data_dict[record_id][1]
        #create a new file in the same folder with filename_labeled.jsonl
        out_dir = folder_path
        os.makedirs(out_dir, exist_ok=True)
        with open(f"{out_dir}/{file.split('/')[-1].replace('.jsonl', '_labeled.jsonl')}", "w", encoding="utf-8") as f:
            for record in data:
                if "labels_qwen3" in record:
                    del record["labels_qwen3"]
                if "labels_gpt" in record:
                    del record["labels_gpt"]
                if "question_types" in record:
                    del record["question_types"]
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"Labels added for folder: {out_dir}")

def calculate_scores_by_types(folder_name):
    folder_path = f"data/eval/{folder_name}"
    for file in os.listdir(folder_path):
        scores = {}
        if file.endswith("_labeled.jsonl"):
            with open(os.path.join(folder_path, file), "r", encoding="utf-8") as f:
                data = [json.loads(line) for line in f]
            for record in data:
                openness = record.get("openness")
                ##this reasoning tyle is a list. it can be multiple value so we need to iterate over it
                question_type = record.get("reasoning_type")
                if not isinstance(question_type, list):
                    question_type = [question_type]
                if openness not in scores:
                    scores[openness] = {}
                    scores[openness] = {"accuracy": 0, "count_summary": 0, "count_single_multi": 0, "coverage": 0}
                if record.get("type") in ("single_fact", "multi_fact"):
                    scores[openness]["accuracy"] += record.get("score", 0)
                    scores[openness]["count_single_multi"] += 1
                if record.get("type") == "summary":
                    scores[openness]["coverage"] += record.get("coverage", 0)
                    scores[openness]["count_summary"] += 1
                for qt in question_type:
                    if qt not in scores:
                        scores[qt] = {"accuracy": 0, "count_summary": 0, "count_single_multi": 0, "coverage": 0}
                    if record.get("type") in ("single_fact", "multi_fact"):
                        scores[qt]["accuracy"] += record.get("score", 0)
                        scores[qt]["count_single_multi"] += 1
                    if record.get("type") == "summary":
                        scores[qt]["coverage"] += record.get("coverage", 0)
                        scores[qt]["count_summary"] += 1
            for key in scores:
                count_single_multi = scores[key]["count_single_multi"]
                count_summary = scores[key]["count_summary"]
                if count_single_multi > 0:
                    scores[key]["accuracy"] /= count_single_multi
                if count_summary > 0:
                    scores[key]["coverage"] /= count_summary
            with open(os.path.join(folder_path, file.split('/')[-1].replace("_labeled.jsonl", "_scores.json")), "w", encoding="utf-8") as f:
                json.dump(scores, f, ensure_ascii=False, indent=4)
    print(f"Scores calculated for and stored in folder: {folder_path}")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--dataset", type=str, default="wildgraphbench", help="Name of the dataset to evaluate")
    args = p.parse_args()
    add_labels(args.dataset)
    calculate_scores_by_types(args.dataset)