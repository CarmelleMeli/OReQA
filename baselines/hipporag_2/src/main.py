#!/usr/bin/env python
import argparse
import json
import logging
import os
import sys
import pandas as pd
import pyarrow.parquet as pq
from pathlib import Path

from dotenv import load_dotenv

from hipporag import HippoRAG                     
from hipporag.utils.config_utils import BaseConfig  
from hipporag.utils.misc_utils import Chunk
from sfr_embedding import SFREmbeddingModel     

import openie_retry_patch
openie_retry_patch.install(retry_factor=3, tolerate_failures=True)

_read_parquet_original = pd.read_parquet

def _read_parquet_par_lots(path, *args, **kwargs):
    if args or kwargs:
        return _read_parquet_original(path, *args, **kwargs)

    logging.info("Lecture par lots de %s", path)
    pf = pq.ParquetFile(path)
    frames = [b.to_pandas() for b in pf.iter_batches(batch_size=50_000)]
    if not frames:
        return _read_parquet_original(path)
    return pd.concat(frames, ignore_index=True)

pd.read_parquet = _read_parquet_par_lots
# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #
load_dotenv()

DOCS_DIR = Path("data/wiki_pages") 
SAVE_DIR = "outputs/index_hipporag2"      # Were the index is stored

LLM_MODEL = os.getenv("LLM_MODEL", "openai/gpt-5.6-luna")
EMBEDDING_MODEL = "Salesforce/SFR-Embedding-2_R"

CHUNK_MAX_WORDS = 400      
CHUNK_OVERLAP_WORDS = 50  

PROJECT_ROOT = Path(__file__).resolve().parent

LLM_BASE_URL = os.getenv("LLM_BASE_URL")
EMBEDDING_BASE_URL = os.getenv("EMBEDDING_BASE_URL")
os.getenv("LLM_API_KEY")

os.environ.setdefault("OPENAI_API_KEY", "EMPTY")


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def build_hipporag() -> HippoRAG:
    config = BaseConfig(
        save_dir=SAVE_DIR,
        llm_name=LLM_MODEL,
        llm_base_url=LLM_BASE_URL,
        llm_api_key_env="LLM_API_KEY",
        embedding_model_name=EMBEDDING_MODEL,
        embedding_base_url=EMBEDDING_BASE_URL,
        embedding_provider="openai",    
        embedding_batch_size=8,
        #temperature=None,
        max_new_tokens=2048,
        rerank_dspy_file_path="/usr/local/lib/python3.10/site-packages/hipporag/prompts/dspy_prompts/filter_llama3.3-70B-Instruct.json",
        retrieval_top_k=5,
        linking_top_k=5,
        qa_top_k=5,
        openie_mode="online", 
    )
    embedding_model = SFREmbeddingModel(
        global_config=config,
        embedding_model_name=EMBEDDING_MODEL,
    )

    logging.info("Building HippoRAG instance with configuration: %s", config)
    return HippoRAG(global_config=config, embedding_model=embedding_model, index_identity="sfr-instruct-v1")


# --------------------------------------------------------------------------- #
# Load data
# --------------------------------------------------------------------------- #
def split_text(text, max_words=CHUNK_MAX_WORDS, overlap=CHUNK_OVERLAP_WORDS):
    """Split a text into segments of approximately `max_words` words, while preserving paragraphs as much as possible.
    Paragraphs that are too long are resplit using a sliding window with overlap."""

    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    chunks, current, count = [], [], 0

    def flush():
        nonlocal current, count
        if current:
            chunks.append(" ".join(current))
        if overlap and current:
            tail = " ".join(current).split()[-overlap:]
            current, count = [" ".join(tail)], len(tail)
        else:
            current, count = [], 0

    for para in paragraphs:
        words = para.split()
        if len(words) > max_words:
            if current:
                flush()
            step = max(1, max_words - overlap)
            for i in range(0, len(words), step):
                piece = words[i:i + max_words]
                chunks.append(" ".join(piece))
                if i + max_words >= len(words):
                    break
            current, count = [], 0
            continue
        if count + len(words) > max_words:
            flush()
        current.append(para)
        count += len(words)
    if current and (not chunks or " ".join(current) != chunks[-1]):
        chunks.append(" ".join(current))
    return chunks


def load_docs(limit=None):
    files = sorted(DOCS_DIR.glob("*.txt"))
    if not files:
        sys.exit(f"[ERREUR] Aucun .txt trouvé dans {DOCS_DIR}")
    if limit:
        files = files[:limit]
    chunks = []
    n_pages = 0
    for f in files:
        text = f.read_text(encoding="utf-8", errors="ignore").strip()
        if not text:
            continue
        n_pages += 1
        title = f.stem.replace("_", " ")
        for i, piece in enumerate(split_text(text)):
            # The title is repeated in each section: it preserves the context
            chunks.append(Chunk(
                content=f"{title}\n{piece}",
                source_id=f.name,
                metadata={"title": title, "chunk_index": i},
            ))
    logging.info("%d pages -> %d passages (max %d mots, recouvrement %d)",
                 n_pages, len(chunks), CHUNK_MAX_WORDS, CHUNK_OVERLAP_WORDS)
    return chunks


def load_questions(dataset="wildgraphbench", limit=None):
    QUESTIONS_FILE = Path(f"data/{dataset}.jsonl")
    if not QUESTIONS_FILE.exists():
        sys.exit(f"[ERREUR] Fichier introuvable : {QUESTIONS_FILE}")
    rows = []
    with QUESTIONS_FILE.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    if limit:
        rows = rows[:limit]

    def pick(d, keys):
        for k in keys:
            if k in d and d[k] not in (None, ""):
                return d[k]
        return None

    queries, answers = [], []
    for r in rows:
        q = pick(r, ["question", "questions", "q"])
        if q is None:
            sys.exit(f"[ERREUR] Pas de clé 'question' dans : {r}")
        queries.append(q)
        a = pick(r, ["answer", "answers", "gold_statements"])
        answers.append(None if a is None else ([a] if isinstance(a, str) else list(a)))

    has_answers = all(a is not None for a in answers)
    logging.info("%d questions chargées (réponses gold: %s)",
                 len(queries), has_answers)
    return rows, queries, (answers if has_answers else None)

def to_string(gold):
    if isinstance(gold, (list, tuple, set)):
        return [str(g) for g in gold]
    return str(gold)

# --------------------------------------------------------------------------- #
# Steps
# --------------------------------------------------------------------------- #
def run_index(limit=None):
    hippo = build_hipporag()
    docs = load_docs(limit)
    hippo.index(docs=docs) 
    logging.info("Indexation terminée. Index sauvegardé dans %s", SAVE_DIR)
    return hippo


def run_qa(hippo=None, dataset="wildgraphbench", limit=None):
    hippo = hippo or build_hipporag()
    hippo.index(docs=load_docs())

    corpus_questions, queries, answers = load_questions(dataset=dataset, limit=limit)
    questions_par_texte = {q["question"]: q for q in corpus_questions}

    results_file = Path(f"data/results/{dataset}/hipporag.jsonl")
    results_file.parent.mkdir(parents=True, exist_ok=True)

    faits = {}
    if results_file.exists():
        with results_file.open(encoding="utf-8") as f:
            for ligne in f:
                try:
                    r = json.loads(ligne)
                    faits[r["id"]] = r
                except (json.JSONDecodeError, KeyError):
                    logging.warning("Ligne illisible ignorée dans %s", results_file)

    echecs = []
    with results_file.open("a", encoding="utf-8") as f:
        for query, gold in zip(queries, answers):
            question = questions_par_texte[query]
            if question["id"] in faits:
                continue

            try:
                result = hippo.rag_qa(queries=[query], gold_docs=None, gold_answers=[to_string(gold)])
                query_solutions, _, _, _, metrics = result
                solution = query_solutions[0].to_dict()
            except Exception:
                logging.exception("Échec pour la question %s", question["id"])
                echecs.append(question["id"])
                continue

            record = {
                "id": question["id"],
                "question": query,
                "predicted_answer": solution.get("answer", ""),
                "question_type": question.get("question_type", []),
                "gold_answer": question.get("answer", question.get("gold_statements", [])),
                "retrieved_docs": [d[:200] for d in solution.get("docs", [])[:3]],
                "metrics": metrics,
            }
            f.write(json.dumps(record, ensure_ascii=False, default=float) + "\n")
            f.flush()  # écrit immédiatement sur disque
            faits[record["id"]] = record

    # ids = {questions_par_texte[q]["id"] for q in queries}
    # scores = [r["metrics"] for i, r in faits.items() if i in ids and "metrics" in r]
    # if scores:
    #     moyennes = {k: sum(s[k] for s in scores) / len(scores) for k in scores[0]}
    #     logging.info("Métriques QA sur %d questions : %s", len(scores), moyennes)

    logging.info("Résultats dans %s ; %d échec(s) : %s", results_file, len(echecs), echecs)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("step", choices=["index", "qa", "all"])
    p.add_argument("--limit", type=int, default=None,
                   help="Maximum number of documents (index) or questions (qa) for a quick test")
    p.add_argument("--dataset", default="wildgraphbench",
                   help="Name of the dataset to use")
    args = p.parse_args()

    if args.step == "index":
        run_index(args.limit)
    elif args.step == "qa":
        run_qa(dataset=args.dataset, limit=args.limit)
    else:
        h = run_index()
        run_qa(hippo=h, dataset=args.dataset, limit=args.limit)


if __name__ == "__main__":
    main()
