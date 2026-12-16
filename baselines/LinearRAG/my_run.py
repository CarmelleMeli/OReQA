import argparse
import glob
import json
import os
from pathlib import Path
import shutil
from datetime import datetime

from src.chunking import chunk_text
from src.config import LinearRAGConfig
from src.LinearRAG import LinearRAG
from src.remote_embedding import RemoteEmbeddingModel
from src.utils import LLM_Model, setup_logging
import logging
logger = logging.getLogger(__name__)

from dotenv import load_dotenv

load_dotenv()

def parse_arguments():
    parser = argparse.ArgumentParser()
    parser.add_argument("--wiki_dir", default="data/wiki_pages", help="Folder containing the .txt wiki pages")
    parser.add_argument("--questions", default="wildgraphbench", help="name of the corpus question to run")
    parser.add_argument("--dataset_name", default="graphragbench", help="Name used for the index folder under import/")
    parser.add_argument("--max_words", type=int, default=400, help="Target passage size in words")
    parser.add_argument("--overlap_words", type=int, default=50, help="Overlap in words for paragraphs longer than max_words")
    parser.add_argument("--spacy_model", default=os.getenv("SPACY_MODEL", "en_core_web_trf"))
    parser.add_argument("--embedding_model", default=os.getenv("EMBEDDING_MODEL", "Salesforce/SFR-Embedding-2_R"))
    parser.add_argument("--embedding_base_url", default=os.getenv("EMBEDDING_BASE_URL"))
    parser.add_argument("--embedding_api_key", default=os.getenv("EMBEDDING_API_KEY"))
    parser.add_argument("--embedding_batch_size", type=int, default=64)
    parser.add_argument("--llm_model", default=os.getenv("LLM_MODEL", "gpt-5.6-luna"))
    parser.add_argument("--max_workers", type=int, default=8)
    parser.add_argument("--max_iterations", type=int, default=3)
    parser.add_argument("--iteration_threshold", type=float, default=0.4)
    parser.add_argument("--passage_ratio", type=float, default=2)
    parser.add_argument("--top_k_sentence", type=int, default=3)
    parser.add_argument("--retrieval_top_k", type=int, default=5, help="Number of passages given to the LLM and saved")
    parser.add_argument("--use_vectorized_retrieval", action="store_true")
    parser.add_argument("--index", action="store_true", help="Run indexing")
    parser.add_argument("--qa", action="store_true", help="Run question answering using the index")
    parser.add_argument("--rebuild", action="store_true", help="Delete the existing index for this dataset before indexing")
    args = parser.parse_args()
    if args.dataset_name in ("", ".", "..") or os.path.basename(args.dataset_name) != args.dataset_name:
        parser.error("--dataset_name must be a single directory name")
    if not args.index and not args.qa:
        args.index = args.qa = True
    if args.rebuild and not args.index:
        parser.error("--rebuild requires indexing; use --index")
    return args


def build_passages(wiki_dir, max_words, overlap_words):
    passages, sources = [], []
    for f in sorted(Path(wiki_dir).glob("*.txt")):
        title = f.stem.replace("_", " ")
        for chunk in chunk_text(f.read_text(encoding="utf-8"), max_words, overlap_words):
            chunk = f"{title}\n{chunk}"
            passages.append(chunk)
            sources.append(os.path.basename(f.name))
    return passages, sources


# def load_questions(path):
#     with open(path, "r", encoding="utf-8") as f:
#         return [json.loads(line) for line in f if line.strip()]

def load_questions(dataset_name: str):
    if dataset_name in ["qald", "kgqa_gen", "ifqa", "wildgraphbench"]:
        with open(f"data/{dataset_name}.jsonl", "r", encoding="utf-8") as f:
            data = [json.loads(line) for line in f if line.strip()]
        return data
    raise ValueError(
        f"Unsupported dataset: {dataset_name}. "
        "You should pick from 'qald', 'kgqa_gen', 'ifqa', 'wildgraphbench'."
    )


def split_indexed_passage(indexed_text):
    index, text = indexed_text.split(":", 1)
    return int(index), text


def main():
    args = parse_arguments()
    if not args.embedding_base_url or not args.embedding_api_key:
        raise SystemExit("EMBEDDING_BASE_URL and EMBEDDING_API_KEY must be set (or passed as arguments).")

    working_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "import")
    index_dir = os.path.join(working_dir, args.dataset_name)

    time_str = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    setup_logging(f"results/{args.dataset_name}/{time_str}/log.txt")

    chunks, sources = build_passages(args.wiki_dir, args.max_words, args.overlap_words)

    passages = [f"{idx}:{chunk}" for idx, chunk in enumerate(chunks)]
    print(f"Built {len(passages)} passages from {len(set(sources))} documents")
    if not passages:
        raise SystemExit(f"No passages found in {args.wiki_dir}.")
    if args.rebuild and os.path.exists(index_dir):
        shutil.rmtree(index_dir)

    config = LinearRAGConfig(
        dataset_name=args.dataset_name,
        working_dir=working_dir,
        embedding_model=RemoteEmbeddingModel(args.embedding_model, args.embedding_base_url, args.embedding_api_key),
        spacy_model=args.spacy_model,
        max_workers=args.max_workers,
        llm_model=LLM_Model(args.llm_model) if args.qa else None,
        max_iterations=args.max_iterations,
        iteration_threshold=args.iteration_threshold,
        passage_ratio=args.passage_ratio,
        top_k_sentence=args.top_k_sentence,
        retrieval_top_k=args.retrieval_top_k,
        batch_size=args.embedding_batch_size,
        use_vectorized_retrieval=args.use_vectorized_retrieval,
    )

    rag_model = LinearRAG(global_config=config)
    if args.index:
        print("Starting indexing")
        rag_model.index(passages)
        print("Indexing completed.")
    else:
        rag_model.load_index()
        print(f"Loaded index from {index_dir}")

    if not args.qa:
        return

    for passage in rag_model.passage_embedding_store.texts:
        idx, _ = split_indexed_passage(passage)
        if idx < 0 or idx >= len(passages) or passages[idx] != passage:
            raise SystemExit(
                "The wiki pages or chunking settings do not match the existing index. "
                "Use the original corpus and settings, or rebuild the index with --index --rebuild."
            )

    questions = load_questions(args.questions)
    results = rag_model.qa(questions)

    output_dir = f"data/results/{args.questions}"
    output_file = f"{output_dir}/linearrag.jsonl"
    os.makedirs(output_dir, exist_ok=True)

    #os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    
    with open(output_file, "w", encoding="utf-8") as f:
        for question, result in zip(questions, results):
            top_documents = []
            for rank, (passage, score) in enumerate(zip(result["sorted_passage"], result["sorted_passage_scores"]), start=1):
                idx, text = split_indexed_passage(passage)
                top_documents.append({
                    "rank": rank,
                    "source": sources[idx],
                    "score": score,
                    "text": text[:200],
                })
            record = {
                "id": question["id"],
                "question": question["question"],
                "gold_answer": question.get("answer", question.get("gold_statements", [])),
                "predicted_answer": result["pred_answer"],
                "question_type": question.get("question_type", []),
                "retrieved_documents": top_documents[:3],
            }
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
            f.flush()
    logger.info(f"Saved {len(results)} predictions to {output_file}")

if __name__ == "__main__":
    main()
