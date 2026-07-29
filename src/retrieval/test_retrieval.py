import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from src.retrieval.retriever import Retriever


qdrant_db_path = r"data/qdrant_db"
sqlite_db_path = r"data/docs.db"

retriever = Retriever(qdrant_path=qdrant_db_path , db_path=sqlite_db_path)


query = " nگفت من دایستم که مرا برفعل او ثواب دهند، پس نخواستم که مرا ازو خیری رسد، و او را ازمن شری رسد. " 
results = retriever.search(query, top_k=3 , initial_k=30)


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



