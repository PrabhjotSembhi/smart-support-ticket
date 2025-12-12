# src/app/indexer.py
"""
Index builder:
- Loads processed CSV with cleaned ticket text
- Creates/opens a Chroma collection
- Embeds documents in batches and upserts them into the collection
- Uses a resilient chromadb client factory to support multiple chromadb versions
"""

import os
from typing import List
import pandas as pd
import chromadb
from src.app.chroma_client import get_client


# optional imports for compatibility with different chromadb releases
try:
    from chromadb.config import Settings
except Exception:
    Settings = None

try:
    from chromadb.api import PersistentClient as _PersistentClientAPI
except Exception:
    _PersistentClientAPI = None

try:
    PersistentClient = chromadb.PersistentClient  # some versions expose this
except Exception:
    PersistentClient = None

from src.app.config import CHROMA_DB_DIR
from src.app.embeddings import batch_get_embeddings

# Collection name
_COLLECTION_NAME = "tickets"

# CSV path (processed data)
_PROCESSED_CSV = os.path.join("data", "processed", "processed_tickets.csv")


def _get_chroma_client(persist_directory: str = CHROMA_DB_DIR):
    """
    Return a chromadb client. This tries multiple constructor variants because
    different chromadb versions expose different APIs.
    """
    # 1) try chromadb.Client(path=...)
    try:
        return chromadb.Client(path=persist_directory)
    except TypeError:
        pass
    except Exception:
        pass

    # 2) try chromadb.Client(persist_directory=...)
    try:
        return chromadb.Client(persist_directory=persist_directory)
    except TypeError:
        pass
    except Exception:
        pass

    # 3) try chromadb.Client(Settings(...)) (older persisted config)
    if Settings is not None:
        try:
            settings = Settings(persist_directory=persist_directory)
            return chromadb.Client(settings)
        except TypeError:
            pass
        except Exception:
            pass

        # older pattern with explicit implementation name (some older examples)
        try:
            settings = Settings(chroma_db_impl="duckdb+parquet", persist_directory=persist_directory)
            return chromadb.Client(settings)
        except Exception:
            pass

    # 4) try PersistentClient variants if available
    if _PersistentClientAPI is not None:
        try:
            return _PersistentClientAPI(path=persist_directory)
        except Exception:
            try:
                return _PersistentClientAPI(persist_directory=persist_directory)
            except Exception:
                pass

    if PersistentClient is not None:
        try:
            return PersistentClient(path=persist_directory)
        except Exception:
            try:
                return PersistentClient(persist_directory=persist_directory)
            except Exception:
                pass

    # 5) last-ditch: try plain chromadb.Client() then configure with environment var (non-persistent)
    try:
        print("Warning: falling back to default chromadb.Client() without persistence path.")
        return chromadb.Client()
    except Exception as exc:
        raise RuntimeError(
            "Failed to construct a chromadb client with multiple attempted constructors. "
            "Please paste the full traceback and your chromadb.__version__ so I can provide a precise fix.\n"
            f"Last error: {exc}"
        )


def build_index(
    csv_path: str = _PROCESSED_CSV,
    collection_name: str = _COLLECTION_NAME,
    persist: bool = True,
    batch_size: int = 256,
):
    """
    Build or update the Chroma index from the processed CSV.
    - csv_path: file with columns like ['ticket_id','subject','body','label','cleaned']
    - will create collection_name and persist to CHROMA_DB_DIR
    """
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Processed CSV not found: {csv_path}")

    print("Loading CSV:", csv_path)
    df = pd.read_csv(csv_path, dtype=str).fillna("")

    # Ensure 'cleaned' column exists; if not, combine subject+body
    if "cleaned" not in df.columns:
        print("Warning: 'cleaned' column missing. Combining subject and body.")
        df["cleaned"] = (df.get("subject", "") + " . " + df.get("body", "")).astype(str)

    # Robust ID detection: accept many column name variants (case/space tolerant)
    lower_cols = {c.lower(): c for c in df.columns}
    possible_id_lower = ["ticket_id", "ticket id", "ticketid", "id"]
    id_col = None
    for cand in possible_id_lower:
        if cand in lower_cols:
            id_col = lower_cols[cand]
            break

    if id_col is None:
        print("No ID column found. Creating synthetic 'ticket_id' from dataframe index.")
        df = df.reset_index(drop=True)
        df["ticket_id"] = df.index.astype(str)
        id_col = "ticket_id"

    # Ensure label column exists
    if "label" not in df.columns:
        df["label"] = [""] * len(df)

    texts = df["cleaned"].astype(str).tolist()
    ids = df[id_col].astype(str).tolist()
    labels = df["label"].astype(str).tolist()

    #client = _get_chroma_client()
    client = get_client(CHROMA_DB_DIR)

    # Create or get collection
    try:
        collection = client.get_collection(name=collection_name)
        print(f"Using existing collection '{collection_name}'.")
    except Exception:
        collection = client.create_collection(name=collection_name)
        print(f"Created new collection '{collection_name}'.")

    total = len(texts)
    print(f"Total documents to index: {total}")

    # Upsert in batches
    for i in range(0, total, batch_size):
        batch_texts = texts[i : i + batch_size]
        batch_ids = ids[i : i + batch_size]
        batch_labels = labels[i : i + batch_size]
        print(f"Embedding batch {i}..{i + len(batch_texts)} (size={len(batch_texts)})")

        # compute embeddings for the batch (batch_get_embeddings handles inner batching)
        embeddings = batch_get_embeddings(batch_texts, batch_size=64)

        # Prepare metadata
        metadatas = [{"ticket_id": tid, "label": label} for tid, label in zip(batch_ids, batch_labels)]

        # Add / upsert into collection
        collection.add(
            ids=batch_ids,
            documents=batch_texts,
            metadatas=metadatas,
            embeddings=embeddings,
        )

    # New chromadb persists automatically when using path=..., so no explicit persist() call
    if persist:
        print("Index built and stored at:", CHROMA_DB_DIR)
        try:
            if hasattr(client, "persist"):
                client.persist()
                print("client.persist() called to flush to disk.")
        except Exception as e:
            print("client.persist() failed ->", type(e).__name__, str(e)[:300])


    print("Indexing completed.")


if __name__ == "__main__":
    build_index()
