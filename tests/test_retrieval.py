# tests/test_retrieval.py
from src.app.retrieval import retrieve

def test_basic_retrieval():
    # This test assumes you've already built the index and it contains data.
    res = retrieve("payment failed", top_k=3)
    assert isinstance(res, list)
    assert len(res) <= 3
