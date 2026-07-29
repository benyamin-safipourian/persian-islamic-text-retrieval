from pathlib import Path
from src.retrieval.indexer import build_index


build_index(Path("data/processed/chunk_records.jsonl"))

# $env:PYTHONPATH = Get-Location
# python .\scripts\build_index.py