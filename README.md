# Ticket Classifier (RAG + LLM)

## Overview
AI-powered customer support ticket classifier using RAG + LLM.

## Features
- Embeddings (sentence-transformers)
- Vector DB (Chroma)
- Retrieval pipeline
- LLM classification
- FastAPI endpoint
- Evaluation metrics

## Setup
```bash
uv venv
source .venv/bin/activate
uv sync
uv run src/app/embeddings.py
uv run uvicorn src.app.api:app --reload
