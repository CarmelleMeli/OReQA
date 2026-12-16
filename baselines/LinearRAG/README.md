# LinearRAG on our dataset

Run [LinearRAG](https://github.com/DEEP-PolyU/LinearRAG) on your own wiki pages: first build the index, then answer the benchmark questions.

After clonning the original repository, we needed to adapt the code to work with our OpenAI-compatible embedding endpoint serving `Salesforce/SFR-Embedding-2_R`.

## 4. Configuration (`.env`)

Create a `.env` file in the root of the hipporag directory and fill in the required environment variables as shown below.

```env
# LLM
OPENAI_BASE_URL=https://mon_llmproxy/v1
OPENAI_API_KEY=sk-xxxx

# Embedding
EMBEDDING_BASE_URL=https://embedding.v1/v1
EMBEDDING_API_KEY=xxxx 
```


Notes:
- If your servers use a private CA, put the root certificate in the image so that `SSL_CERT_FILE` contains it.  

```bash
COPY ca-certificates.crt .
RUN cat ca-certificates.crt >> /etc/ssl/certs/ca-certificates.crt
ENV SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt
```


The system use the data expected to be found in the data folder from the project root (`../../data` from here) which contains:

- Wiki pages: `../../data/wiki_pages`
- Benchmark questions: `../../data/wildgraphbench.jsonl`
- Results: `../../data/results/{dataset_name}/linearrag.jsonl`

1. Build the Image

```bash
make build
```

2. Index the corpus

```bash
make run-indexing
```

3. Answer the benchmark questions
Once indexing is complete modify the makefile to specify the dataset you want to use for QA.

```bash
make run-qa
```

The default is the `wildgraphbench` question set. 

The output will be saved in `data/results/{dataset_name}/linearrag.jsonl`.