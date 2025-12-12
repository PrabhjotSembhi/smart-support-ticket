# sanity_persist_using_factory.py
import os
from src.app.config import CHROMA_DB_DIR
from src.app.chroma_client import get_client

p = os.path.abspath(CHROMA_DB_DIR)
print("CHROMA_DB_DIR:", p)

client = get_client(p)
print("Client type:", type(client))

col_name = "quick_test_collection"
try:
    col = client.get_collection(name=col_name)
    print("Found existing collection", col_name)
except Exception:
    col = client.create_collection(name=col_name)
    print("Created collection", col_name)

# add a trivial doc with numeric embedding (avoid heavy model)
try:
    col.add(ids=["q1"], documents=["quick test doc"], embeddings=[[0.0]*384])
    print("Added one doc")
except Exception as e:
    print("Add failed ->", e)

# If client exposes persist (PersistentClient probably persists automatically),
# try to call persist only if available
if hasattr(client, "persist"):
    try:
        client.persist()
        print("client.persist() called")
    except Exception as e:
        print("client.persist() failed ->", e)

# list folder contents
if os.path.exists(p):
    print("Top-level files:", os.listdir(p)[:50])
else:
    print("CHROMA folder still missing")
