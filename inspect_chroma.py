# inspect_chroma.py - generated (UTF-8)
import os, sys
from src.app.config import CHROMA_DB_DIR
import chromadb
print("Python:", sys.executable)
print("CWD:", os.getcwd())
print("CHROMA_DB_DIR:", os.path.abspath(CHROMA_DB_DIR))
print("chromadb.__version__:", getattr(chromadb, "__version__", "<unknown>"))
tried = []
def try_client_ctor():
    p = os.path.abspath(CHROMA_DB_DIR)
    # 1) Client(path=)
    try:
        c = chromadb.Client(path=p)
        print("Constructor: chromadb.Client(path=...) succeeded")
        return c
    except Exception as e:
        tried.append(("Client(path)", e))
    # 2) Client(persist_directory=)
    try:
        c = chromadb.Client(persist_directory=p)
        print("Constructor: chromadb.Client(persist_directory=...) succeeded")
        return c
    except Exception as e:
        tried.append(("Client(persist_directory)", e))
    # 3) Client(Settings(...))
    try:
        from chromadb.config import Settings
        try:
            s = Settings(persist_directory=p)
            c = chromadb.Client(s)
            print("Constructor: chromadb.Client(Settings(...)) succeeded")
            return c
        except Exception as e:
            tried.append(("Client(Settings)", e))
    except Exception as e:
        tried.append(("Settings import", e))
    # 4) fallback Client()
    try:
        c = chromadb.Client()
        print("Constructor: chromadb.Client() succeeded (likely in-memory)")
        return c
    except Exception as e:
        tried.append(("Client()", e))
    print("All constructors failed. details:")
    for name, ex in tried:
        print(" -", name, "->", type(ex).__name__, str(ex)[:300])
    raise SystemExit(1)

client = try_client_ctor()
try:
    cols = client.list_collections()
    print("Collections:", [getattr(c, 'name', None) for c in cols])
except Exception as e:
    print("list_collections failed ->", e)

if os.path.exists(CHROMA_DB_DIR):
    print("CHROMA folder top-level ->", os.listdir(CHROMA_DB_DIR)[:200])
else:
    print("CHROMA folder not found on disk.")
