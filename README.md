# Persian-Islamic Text Retrieval

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![API](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white) ![Vector_DB](https://img.shields.io/badge/Vector_DB-Qdrant-DC244C) ![License](https://img.shields.io/badge/License-MIT-green)

A semantic retrieval system for Persian/Islamic texts (OpenITI-style corpus).  
It uses a two-stage pipeline:

1. **Dense retrieval** with multilingual E5 embeddings + Qdrant
2. **Optional reranking** with a CrossEncoder

Full chunk text is stored in SQLite, while vector search metadata/snippets are stored in Qdrant.

---

## Architecture

![Architecture: ingest, index and ask](architecture.svg)

## 1) Project Overview

This project provides:

- Text parsing + normalization + chunking for OpenITI-like files
- Vector indexing into **Qdrant**
- Full-text storage in **SQLite**
- Retrieval API with **FastAPI**
- Optional UI with **Gradio**

Main components:

- `src/data_processing/`: parser and chunk record schema
- `src/retrieval/`: embedder, indexer, retriever, reranker
- `src/api/`: FastAPI app and API schemas
- `scripts/`: index build + index verification scripts

---

## 2) Installation & Dependencies

### Requirements
- Python `>=3.12`
- `uv` (recommended) or `pip`

### Install
```
uv sync
```

(If needed: `uv venv` then `uv sync`)

Main dependencies:
- fastapi, uvicorn
- qdrant-client
- sentence-transformers
- hazm, camel-tools
- gradio, requests
- pyyaml, tqdm

---

## 3) Dataset (How to obtain)

This project expects an OpenITI-style dataset structure under:

`data/raw/PER0675AH/data/...`

You should place text files and related `.yml` metadata files in that folder hierarchy before parsing/indexing.

---

## 4) Build the Index

### Step A: Parse raw data into chunk records
```bash
python src/data_processing/testparser.py
```
Output:
- `data/processed/chunk_records.jsonl`

### Step B: Build vector + document index
```bash
python scripts/build_index.py
```
Outputs:
- Qdrant local DB: `data/qdrant_db/`
- SQLite doc store: `data/docs.db`

### Optional: Verify index
```bash
python scripts/verify_index.py
```

---

## 5) Start the API

```bash
uvicorn src.api.main:app --reload --host 127.0.0.1 --port 8000
```

Health check:
- `GET /health`

Search endpoint:
- `POST /search`

---

## 6) Example API Requests

### Health
```bash
curl http://127.0.0.1:8000/health
```

### Search
```bash
curl -X POST http://127.0.0.1:8000/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "ای پریشان کرده عمدا زلف عنبربیز را",
    "top_k": 3,
    "initial_k": 30
  }'
```

Example response fields:
- `text_uid`, `chunk_id`
- `author_name`, `book_title`
- `snippet`
- `dense_score`, `rerank_score`

---

## 7) Assumptions & Known Limitations

- Work-type routing is currently rule-based (`Diwan`, `Mathnawi`, selected prose works).
- Unknown work names raise an error in parser strategy selection.
- Reranker is optional; if model loading fails, system falls back to dense retrieval only.
- Local Qdrant mode is used (filesystem path), not remote Qdrant server.
- Snippet length is fixed/truncated; full text is stored only in SQLite.
- Current setup is optimized for the current corpus layout and may need adaptation for other OpenITI variants.


---
