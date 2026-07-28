import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from src.retrieval.retriever import Retriever


qdrant_db_path = r"data/qdrant_db"
sqlite_db_path = r"data/docs.db"

retriever = Retriever(qdrant_path=qdrant_db_path , db_path=sqlite_db_path)


query = " دل سیر نشد از کم و از بیش تو را ٪~٪ با‌ان که منازل است در پیش تو را\n# ۲ عذرت نپذیرند گه مرگ از انک ٪~٪ بسیار بگفته‌اند در پیش تو را\nPageV " 
results = retriever.search(query, top_k=3)


for i, res in enumerate(results):
    print(f"--- chunk : {i+1} ---")
    print(f"Dense Score: {res.get('dense_score', 'N/A')} | Rerank Score: {res.get('rerank_score', 'N/A')}")
    print(f"Chunk ID: {res['chunk_id']}")
    print(f"Snippet: {res['snippet']}")
    print(f"Full text length: {len(res['full_text'])}")
    print("-" * 30)

collections = retriever.client.get_collections()
print("Available collections:", [c.name for c in collections.collections])

retriever.close()



