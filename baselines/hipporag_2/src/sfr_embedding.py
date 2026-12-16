"""
Modèle d'embedding OpenAI-compatible pour SFR-Embedding-2_R avec préfixe d'instruction.

SFR-Embedding-2_R attend, côté REQUÊTE uniquement :
    "Instruct: {tâche}\nQuery: {requête}"
Les passages / entités / faits sont encodés tels quels (sans préfixe).

HippoRAG appelle batch_encode(..., instruction="...") pour les requêtes et
sans instruction pour les documents. Avec query_instruction_mode = "distinct",
HippoRAG utilise une instruction différente pour la recherche de faits
(query_to_fact) et de passages (query_to_passage), comme pour NV-Embed-v2.
"""
from typing import List

import numpy as np
from tqdm import tqdm

from hipporag.embedding_model.OpenAI import OpenAIEmbeddingModel


class SFREmbeddingModel(OpenAIEmbeddingModel):
    query_instruction_mode = "distinct"

    @staticmethod
    def _with_instruction(texts: List[str], instruction: str) -> List[str]:
        return [f"Instruct: {instruction}\nQuery: {t}" for t in texts]

    def encode(self, texts: List[str]) -> np.ndarray:
        # Version de OpenAIEmbeddingModel.encode qui CONSERVE le "\n" du préfixe
        # (l'original remplace tous les "\n" par des espaces).
        if not texts:
            raise ValueError("Embedding input cannot be empty.")
        texts = [t if t.strip() else " " for t in texts]
        self.last_usage = None
        try:
            response = self.client.embeddings.create(
                input=texts, model=self.request_model_name, encoding_format="float"
            )
        except Exception:
            self.last_usage = {"usage_unknown": True, "complete": False}
            raise
        usage = getattr(response, "usage", None)
        prompt_tokens = getattr(usage, "prompt_tokens", 0) or 0
        total_tokens = getattr(usage, "total_tokens", None) or prompt_tokens
        self.last_usage = {"prompt_tokens": prompt_tokens, "total_tokens": total_tokens}
        data = sorted(response.data, key=lambda item: item.index)
        if [d.index for d in data] != list(range(len(texts))):
            raise ValueError("Les indices de la réponse d'embedding ne correspondent pas aux entrées.")
        return np.asarray([d.embedding for d in data], dtype=np.float32)

    def batch_encode(self, texts, **kwargs) -> np.ndarray:
        if isinstance(texts, str):
            texts = [texts]
        instruction = kwargs.pop("instruction", None)
        unsupported = set(kwargs) - {"batch_size", "norm"}
        if unsupported:
            raise TypeError(f"Options non supportées : {', '.join(sorted(unsupported))}")

        if instruction:                         # requête -> préfixe SFR
            texts = self._with_instruction(list(texts), instruction)
        else:                                   # document -> texte brut, "\n" aplatis
            texts = [t.replace("\n", " ") for t in texts]

        batch_size = kwargs.get("batch_size", self.embedding_config.encode_params["batch_size"])
        outputs = []
        usage = {"prompt_tokens": 0, "total_tokens": 0}
        with tqdm(total=len(texts), desc="Batch Encoding", disable=len(texts) <= batch_size) as pbar:
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                outputs.append(self.encode(batch))
                usage["prompt_tokens"] += self.last_usage["prompt_tokens"]
                usage["total_tokens"] += self.last_usage["total_tokens"]
                pbar.update(len(batch))
        self.last_usage = usage
        return self._normalize_embeddings(np.concatenate(outputs), normalize=kwargs.get("norm"))
