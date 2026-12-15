"""Multilingual E5 embeddings and exact cosine retrieval."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

MODEL_NAME = "intfloat/multilingual-e5-small"
MODEL_REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
DIMENSIONS = 384
MAX_TOKENS = 512


@dataclass(frozen=True)
class Passage:
    id: str
    text: str


@dataclass(frozen=True)
class SearchResult:
    passage: Passage
    score: float


@lru_cache(maxsize=1)
def get_model():
    from sentence_transformers import SentenceTransformer

    cache = Path(__file__).resolve().parent / ".models"
    snapshot = cache / ("models--" + MODEL_NAME.replace("/", "--")) / "snapshots" / MODEL_REVISION
    required_files = (
        "model.safetensors", "modules.json", "config.json",
        "tokenizer.json", "1_Pooling/config.json",
    )
    if all((snapshot / name).is_file() for name in required_files):
        model = SentenceTransformer(str(snapshot), device="cpu", local_files_only=True)
    else:
        model = SentenceTransformer(
            MODEL_NAME,
            revision=MODEL_REVISION,
            device="cpu",
            cache_folder=str(cache),
        )
    model.max_seq_length = MAX_TOKENS
    if model.get_sentence_embedding_dimension() != DIMENSIONS:
        raise RuntimeError("Unexpected embedding dimensions")
    return model


def embed(texts, *, query=False):
    """Encode nonempty strings into unit-normalized float32 vectors."""
    import numpy as np

    texts = list(texts)
    if not texts:
        return np.empty((0, DIMENSIONS), dtype=np.float32)
    if any(not isinstance(text, str) or not text.strip() for text in texts):
        raise ValueError("Embedding inputs must contain nonempty text")
    prefix = "query: " if query else "passage: "
    return get_model().encode(
        [prefix + text.strip() for text in texts],
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
    )


def search(query, passages, *, top_k=5):
    """Rank passages by cosine similarity; caller supplies authorized passages."""
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query must contain nonempty text")
    if top_k < 1:
        raise ValueError("top_k must be positive")
    passages = list(passages)
    if not passages:
        return []
    query_vector = embed([query], query=True)[0]
    passage_vectors = embed([passage.text for passage in passages])
    scores = passage_vectors @ query_vector
    ranked = sorted(zip(passages, scores), key=lambda result: -float(result[1]))
    return [SearchResult(passage, float(score)) for passage, score in ranked[:top_k]]
