# src/app/chroma_client.py
import os
import chromadb

# Try to import the modern persistent client API
try:
    # chromadb.PersistentClient is the recommended local persistent client
    PersistentClient = getattr(chromadb, "PersistentClient", None)
except Exception:
    PersistentClient = None

# HttpClient and CloudClient for remote/server/cloud usage
HttpClient = getattr(chromadb, "HttpClient", None)
CloudClient = getattr(chromadb, "CloudClient", None)

def get_client(persist_directory: str | None = None):
    """
    Return a chromadb client configured for persistence where possible.
    - prefer chromadb.PersistentClient(path=...)
    - then HttpClient / CloudClient (if environment indicates)
    - fallback to chromadb.Client() (in-memory)
    """
    persist_directory = os.path.abspath(persist_directory or os.getenv("CHROMA_DB_DIR", "./db/chroma"))
    print("chroma_client.get_client -> persist_directory:", persist_directory)

    # 1) Try PersistentClient(path=...)
    if PersistentClient is not None:
        try:
            client = PersistentClient(path=persist_directory)
            print("chroma_client: using PersistentClient(path=...) for persistence")
            return client
        except Exception as e:
            print("chroma_client: PersistentClient(path=...) failed ->", type(e).__name__, str(e)[:300])

    # 2) Try HttpClient (local server) if environment suggests a host
    CHROMA_HOST = os.getenv("CHROMA_HOST")
    CHROMA_PORT = os.getenv("CHROMA_PORT")
    if HttpClient is not None and CHROMA_HOST:
        try:
            client = HttpClient(host=CHROMA_HOST, port=int(CHROMA_PORT or 8000))
            print("chroma_client: using HttpClient(host,port)")
            return client
        except Exception as e:
            print("chroma_client: HttpClient failed ->", type(e).__name__, str(e)[:300])

    # 3) Try CloudClient if API key present (chroma cloud)
    if CloudClient is not None and os.getenv("CHROMA_API_KEY"):
        try:
            client = CloudClient()
            print("chroma_client: using CloudClient()")
            return client
        except Exception as e:
            print("chroma_client: CloudClient() failed ->", type(e).__name__, str(e)[:300])

    # 4) Last resort: default in-memory Client (no persistence)
    try:
        client = chromadb.Client()
        print("chroma_client: falling back to chromadb.Client() (in-memory, NO PERSISTENCE)")
        return client
    except Exception as e:
        raise RuntimeError("Failed to construct any chromadb client: " + str(e))
