"""Semantic similarity engine: optional local Sentence Transformers + TF-IDF cosine fallback."""

from __future__ import annotations

import logging
from typing import List, Optional, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_MODEL_CACHE = None
_MODEL_TRIED = False


def _get_sentence_transformer():
    global _MODEL_CACHE, _MODEL_TRIED
    settings = get_settings()
    if not settings.use_local_embeddings:
        return None
    if _MODEL_TRIED:
        return _MODEL_CACHE
    _MODEL_TRIED = True
    try:
        from sentence_transformers import SentenceTransformer  # type: ignore

        _MODEL_CACHE = SentenceTransformer(settings.embedding_model)
        logger.info("Loaded SentenceTransformer model: %s", settings.embedding_model)
    except ImportError:
        logger.info("sentence-transformers not installed; using TF-IDF semantic similarity fallback.")
        _MODEL_CACHE = None
    except Exception as exc:
        logger.warning("Could not load embedding model '%s'; using TF-IDF fallback: %s", settings.embedding_model, exc)
        _MODEL_CACHE = None
    return _MODEL_CACHE


def compute_text_embeddings(texts: List[str]) -> Tuple[Optional[List[List[float]]], str]:
    """Return embeddings list and method name when SentenceTransformers is available."""
    model = _get_sentence_transformer()
    if model is None or not texts:
        return None, "tfidf_cosine"
    try:
        vectors = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return [vec.tolist() for vec in vectors], f"sentence_transformers:{get_settings().embedding_model}"
    except Exception as exc:
        logger.warning("Embedding encoding failed; falling back to TF-IDF: %s", exc)
        return None, "tfidf_cosine"


def compute_semantic_similarities(
    candidate_text: str,
    job_texts: List[str],
    cached_job_embeddings: Optional[List[Optional[List[float]]]] = None,
) -> Tuple[List[float], str]:
    """Return normalized cosine similarity scores in [0, 1] for each job text."""
    if not job_texts or not candidate_text.strip():
        return [0.0 for _ in job_texts], "empty"

    model = _get_sentence_transformer()
    if model is not None:
        try:
            cand_vec = model.encode([candidate_text], normalize_embeddings=True, show_progress_bar=False)[0]
            use_cached = (
                cached_job_embeddings
                and len(cached_job_embeddings) == len(job_texts)
                and all(e and len(e) == len(cand_vec) for e in cached_job_embeddings)
            )
            if use_cached:
                job_mat = np.array(cached_job_embeddings, dtype=np.float32)
            else:
                job_mat = model.encode(job_texts, normalize_embeddings=True, show_progress_bar=False)
            sims = np.dot(job_mat, cand_vec)
            # Clip cosine range cleanly to [0, 1]
            scores = [float(max(0.0, min(1.0, (s + 0.05) / 0.85))) for s in sims]
            return scores, f"sentence_transformers:{get_settings().embedding_model}"
        except Exception as exc:
            logger.warning("SentenceTransformer scoring failed; using TF-IDF fallback: %s", exc)

    # Reliable deterministic fallback using TF-IDF n-gram cosine similarity
    try:
        vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            max_features=8000,
            sublinear_tf=True,
        )
        corpus = [candidate_text] + [t or "" for t in job_texts]
        matrix = vectorizer.fit_transform(corpus)
        sims = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
        # Rescale typical TF-IDF resume-to-JD similarity (0.0 - 0.55) onto [0, 1] smoothly
        scores = [float(max(0.0, min(1.0, s * 2.1))) for s in sims]
        return scores, "tfidf_cosine"
    except ValueError:
        return [0.0 for _ in job_texts], "tfidf_cosine"
