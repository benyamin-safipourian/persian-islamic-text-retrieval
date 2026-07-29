import sqlite3
from qdrant_client import QdrantClient

qdrant_db_path = r"data/qdrant_db"
sqlite_db_path = r"data/docs.db"  
COLLECTION  = "corpus"          

qdrant = QdrantClient(path=qdrant_db_path)
conn = sqlite3.connect(sqlite_db_path)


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
text_uid = point.payload["text_uid"]

print("=== Qdrant ===")
print("point.id :", point.id)
print("payload  :", point.payload)

row = conn.execute(
    "SELECT text_uid, full_text FROM docs WHERE text_uid = ?",
    (text_uid,),
).fetchone()

print("\n=== SQLite ===")
if row:
    print("text_uid :", row[0])
    print("full_text:", row[1][:300], "...")
else:
    print("chunk id not foumd!")

qdrant.close()
conn.close()
