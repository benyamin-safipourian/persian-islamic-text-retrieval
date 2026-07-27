import sqlite3
from qdrant_client import QdrantClient

QDRANT_PATH = "data/qdrant_db"   
SQLITE_PATH = "data/docs.db"     
COLLECTION  = "corpus"          

qdrant = QdrantClient(path=QDRANT_PATH)
conn = sqlite3.connect(SQLITE_PATH)


points, _ = qdrant.scroll(
    collection_name=COLLECTION,
    limit=1,
    with_payload=True,
    with_vectors=False,
)

if not points:
    qdrant.close()
    conn.close()
    raise SystemExit

point = points[0]
chunk_id = point.payload["chunk_id"]

print("=== Qdrant ===")
print("point.id :", point.id)
print("payload  :", point.payload)

row = conn.execute(
    "SELECT chunk_id, full_text FROM docs WHERE chunk_id = ?",
    (chunk_id,),
).fetchone()

print("\n=== SQLite ===")
if row:
    print("chunk_id :", row[0])
    print("full_text:", row[1][:300], "...")
else:
    print("chunk id not foumd!")

qdrant.close()
conn.close()
