# src/app/retrieval.py
"""
Retrieval wrapper:
- Provides retrieve(query_text, top_k) -> list of matches
Each match is a dict:
{
  "id": <ticket_id>,
  "label": <label>,
  "document": <cleaned_text>,
  "distance": <similarity_distance>
}
"""

from typing import List, Dict
import os
import chromadb
from chromadb.config import Settings
from src.app.config import CHROMA_DB_DIR
from src.app.embeddings import get_embedding
from src.app.chroma_client import get_client


_COLLECTION_NAME = "tickets"
"""
def _get_chroma_client(persist_directory: str = CHROMA_DB_DIR):
    persist_directory = os.path.abspath(persist_directory)
    print("RETRIEVAL: Using CHROMA_DB_DIR ->", persist_directory)
    settings = Settings(persist_directory=persist_directory)
    client = chromadb.Client(settings)


    # print collections for quick verification
    try:
        cols = client.list_collections()
        print("RETRIEVAL: collections:", [getattr(c, "name", None) for c in cols])
    except Exception as e:
        print("RETRIEVAL: list_collections failed ->", e)
#    return client
"""

def _get_chroma_client(persist_directory: str = CHROMA_DB_DIR):
    persist_directory = os.path.abspath(persist_directory)
    print("RETRIEVAL: Using CHROMA_DB_DIR ->", persist_directory)
    return get_client(persist_directory)


def retrieve(query_text: str, top_k: int = 5) -> List[Dict]:
    """
    Retrieve top_k similar tickets from the Chroma collection.
    Returns list of dicts sorted by increasing distance (most similar first).
    """
    if not query_text or str(query_text).strip() == "":
        return []

    client = _get_chroma_client()
    try:
        collection = client.get_collection(name=_COLLECTION_NAME)
    except Exception as e:
        # give more detailed error to help debugging
        raise RuntimeError(
            f"Chroma collection '{_COLLECTION_NAME}' not found. Build the index first. (Underlying error: {e})"
        )

    q_emb = get_embedding(query_text)
    if not q_emb:
        return []
    

    result = collection.query(
    query_embeddings=[q_emb],            # or query_texts=[q] if you use text queries
    n_results=top_k,
    include=["documents", "metadatas", "distances"],   # remove 'ids'
    )

# debug-print the raw response so we know the returned keys and shape
    print("Query raw result keys:", list(result.keys()) if isinstance(result, dict) else type(result))
    print("Query raw result (first item):", result if isinstance(result, dict) else repr(result))







    # defensive extraction
    ids = result.get("ids", [[]])[0] if result.get("ids") else []
    docs = result.get("documents", [[]])[0] if result.get("documents") else []
    metas = result.get("metadatas", [[]])[0] if result.get("metadatas") else []
    dists = result.get("distances", [[]])[0] if result.get("distances") else []

    matches = []
    for idx, doc, meta, dist in zip(ids, docs, metas, dists):
        label = None
        if isinstance(meta, dict):
            label = meta.get("label")
        else:
            label = meta
        matches.append({
            "id": idx,
            "label": label,
            "document": doc,
            "distance": dist,
        })

    return matches

# Quick test when run directly
if __name__ == "__main__":
    q = "I cannot login after password reset"
    print("Query:", q)
    res = retrieve(q, top_k=5)
    for i, r in enumerate(res, 1):
        print(f"{i}. id={r['id']} label={r['label']} dist={r['distance']:.4f}")
        print("   snippet:", r["document"][:200])


