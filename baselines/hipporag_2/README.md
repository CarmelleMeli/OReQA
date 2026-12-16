# HippoRAG 2 Execution

This repository contains the code and commands to run [HippoRAG 2](https://github.com/OSU-NLP-Group/HippoRAG) on a corpus of Wikipedia pages: **indexing** of the corpus, followed by **question-answering**.

We used HippoRAG version 2.0.0a5 (installed from GitHub, `main` branch, commit `d5c8329422e0a0b834a15874545cb6a74b4f9b26`) |

Since the original hipporag2 does not support our instruction-based embedding deploy locally (`Salesforce/SFR-Embedding-2_R`), this repository includes a custom client (`sfr_embedding.py`) to handle embeddings with the specified instruction and local cache.


## Configuration

Create a `.env` file in the root of the hipporag directory:

```
LLM_BASE_URL=https://<llm-url>/v1
LLM_API_KEY=<your-key>
EMBEDDING_API_BASE=https://<embedding-url>/v1
```

The embedding API does not require a key. Only the LLM requires one.
The system use the data expected to be found in the data folder from the project root: (`../../data` from here)

1. Build the Image

```bash
make build
```

2. Index the corpus

```bash
make run-indexing
```

Indexing involves three steps:

1. splitting pages into passages (about 400 words, with overlap);
2. extracting entities and triplets using the LLM (OpenIE), the longest step and the only one that calls the LLM;
3. computing embeddings (passages, entities, facts) and then building the graph.

The index is written to `outputs/`. Calls to the LLM and computed embeddings are cached in the same folder: in case of interruption, simply rerun the command, only what is missing will be recalculated (first remove the old container, see below).

3. Run the QA on a dataset

Once indexing is complete modify the makefile to specify the dataset you want to use for QA.

```bash
make run-qa
```
The default is the `wildgraphbench` question set. 

The output will be saved in `data/results/{dataset}/hipporag.jsonl`.
