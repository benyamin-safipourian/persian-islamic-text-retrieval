# Engineering Decisions

## 1. Overall architecture

The system is an offline indexing pipeline plus an online two-stage retrieval service.

**Offline.** `OpenITIParser` walks `data/raw/PER0675AH/data`, pairs each text body with its
OpenITI YAML metadata, strips the mARkdown header and structural noise, splits the text into
chunks using a strategy chosen per genre, normalizes each chunk, and writes one JSON object per
chunk to `data/processed/chunk_records.jsonl`. `indexer.build_index` then streams that file in
batches of 16, embeds each batch, and performs a dual write: full chunk text into SQLite, vector
plus metadata plus a 200-character snippet into Qdrant.

**Online.** `Retriever` normalizes the query with the same function used at index time, embeds it,
runs a dense search for `initial_k` candidates, hydrates each candidate with its full text from
SQLite, and passes the `(query, full_text)` pairs to a cross-encoder that returns the final
`top_k`. FastAPI wraps this in `/search` and `/health`; a single `Retriever` is created in the
`lifespan` hook so model loading happens once per process. Gradio is a thin HTTP client on top of
the same API, which keeps the UI replaceable.

The separation of `parser → indexer → retriever → api` is deliberate: each stage has one
input contract and one output contract, so a chunking change does not touch retrieval and a model
swap does not touch parsing.

## 2. Major technical decisions

**Multilingual bi-encoder:** `intfloat/multilingual-e5-small`**.** The corpus is Persian with heavy
Arabic content, and queries are Persian. The E5 family is trained with the explicit
`query:`/`passage:` asymmetry, which fits a retrieval task better than a symmetric similarity
model. I chose the `small` variant (384-d) because indexing runs on CPU and the corpus is
mid-sized; vector storage and query latency both scale with dimension, and the accuracy gap to
`base` was not worth the ~3× cost at this stage. Embeddings are L2-normalized and the collection
uses cosine distance, so scores are directly comparable.

**Two-stage retrieval instead of dense-only.** Dense recall over poetic text is noisy: verses
share vocabulary and imagery, so the top dense hit is often thematically close but not the
requested passage. A cross-encoder scores the query against the full chunk text jointly and fixes
most of that ordering problem. The cost is one extra model and `initial_k` forward passes per
request, which is acceptable for a research/demo workload.

**Qdrant in embedded mode.** No Docker dependency, no separate process to manage, and the
on-disk layout is a plain directory that can be inspected or deleted. The trade-off is the
exclusive file lock, which makes concurrent readers impossible. The client API is identical to
server mode, so switching to a hosted Qdrant is a one-line change.

**SQLite as document store, Qdrant for vectors + snippet only.** See challenge 2 below.

**Metadata denormalized into the payload.** `author_id`, `book_id`, `version_id`,
`chunk_index`, `language_hint`, and `source_path` all live in the Qdrant payload rather than being
joined from SQLite. This keeps result rendering to a single round-trip and, more importantly,
leaves room for server-side filtering (by author or work) without schema changes.

**Genre-aware chunking rather than a single fixed window.** A ghazal collection, a masnavi, and a
prose treatise have completely different retrieval units:


| Strategy   | Unit                                                  | Rationale                                                           |
| ---------- | ----------------------------------------------------- | ------------------------------------------------------------------- |
| `Diwan`    | genre block (`###                                     |                                                                     |
| `Mathnawi` | 15 numbered verse lines, 3 lines overlap              | narrative is continuous; overlap avoids cutting an argument in half |
| prose      | 3 pages, 1 page overlap, pages under 50 chars dropped | `PageV…P…` tags are the only reliable structural boundary           |


A uniform character window would have split ghazals mid-couplet and destroyed the page-level
citation that makes results traceable back to the source.

**Traceable identifiers.** `text_uid = <version_id>:<strategy>:<index>` and, for prose,
`chunk_id` embeds the page tag. Any result can be traced to a physical page of a specific
manuscript version, which matters for a corpus where multiple versions of the same work exist.

## 3. Data preprocessing

OpenITI mARkdown carries a metadata header, page tags, line-continuation markers, section markers,
and OCR noise. The pipeline is:

1. **Header removal** — everything up to and including `#META#Header#End#`.
2. **Structural cleaning**, different for poetry and prose. Poetry only joins `~~` continuations
  when the next character is in the Arabic/Persian block, because in verse a `~~` at the start of
   a line is a genuine line break, not a wrap. Prose joins all `~~` continuations. Both strip `~~`
   from `PageV…` tags so the page tags survive as chunk boundaries, and both drop `ms\d+` OCR
   markers.
3. **Chunking** using the genre strategy.
4. **Normalization per chunk** — `camel-tools` alef and alef-maksura normalization (Arabic
  orthographic variants), then `hazm.Normalizer` for Persian spacing, ZWNJ, and character
   unification. The identical function is applied to incoming queries.

Metadata is layered author → book → version, with later levels overriding earlier ones, and
OpenITI placeholder values (`NODATA`, `fulān`, `permalink`, `src@`, bare punctuation, …) are
filtered out so they never reach the payload as fake titles.

## 4. Challenges encountered

**Normalization before chunking corrupted the structural markers.** My first pipeline was
clean → normalize → chunk. The normalizer rewrites spacing and characters around `PageV…P…` tags
and `###` markers, so the regexes that split on those markers stopped matching and prose chunks
came out misaligned. Reordering to clean → chunk → normalize-each-chunk fixed it: splitting
happens while the raw structure is intact, and normalization only touches the text that will
actually be embedded.

**Writing full chunk text into the Qdrant payload made indexing slow and the store heavy.** Prose
chunks are several pages long; carrying them in the payload inflated write time and the on-disk
collection for data that is never used for filtering. I split storage by access pattern: Qdrant
holds the vector, the metadata, and a 200-character snippet for display; SQLite holds the full
text keyed by `text_uid`, fetched only for the `initial_k` candidates that reach the reranker.
Indexing got noticeably faster and the payload became small enough to keep entirely in memory.

**Prose chunks were too large for the encoder's context.** Three pages per chunk regularly exceeds
the bi-encoder's maximum sequence length, so the tail of each chunk is silently truncated and
contributes nothing to the vector. This showed up as weak semantic similarity: relevant chunks
scored low because the matching sentence sat in the discarded part. It is mitigated by the
overlap and by the reranker, but not solved — smaller chunks are the real fix.

**The first cross-encoder was English-only.** `cross-encoder/ms-marco-MiniLM-L-6-v2` produced
essentially arbitrary orderings for Persian/Arabic `(query, passage)` pairs; it frequently ranked
irrelevant chunks above obvious matches, because its vocabulary and training data do not cover the
script. Switching to `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`, trained on the multilingual
mMARCO translations, made the reranking stage actually useful.

**Query/index normalization mismatch.** Raw user queries use different alef and ya variants and
different spacing from the normalized index, which quietly degrades matching. Routing the query
through the same `normalize_text` closed that gap. The side effect is that `Retriever` instantiates
an `OpenITIParser` purely to reuse one method — a code smell worth extracting into a shared
`normalization` module.

## 5. Trade-offs

- `e5-small` **over** `e5-base`**/**`large` — faster CPU indexing and smaller vectors, at some
retrieval quality.
- **Two-stage retrieval** — better precision, higher per-query latency. `initial_k` is the exposed
knob (default 20 in the API, 30 in the retriever) for trading latency against recall.
- **Embedded Qdrant** — zero-ops setup, no concurrent access.
- **Split storage (Qdrant + SQLite)** — cheap payloads and fast indexing, at the cost of a second
store and a join per candidate.
- **Dense-only retrieval** — simple pipeline, but no lexical guarantee for rare tokens.
- **Genre-specific rules keyed to filenames** — high fidelity on the works I handled, but new works
must be registered manually; `get_strategy` raises rather than falling back, which is a
deliberate fail-loud choice so silent mis-chunking cannot happen.
- **Overlapping chunks** — better boundary recall, ~20–30% more vectors and some duplicate hits in
the result list.



## 6. What I would improve with more time

1. **Hybrid retrieval.** Add BM25 (or Qdrant sparse vectors) and fuse with RRF. Classical Persian
  search is very sensitive to exact rare forms, which dense vectors handle poorly.
2. **Right-size the chunks.** Target the encoder's context window, measured in tokens rather than
  pages, with a sliding window and a stored parent-document pointer so the reranker and the UI
   can still show wider context.
3. **Graceful reranker fallback.** Honour `is_available` inside `rerank()` and return dense
  ordering instead of failing, so `/health` and `/search` agree.
4. **Fine-tune both models.** Even a few thousand weakly-supervised pairs mined from the corpus
  (verse ↔ commentary, title ↔ body) would help more than any model swap, since the current models
   have seen almost no classical Persian.
5. **An evaluation harness.** A small labelled query set with Recall@k, MRR, and nDCG, wired into
  the empty `tests/` directory, so chunking and model changes stop being judged by eyeballing
   three results.
6. **Productionize.** Qdrant server in Docker, API keys and rate limiting on `/search`,
  `chunk_records.jsonl` path as a CLI argument, structured logging with per-stage latency, and
   incremental upserts instead of `recreate_collection`.
7. **Fill the metadata gaps** — populate `related_works`, and expose author/work filters as
  `/search` parameters backed by Qdrant payload filters.

`