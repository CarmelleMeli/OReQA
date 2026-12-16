import logging
import os
import time

import httpx
import numpy as np
import openai
from openai import OpenAI

logger = logging.getLogger(__name__)


class RemoteEmbeddingModel:
    """Wraps an OpenAI-compatible /embeddings endpoint with the encode() API used by LinearRAG."""

    def __init__(self, model, base_url, api_key, max_retries=5):
        self.model = model
        self.max_retries = max_retries
        self.default_batch = int(os.getenv("EMBEDDING_BATCH_SIZE", "16"))
        self.max_batch = int(os.getenv("EMBEDDING_MAX_BATCH", "16"))
        verify = os.getenv("SSL_CERT_FILE")
        if isinstance(verify, str) and not os.path.exists(verify):
            logger.warning(f"[embed] CA bundle not found at {verify}, falling back to certifi")
            verify = True

        logger.info(
            f"[embed] init model={model} base_url={base_url} verify={verify} "
            f"trust_env=False batch={self.default_batch} max_batch={self.max_batch} "
            f"retries={max_retries} api_key_set={bool(api_key)}"
        )
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            max_retries=0,  # retries are handled in _embed_batch
            http_client=httpx.Client(verify=verify, timeout=120.0, trust_env=False),
        )
        self.dim = None

    # ---------- diagnostics ----------
    @staticmethod
    def _describe_error(e):
        parts = [f"{type(e).__name__}: {str(e)[:300]}"]
        if isinstance(e, openai.APIStatusError):
            parts.append(f"status={e.status_code}")
            try:
                parts.append(f"body={e.response.text[:300]!r}")
            except Exception:
                pass
        cause = e.__cause__
        depth = 0
        while cause is not None and depth < 4:
            parts.append(f"cause={type(cause).__name__}: {str(cause)[:200]}")
            cause = cause.__cause__
            depth += 1
        return " | ".join(parts)

    @staticmethod
    def _is_retryable(e):
        if isinstance(e, (openai.APIConnectionError, openai.APITimeoutError)):
            return True
        if isinstance(e, openai.APIStatusError):
            return e.status_code == 429 or e.status_code >= 500
        return False

    def probe(self):
        """Quick health check: embed one short text. Call once at startup."""
        t0 = time.time()
        vec = self._call(["health check"])
        logger.info(f"[embed] probe OK dim={len(vec[0])} in {time.time() - t0:.2f}s")
        return len(vec[0])

    # ---------- core ----------
    def _call(self, texts):
        response = self.client.embeddings.create(model=self.model, input=texts)
        if len(response.data) != len(texts):
            raise ValueError(f"Expected {len(texts)} embeddings, got {len(response.data)}")
        return [item.embedding for item in sorted(response.data, key=lambda d: d.index)]

    def _embed_batch(self, texts):
        lengths = [len(t) for t in texts]
        for attempt in range(1, self.max_retries + 1):
            t0 = time.time()
            try:
                vecs = self._call(texts)
                logger.debug(f"[embed] batch ok n={len(texts)} max_chars={max(lengths)} "
                             f"in {time.time() - t0:.2f}s (attempt {attempt})")
                return vecs
            except Exception as e:
                elapsed = time.time() - t0
                logger.warning(
                    f"[embed] FAILED attempt {attempt}/{self.max_retries} after {elapsed:.1f}s "
                    f"n={len(texts)} max_chars={max(lengths)} total_chars={sum(lengths)} "
                    f"-> {self._describe_error(e)}"
                )
                if not self._is_retryable(e):
                    raise
                if attempt == self.max_retries:
                    break
                wait = min(2 ** attempt, 30)
                logger.warning(f"[embed] retrying in {wait}s")
                time.sleep(wait)

        # all retries exhausted: split the batch to isolate a bad text
        if len(texts) > 1:
            mid = len(texts) // 2
            logger.error(f"[embed] splitting batch of {len(texts)} into {mid} + {len(texts) - mid}")
            return self._embed_batch(texts[:mid]) + self._embed_batch(texts[mid:])
        logger.error(f"[embed] giving up on single text (chars={lengths[0]}): {texts[0][:200]!r}")
        raise RuntimeError("Embedding failed for a single text after all retries")

    def encode(self, sentences, normalize_embeddings=True, show_progress_bar=False, batch_size=None, **kwargs):
        single = isinstance(sentences, str)
        texts = [sentences] if single else list(sentences)
        if not texts:
            return np.zeros((0, self.dim or 0), dtype=np.float32)

        bs = min(batch_size or self.default_batch, self.max_batch)
        n_batches = (len(texts) + bs - 1) // bs
        logger.info(f"[embed] encode {len(texts)} texts in {n_batches} batches (bs={bs})")

        t_start = time.time()
        vectors = []
        for i, start in enumerate(range(0, len(texts), bs), 1):
            vectors.extend(self._embed_batch(texts[start:start + bs]))
            if i % 20 == 0 or i == n_batches:
                rate = i / (time.time() - t_start)
                logger.info(f"[embed] {i}/{n_batches} batches ({rate:.2f} batch/s)")

        embeddings = np.asarray(vectors, dtype=np.float32)
        self.dim = embeddings.shape[1]
        if normalize_embeddings:
            norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
            embeddings = embeddings / np.clip(norms, 1e-12, None)
        return embeddings[0] if single else embeddings
