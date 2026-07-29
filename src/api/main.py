from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from src.api.schemas_api import HealthResponse, SearchRequest, SearchResponse
from src.retrieval.retriever import Retriever, COLLECTION

# Keep a single Retriever instance alive for the whole app lifecycle.
retriever: Retriever | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create shared resources at startup and release them on shutdown."""
    global retriever

    # Load the retriever once so every request can reuse it.
    retriever = Retriever()
    yield

    # Close open connections cleanly when the app stops.
    if retriever is not None:
        retriever.close()


app = FastAPI(
    title="Persian-Islamic Retrieval API",
    version="0.1.0",
    description="REST API for semantic retrieval over the OpenITI/KITAB corpus.",
    lifespan=lifespan,
)


@app.get("/health", response_model=HealthResponse)
async def health():
    """Report whether the service is up and the reranker is available."""
    if retriever is None:
        raise HTTPException(status_code=503, detail="Retriever is not initialized")

    return HealthResponse(
        status="ok",
        collection=COLLECTION,
        reranker_available=retriever.reranker.is_available,
    )


@app.post("/search", response_model=SearchResponse)
async def search(request: SearchRequest):
    """Run retrieval and return a compact, API-friendly result set."""
    if retriever is None:
        raise HTTPException(status_code=503, detail="Retriever is not initialized")

    results = retriever.search(
        query=request.query,
        top_k=request.top_k,
        initial_k=request.initial_k,
    )

    # Expose only the fields the API contract cares about.
    api_results = [
        {
            "text_uid": item.get("text_uid"),
            "chunk_id": item.get("chunk_id"),
            "author_id": item.get("author_id"),
            "author_name": item.get("author_name"),
            "book_id": item.get("book_id"),
            "book_title": item.get("book_title"),
            "version_id": item.get("version_id"),
            "source_path": item.get("source_path"),
            "chunk_index": item.get("chunk_index"),
            "language_hint": item.get("language_hint"),
            "related_works": item.get("related_works"),
            "snippet": item.get("snippet"),
            "dense_score": item.get("dense_score", 0.0),
            "rerank_score": item.get("rerank_score"),
        }
        for item in results
    ]

    return SearchResponse(
        query=request.query,
        count=len(api_results),
        results=api_results,
    )
