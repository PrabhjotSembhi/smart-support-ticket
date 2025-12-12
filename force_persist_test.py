# force_persist_test.py
import os
from src.app.config import CHROMA_DB_DIR
import chromadb

# chromadb.Settings is present in chromadb 1.3.x
try:
    from chromadb.config import Settings
except Exception:
    Settings = None

p = os.path.abspath(CHROMA_DB_DIR)
print("CHROMA_DB_DIR:", p)
print("chromadb.__version__:", getattr(chromadb, "__version__", "<unknown>"))

# Try to create Settings forcing duckdb+parquet (best for 1.3.x)
settings = None
if Settings is not None:
    try:
        settings = Settings(persist_directory=p, chroma_db_impl="duckdb+parquet")
        print("Created Settings(chroma_db_impl='duckdb+parquet')")
    except Exception as e:
        print("Settings(duckdb+parquet) failed ->", type(e).__name__, str(e)[:300])
        try:
            settings = Settings(persist_directory=p)
            print("Created Settings(persist_directory)")
        except Exception as e2:
            print("Settings(persist_directory) failed ->", type(e2).__name__, str(e2)[:300])

# Build client (prefer Settings-based if available)
if settings is not None:
    try:
        client = chromadb.Client(settings)
        print("Client constructed with Settings()")
    except Exception as e:
        print("chromadb.Client(Settings) failed ->", type(e).__name__, str(e)[:300])
        client = None
else:
    client = None

# fallback constructors
if client is None:
    try:
        client = chromadb.Client(path=p)
        print("Client constructed with path=")
    except Exception as e:
        print("Client(path=) failed ->", type(e).__name__, str(e)[:300])
        try:
            client = chromadb.Client(persist_directory=p)
            print("Client constructed with persist_directory=")
        except Exception as e2:
            print("Client(persist_directory=) failed ->", type(e2).__name__, str(e2)[:300])
            try:
                client = chromadb.Client()
                print("Client constructed with default chromadb.Client() (likely in-memory)")
            except Exception as e3:
                print("All client constructors failed ->", type(e3).__name__, str(e3)[:300])
                raise

print("Client type:", type(client))

# Ensure folder exists (safe)
os.makedirs(p, exist_ok=True)

# Create or get a collection and add one document
col_name = "test_persist_collection"
try:
    col = client.get_collection(name=col_name)
    print("Found existing collection", col_name)
except Exception:
    col = client.create_collection(name=col_name)
    print("Created collection", col_name)

doc_id = "persist-test-1"
doc_text = "This is a persistence test document."

# Try to use project's embedding if available; else use a simple fixed-length vector
emb = None
try:
    from src.app.embeddings import get_embedding
    emb = get_embedding(doc_text)
    print("Used real embedding")
except Exception as e:
    print("Could not use get_embedding(), falling back to synthetic embedding ->", type(e).__name__, str(e)[:200])
    # choose a length reasonable for many sentence-transformers (384/768). Use 384 if unknown.
    emb = [0.0] * 384

# Add/upsert document
try:
    col.add(ids=[doc_id], documents=[doc_text], embeddings=[emb])
    print("Added document via col.add()")
except Exception as e:
    print("col.add() failed ->", type(e).__name__, str(e)[:300])
    try:
        col.upsert(ids=[doc_id], documents=[doc_text], embeddings=[emb])
        print("Upserted document via col.upsert()")
    except Exception as e2:
        print("col.upsert() failed ->", type(e2).__name__, str(e2)[:300])
        raise

# Force persist (some clients support client.persist())
try:
    client.persist()
    print("client.persist() called")
except Exception as e:
    print("client.persist() not available or failed ->", type(e).__name__, str(e)[:300])

# List collections and top-level files in folder
try:
    cols = client.list_collections()
    print("Collections now:", [getattr(c, "name", None) for c in cols])
except Exception as e:
    print("client.list_collections() failed ->", type(e).__name__, str(e)[:300])

if os.path.exists(p):
    print("Top-level files in CHROMA dir:", os.listdir(p)[:200])
else:
    print("CHROMA folder does not exist on disk")
