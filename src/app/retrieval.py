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
from src.app.config import CHROMA_DB_DIR
from src.app.embeddings import get_embedding
from src.app.chroma_client import get_client

_COLLECTION_NAME = "tickets"


# ---------------------------
# Pretty print helper function
# ---------------------------
def pretty_print_query_result(result):
    """
    Given the raw result dict from Chroma collection.query(),
    print a clean, readable list like:

    1. id=123 ticket_id=123 label=Billing inquiry dist=0.6952
       snippet: text...

    Supports nested Chroma output: result["ids"][0], result["documents"][0], etc.
    """
    try:
        ids = result.get("ids", [[]])[0]
        docs = result.get("documents", [[]])[0]
        metas = result.get("metadatas", [[]])[0]
        dists = result.get("distances", [[]])[0]
    except Exception as e:
        print("Could not parse query result:", e)
        print("Raw result:", result)
        return

    for i, _id in enumerate(ids):
        meta = metas[i] if i < len(metas) else {}
        label = meta.get("label") if isinstance(meta, dict) else meta
        ticket_id = meta.get("ticket_id") if isinstance(meta, dict) else None
        dist = dists[i] if i < len(dists) else None
        snippet = docs[i] if i < len(docs) else ""

        if dist is not None:
            print(f"{i+1}. id={_id} ticket_id={ticket_id} label={label} dist={dist:.4f}")
        else:
            print(f"{i+1}. id={_id} ticket_id={ticket_id} label={label}")

        # Show first 250 chars
        short_snippet = snippet[:250] + ("…" if len(snippet) > 250 else "")
        print("   snippet:", short_snippet)


# ---------------------------
# Client factory wrapper
# ---------------------------
def _get_chroma_client(persist_directory: str = CHROMA_DB_DIR):
    persist_directory = os.path.abspath(persist_directory)
    print("RETRIEVAL: Using CHROMA_DB_DIR ->", persist_directory)
    return get_client(persist_directory)


# ---------------------------
# Main retrieval function
# ---------------------------
def retrieve(query_text: str, top_k: int = 5) -> List[Dict]:
    """
    Retrieve top_k similar tickets from the Chroma collection.
    Returns list of dicts sorted by increasing distance.
    """
    if not query_text or str(query_text).strip() == "":
        return []

    client = _get_chroma_client()
    try:
        collection = client.get_collection(name=_COLLECTION_NAME)
    except Exception as e:
        raise RuntimeError(
            f"Chroma collection '{_COLLECTION_NAME}' not found. Build the index first. (Underlying error: {e})"
        )

    q_emb = get_embedding(query_text)
    if not q_emb:
        return []

    # Perform vector query
    result = collection.query(
        query_embeddings=[q_emb],
        n_results=top_k,
        include=["documents", "metadatas", "distances"],  # working set
    )

    # ---------------------------
    # Debug: raw keys + pretty print
    # ---------------------------
    print("Query raw result keys:", list(result.keys()))
    print("Query raw result (first item):", result)

    print("\n=== PRETTY RESULTS ===")
    pretty_print_query_result(result)
    print("======================\n")

    # ---------------------------
    # Build Python-friendly return list
    # ---------------------------
    ids = result.get("ids", [[]])[0] if result.get("ids") else []
    docs = result.get("documents", [[]])[0] if result.get("documents") else []
    metas = result.get("metadatas", [[]])[0] if result.get("metadatas") else []
    dists = result.get("distances", [[]])[0] if result.get("distances") else []

    matches = []
    for idx, doc, meta, dist in zip(ids, docs, metas, dists):
        label = meta.get("label") if isinstance(meta, dict) else meta
        matches.append({
            "id": idx,
            "label": label,
            "document": doc,
            "distance": dist,
        })

    return matches


# ---------------------------
# Quick manual test
# ---------------------------
if __name__ == "__main__":
    q = "I cannot login after password reset"
    print("Query:", q)
    res = retrieve(q, top_k=5)
    for i, r in enumerate(res, 1):
        print(f"{i}. id={r['id']} label={r['label']} dist={r['distance']:.4f}")
        print("   snippet:", r["document"][:200])
