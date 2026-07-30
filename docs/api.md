# API Documentation

Base URL: `http://127.0.0.1:8000`
Interactive schema: `/docs` (Swagger UI) · `/openapi.json`

Start the service:

uvicorn src.api.main:app --host 127.0.0.1 --port 8000

All request and response bodies are JSON. No authentication is implemented; the service is
intended for local use only.

---

## `GET /health`

Liveness plus reranker status. Useful for confirming that the models finished loading and that the
cross-encoder is actually available (a failed load is non-fatal at startup).

**Response `200`**

json
{
  "status": "ok",
  "collection": "corpus",
  "reranker_available": true
}

| Field | Type | Description |
|---|---|---|
| `status` | string | `"ok"` when the retriever is initialized |
| `collection` | string | Qdrant collection being served |
| `reranker_available` | bool | whether the cross-encoder loaded successfully |

**`503`** — retriever not initialized (`{"detail": "Retriever is not initialized"}`).

bash
curl http://127.0.0.1:8000/health

---

## `POST /search`

Two-stage retrieval: dense search for `initial_k` candidates, then cross-encoder reranking down to
`top_k`.

**Request body**

| Field | Type | Required | Default | Constraints |
|---|---|---|---|---|
| `query` | string | yes | — | min length 1 |
| `top_k` | int | no | 5 | 1–20 |
| `initial_k` | int | no | 20 | 1–100 |

`initial_k` should be comfortably larger than `top_k`; it controls the recall/latency trade-off.

```
curl -X POST http://127.0.0.1:8000/search \
  -H "Content-Type: application/json" \
  -d '{
"query": "ای پریشان کرده عمدا زلف عنبربیز را",
"top_k": 3,
"initial_k": 30
}'

**Response `200`**

json
{
  "query": "ای پریشان کرده عمدا زلف عنبربیز را",
  "count": 1,
  "results": [
{
"text_uid": "0672JalalDinRumi.Diwan.Shamela0023734-ara1:Diwan:12",
"chunk_id": "0672JalalDinRumi.Diwan.Shamela0023734-ara1_12",
"author_id": "0672JalalDinRumi",
"author_name": "JalalDinRumi",
"book_id": "0672JalalDinRumi.Diwan",
"book_title": "ديوان شمس",
"version_id": "0672JalalDinRumi.Diwan.Shamela0023734-ara1",
"source_path": "data/raw/PER0675AH/data/0672JalalDinRumi/...",
"chunk_index": 12,
"language_hint": "per",
"related_works": null,
"snippet": "### || ای پریشان کرده عمدا زلف عنبربیز را ...",
"dense_score": 0.9124,
"rerank_score": 8.7431
}
  ]
}
```

| Field | Type | Description |
|---|---|---|
| `query` | string | the query as received (echoed unmodified) |
| `count` | int | number of items in `results` |
| `results[]` | array | ordered by `rerank_score`, descending |

Per result:

| Field | Type | Description |
|---|---|---|
| `text_uid` | string | unique chunk id, `<version_id>:<strategy>:<index>`; join key to the document store |
| `chunk_id` | string | human-readable id; for prose it embeds the source page tag |
| `author_id` / `author_name` | string \| null | OpenITI author id (death year + name) and stripped name |
| `book_id` / `book_title` | string \| null | work id and title from the YAML metadata |
| `version_id` | string \| null | specific text version/edition |
| `source_path` | string \| null | path of the source file |
| `chunk_index` | int \| null | position of the chunk within its version |
| `language_hint` | string \| null | language from the metadata, when present |
| `related_works` | string \| null | reserved; currently always `null` |
| `snippet` | string \| null | first ~200 characters, whitespace-collapsed, for display |
| `dense_score` | float | cosine similarity from the bi-encoder, roughly 0–1 |
| `rerank_score` | float \| null | raw cross-encoder logit; unbounded, higher is better. Compare only within one response |

Full chunk text is deliberately **not** returned — the payload stays small and clients fetch the
snippet for display. Use `text_uid` against `data/docs.db` (`SELECT full_text FROM docs WHERE
text_uid = ?`) if you need the complete passage.


**Errors**

| Status | Cause |
|---|---|
| `422` | validation failure (empty `query`, `top_k` out of range, malformed JSON) |
| `500` | retrieval or reranking failure — most commonly the cross-encoder was not available; check `/health` |
| `503` | retriever not initialized |

An empty candidate set is not an error: the response is `200` with `count: 0` and an empty
`results` array.

**Notes**

- Queries are normalized server-side (alef/alef-maksura unification plus `hazm` normalization)
  with exactly the same function used at index time, so clients should send raw text.
- Latency is dominated by the reranker and scales with `initial_k`. The first request after startup
  is slower while the models warm up; clients should allow a generous timeout (the Gradio UI uses
  120 s).
