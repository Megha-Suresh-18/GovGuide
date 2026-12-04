"""Sentence-Transformers embedding wrapper with offline hashing fallback."""

from __future__ import annotations

import hashlib
import logging
import os
import re
from typing import Iterable

import numpy as np
from config import Config

logger = logging.getLogger(__name__)

_MODEL = None
_MODEL_LOAD_FAILED = False
FALLBACK_DIM = 384


def _get_sentence_transformer():
    global _MODEL, _MODEL_LOAD_FAILED
    if _MODEL is not None:
        return _MODEL
    if _MODEL_LOAD_FAILED:
        return None
    try:
        from sentence_transformers import SentenceTransformer

        allow_download = os.getenv("GOVGUIDE_DOWNLOAD_EMBEDDINGS", "0") == "1"
        _MODEL = SentenceTransformer(
            Config.EMBEDDING_MODEL,
            local_files_only=not allow_download,
        )
        return _MODEL
    except Exception as exc:
        logger.warning(
            "SentenceTransformer '%s' unavailable locally (%s). Using deterministic hashing fallback.",
            Config.EMBEDDING_MODEL,
            exc,
        )
        _MODEL_LOAD_FAILED = True
        return None


def _hash_embed_texts(texts: list[str], dim: int = FALLBACK_DIM) -> np.ndarray:
    """Deterministic feature-hashing fallback when pretrained model cannot be downloaded."""
    matrix = np.zeros((len(texts), dim), dtype="float32")
    for row_idx, text in enumerate(texts):
        tokens = re.findall(r"[\w]+", text.lower())
        # Add character trigrams for multilingual / fuzzy matching resilience
        ngrams = list(tokens)
        compact = re.sub(r"\s+", " ", text.lower())
        for i in range(max(0, len(compact) - 2)):
            ngrams.append(compact[i : i + 3])
        for gram in ngrams:
            digest = hashlib.blake2b(gram.encode("utf-8"), digest_size=4).digest()
            bucket = int.from_bytes(digest, "little") % dim
            matrix[row_idx, bucket] += 1.0
        norm = np.linalg.norm(matrix[row_idx])
        if norm > 0:
            matrix[row_idx] /= norm
    return matrix


def embed_texts(texts: Iterable[str], force_fallback: bool = False) -> tuple[np.ndarray, str]:
    """Generate L2-normalized float32 embeddings for a list of texts.

    Returns:
        (vectors, backend_name)
    """
    text_list = [str(t) for t in texts]
    if not text_list:
        return np.zeros((0, FALLBACK_DIM), dtype="float32"), "empty"

    if not force_fallback:
        model = _get_sentence_transformer()
        if model is not None:
            vecs = model.encode(
                text_list,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=False,
            ).astype("float32")
            return vecs, f"sentence-transformers:{Config.EMBEDDING_MODEL}"

    return _hash_embed_texts(text_list), "deterministic-hash-fallback"
