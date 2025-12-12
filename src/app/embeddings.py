# src/app/embeddings.py
"""
Embedding utilities.
- Loads a sentence-transformers model once.
- Exposes get_embedding(text) -> list[float]
- Exposes batch_get_embeddings(list_of_texts) -> list[list[float]]
"""

from sentence_transformers import SentenceTransformer
from typing import List, Iterable
import numpy as np

# Keep a single global model instance so loading happens once
_MODEL_NAME = "all-MiniLM-L6-v2"
_model: SentenceTransformer | None = None

def _ensure_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(_MODEL_NAME)
    return _model

def get_embedding(text: str) -> List[float]:
    """
    Return a dense vector (list of floats) for the provided text.
    - Returns [] for empty input.
    """
    if text is None:
        return []
    txt = str(text).strip()
    if txt == "":
        return []
    model = _ensure_model()
    vec = model.encode(txt, show_progress_bar=False)
    # convert numpy array -> python list for serialization/storage
    if isinstance(vec, np.ndarray):
        return vec.tolist()
    return list(vec)

def batch_get_embeddings(texts: Iterable[str], batch_size: int = 64) -> List[List[float]]:
    """
    Compute embeddings for a list/iterable of texts in batches.
    Returns list of embeddings in the same order.
    """
    texts = list(texts)
    model = _ensure_model()
    embeddings = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        vecs = model.encode(batch, show_progress_bar=False)
        # ensure list of lists
        for v in vecs:
            if isinstance(v, np.ndarray):
                embeddings.append(v.tolist())
            else:
                embeddings.append(list(v))
    return embeddings

# Quick sanity test if run directly (optional)
if __name__ == "__main__":
    print("Loading model and embedding a test sentence...")
    v = get_embedding("This is a test ticket about login problems.")
    print("Embedding length:", len(v))
