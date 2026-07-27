import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from src.retrieval.retriever import Retriever


qdrant_db_path = r"data/qdrant_db"
sqlite_db_path = r"data/docs.db"

retriever = Retriever(qdrant_path=qdrant_db_path , db_path=sqlite_db_path)


query = "جستجو درباره یک متن مذهبی یا ادبی" 
results = retriever.search(query, top_k=3)


for i, res in enumerate(results):
    print(f"--- chunk : {i+1} ---")
    print(f"Score: {res['score']}")
    print(f"Chunk ID: {res['chunk_id']}")
    print(f"Snippet: {res['snippet']}")
    print(f"Full text length: {len(res['full_text'])}")
    print("-" * 30)

collections = retriever.client.get_collections()
print("Available collections:", [c.name for c in collections.collections])

retriever.close()



