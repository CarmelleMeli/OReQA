import copy
import logging

from hipporag.information_extraction import openie_openai as oo

log = logging.getLogger("openie_retry_patch")


def install(retry_factor: int = 3, tolerate_failures: bool = True):
    """
    retry_factor       : multiplie la limite de tokens de sortie pour le 2e essai.
    tolerate_failures  : si True, un chunk qui échoue encore après le 2e essai est
                         indexé SANS triplets/entités (il reste retrouvable par
                         recherche dense) au lieu de faire échouer tout l'index.
    """
    if getattr(oo.OpenIE, "_retry_patch_installed", False):
        return                                  
    oo.OpenIE._retry_patch_installed = True
    orig_ner = oo.OpenIE.ner
    orig_triple = oo.OpenIE.triple_extraction

    def _wrap(orig, attr, kind):
        def wrapper(self, chunk_key, *args, **kwargs):
            out = orig(self, chunk_key, *args, **kwargs)
            if not out.metadata.get("error"):
                return out
            first_error = out.metadata["error"]
            clone = copy.copy(self)            # copie superficielle : thread-safe
            setattr(clone, attr, int(getattr(self, attr) * retry_factor))
            out = orig(clone, chunk_key, *args, **kwargs)
            if out.metadata.get("error"):
                log.warning("%s: échec persistant pour %s : %s (1er essai : %s)",
                            kind, chunk_key, out.metadata["error"], first_error)
                if tolerate_failures:
                    out.metadata.pop("error")
                    out.metadata["tolerated_failure"] = True
            return out
        return wrapper

    oo.OpenIE.ner = _wrap(orig_ner, "ner_max_tokens", "NER")
    oo.OpenIE.triple_extraction = _wrap(orig_triple, "triple_max_tokens", "TRIPLES")
