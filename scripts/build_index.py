from pathlib import Path
from src.retrieval.indexer import build_index


build_index(Path("data/processed/chunk_records.jsonl"))

