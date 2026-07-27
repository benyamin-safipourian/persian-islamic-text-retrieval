
import json
import sqlite3
from pathlib import Path
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from tqdm import tqdm
from .embedder import embed_passages

COLLECTION = "corpus"
DIM = 384



def iter_jsonl(path: Path):
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip(): yield json.loads(line)

def batched_records(record_iter, batch_size: int):
    batch = []
    for record in record_iter:
        batch.append(record)
        if len(batch) == batch_size:
            yield batch
            batch = []
    if batch: yield batch


# DocStore (SQLite)
def init_doc_store(db_path: Path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS docs (
            chunk_id TEXT PRIMARY KEY, 
            full_text TEXT
        )
    """)
    conn.commit()
    return conn

def make_snippet(text: str, max_chars: int = 200) -> str:
    text = " ".join(text.split())
    return text[:max_chars] + "..." if len(text) > max_chars else text

# Indexing 
def build_index(jsonl_path: Path, qdrant_path: str = "data/qdrant_db", db_path: str = "data/docs.db"):
    Path(qdrant_path).parent.mkdir(parents=True, exist_ok=True)
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    
    # Qdrant
    client = QdrantClient(path=qdrant_path)
    client.recreate_collection(
        COLLECTION,
        vectors_config=VectorParams(size=DIM, distance=Distance.COSINE)
    )

    # DocStore (SQLite)
    conn = init_doc_store(Path(db_path))
    cursor = conn.cursor()

    batch_size = 16
    point_id = 0

    # Streaming
    for batch in tqdm(batched_records(iter_jsonl(jsonl_path), batch_size), desc="Indexing"):
        full_texts = [(r["chunk_id"], r["text"]) for r in batch]
        cursor.executemany("INSERT OR REPLACE INTO docs VALUES (?, ?)", full_texts)
        
        # creating payload whithout chunk text
        payloads = []
        for r in batch:
            payload = {
                "chunk_id": r["chunk_id"],
                "author_id": r.get("author_id"),
                "author_name": r.get("author_name"),
                "book_id": r.get("book_id"),
                "book_title": r.get("book_title"),
                "version_id": r.get("version_id"),
                "source_path": r.get("source_path"),
                "chunk_index": r.get("chunk_index"),
                "language_hint": r.get("language_hint"),
                "related_works": r.get("related_works"),
                "snippet": make_snippet(r["text"])
            }
            payloads.append(payload)

        # Embedding و Upsert
        vectors = embed_passages([r["text"] for r in batch])
        client.upsert(
            COLLECTION,
            points=[
                PointStruct(id=point_id + j, vector=v, payload=p)
                for j, (v, p) in enumerate(zip(vectors, payloads))
            ]
        )

        point_id += len(batch)
    
    conn.commit()
    conn.close()
    print("Indexing completed successfully.")






































# import json
# from pathlib import Path
# from qdrant_client import QdrantClient
# from qdrant_client.models import Distance, VectorParams, PointStruct
# from tqdm import tqdm
# from .embedder import embed_passages

# COLLECTION = "corpus"
# DIM = 384


# # def build_index(jsonl_path: Path, qdrant_path: str = "data/qdrant"):
# #     records = [json.loads(l) for l in jsonl_path.read_text(encoding="utf-8").splitlines()]
# #     client = QdrantClient(path=qdrant_path)
# #     client.recreate_collection(COLLECTION, vectors_config=VectorParams(size=DIM, distance=Distance.COSINE))
# #     batch_size = 64
# #     for i in tqdm(range(0, len(records), batch_size)):
# #         batch = records[i:i+batch_size]
# #         vectors = embed_passages([r["text"] for r in batch])
# #         client.upsert(COLLECTION, points=[
# #             PointStruct(id=i+j, vector=v, payload=r)
# #             for j, (v, r) in enumerate(zip(vectors, batch))
# #         ])


# def iter_jsonl(path: Path):
#     with path.open("r", encoding="utf-8") as f:
#         for line in f:
#             line = line.strip()
#             if not line:
#                 continue
#             yield json.loads(line)


# def batched_records(record_iter, batch_size: int):
#     batch = []
#     for record in record_iter:
#         batch.append(record)
#         if len(batch) == batch_size:
#             yield batch
#             batch = []

#     if batch:
#         yield batch


# def build_index(jsonl_path: Path, qdrant_path: str = "data/qdrant"):
#     client = QdrantClient(path=qdrant_path)
#     client.recreate_collection(
#         COLLECTION,
#         vectors_config=VectorParams(size=DIM, distance=Distance.COSINE)
#     )

#     batch_size = 16
#     point_id = 0

#     record_iter = iter_jsonl(jsonl_path)

#     for batch in tqdm(batched_records(record_iter, batch_size), desc="Indexing"):
#         vectors = embed_passages([r["text"] for r in batch])

#         client.upsert(
#             COLLECTION,
#             points=[
#                 PointStruct(id=point_id + j, vector=v, payload=r)
#                 for j, (v, r) in enumerate(zip(vectors, batch))
#             ]
#         )

#         point_id += len(batch)
