# scripts/verify_index.py
from qdrant_client import QdrantClient
import sqlite3

print("=== شروع verify ===")

try:
    qdrant = QdrantClient(path="data/qdrant_db")
    print("Qdrant client ساخته شد")
    print("Collections:", [c.name for c in qdrant.get_collections().collections])
    info = qdrant.get_collection("corpus")
    print(f"Qdrant points: {info.points_count}")
except Exception as e:
    print(f"خطای Qdrant: {type(e).__name__}: {e}")

try:
    conn = sqlite3.connect("data/docs.db")
    count = conn.execute("SELECT COUNT(*) FROM docs").fetchone()[0]
    print(f"SQLite rows: {count}")
    conn.close()
except Exception as e:
    print(f"خطای SQLite: {type(e).__name__}: {e}")

print("=== پایان verify ===")
qdrant.close()  