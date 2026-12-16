import argparse
import base64
import json
import os
import re
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from dotenv import load_dotenv
from tqdm import tqdm

load_dotenv()


GRASP_URL = os.getenv("GRASP_URL")
USER = os.getenv("GRASP_USER")
PASSWORD = os.getenv("GRASP_PASSWORD")

credentials = f"{USER}:{PASSWORD}".encode("utf-8")
auth_header = "Basic " + base64.b64encode(credentials).decode("ascii")

BATCH_SIZE = 5
MAX_RETRIES = 5

def query_grasp(question, knowledge_graphs=("wikidata",)):
    payload = {
        "task": "sparql-qa",
        "input": question,
        "knowledge_graphs": list(knowledge_graphs),
    }
    headers = {"Content-Type": "application/json", "Authorization": auth_header}

    last_error = ""
    for attempt in range(1, MAX_RETRIES + 1):
        wait = 10 * attempt
        try:
            req = urllib.request.Request(
                GRASP_URL,
                data=json.dumps(payload).encode("utf-8"),
                headers=headers,
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=900) as response:
                result = json.loads(response.read().decode("utf-8"))

            output = result.get("output") or {}
            # Le message de rate limiting QLever peut remonter dans la réponse
            text = json.dumps(result, ensure_ascii=False)
            if "used up their budget" in text:
                last_error = "qlever_budget"
                m = re.search(r"retry in (\d+)s", text)
                wait = int(m.group(1)) + 5 if m else 65
                raise RuntimeError("QLever budget exceeded")

            return {"answer": output.get("answer"), "sparql": output.get("sparql")}

        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            last_error = f"HTTP {e.code}: {body[:300]}"
            m = re.search(r"retry in (\d+)s", body)
            if m:
                wait = int(m.group(1)) + 5
        except Exception as e:
            if last_error != "qlever_budget":
                last_error = str(e)

        if attempt < MAX_RETRIES:
            print(f"[retry {attempt}/{MAX_RETRIES}] {last_error[:120]} -> attente {wait}s", flush=True)
            time.sleep(wait)

    return {"answer": None, "sparql": None, "error": last_error}


def prepare_dataset(dataset_name: str):
    if dataset_name in ["qald", "kgqa_gen", "ifqa", "wildgraphbench"]:
        with open(f"data/{dataset_name}.jsonl", "r", encoding="utf-8") as f:
            data = [json.loads(line) for line in f]
        return data, "question"
    raise ValueError(
        f"Unsupported dataset: {dataset_name}. "
        "You should pick from 'qald', 'kgqa_gen', 'ifqa', 'wildgraphbench'."
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=str, default="qald", help="Name of the dataset to use")
    parser.add_argument("--batch-size", type=int, default=BATCH_SIZE, help="Nombre de requêtes en parallèle")
    parser.add_argument("--resume", action="store_true", help="Reprendre à partir du fichier de sortie existant")
    args = parser.parse_args()

    data, question_key = prepare_dataset(args.dataset)
    output_dir = f"data/results/{args.dataset}"
    output_file = f"{output_dir}/grasp.jsonl"
    os.makedirs(output_dir, exist_ok=True)

    done = 0
    mode = "w"
    if args.resume and os.path.exists(output_file):
        with open(output_file, "r", encoding="utf-8") as f:
            done = sum(1 for _ in f)
        mode = "a"
        print(f"Resuming: {done} questions already processed", flush=True)

    todo = data[done:]

    with open(output_file, mode, encoding="utf-8") as f, \
            ThreadPoolExecutor(max_workers=args.batch_size) as pool, \
            tqdm(total=len(todo), initial=0) as pbar:
        for start in range(0, len(todo), args.batch_size):
            batch = todo[start:start + args.batch_size]
            responses = list(pool.map(lambda it: query_grasp(it[question_key]), batch))
            for item, response in zip(batch, responses):
                item["grasp_response"] = response
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
            f.flush()
            pbar.update(len(batch))


if __name__ == "__main__":
    main()