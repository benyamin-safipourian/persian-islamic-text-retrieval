import sqlite3
from pathlib import Path
from qdrant_client import QdrantClient
from .embedder import embed_query 
from qdrant_client import models


COLLECTION = "corpus"

class Retriever:
    def __init__(self, qdrant_path: str = "data/qdrant", db_path: str = "data/docs.db"):
        """
        Initializes the Retriever.

        Args:
            qdrant_path (str): Path to the Qdrant storage directory.
            db_path (str): Path to the SQLite document store.
        """
        self.client = QdrantClient(path=qdrant_path)
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row 

    def search(self, query: str, top_k: int = 5) -> list[dict]:
        """
        Searches for relevant documents based on a query.

        Args:
            query (str): The search query.
            top_k (int): The number of top results to return.

        Returns:
            list[dict]: A list of dictionaries, each containing the score, 
                        payload (metadata + snippet), and the full text of a relevant document.
        """
        query_vector = embed_query(query)

        try:
            search_result = self.client.query_points(
                collection_name=COLLECTION,
                query=query_vector,
                limit=top_k,
                with_payload=True 
            )
            hits = search_result.points
        except Exception as e:
            print(f"Error during Qdrant search: {e}")
            return []

        results = []
        for hit in hits:
            if not hit.payload or "chunk_id" not in hit.payload:
                print(f"Warning: Hit with score {hit.score} has no payload or chunk_id.")
                continue

            chunk_id = hit.payload["chunk_id"]
            
            try:
                cursor = self.conn.cursor()
                cursor.execute("SELECT full_text FROM docs WHERE chunk_id=?", (str(chunk_id),))
                row = cursor.fetchone()

                full_text = row["full_text"] if row else None

                if full_text:
                    # score + metadata
                    result_data = {
                        "score": hit.score,
                        **hit.payload,  # other meta datas
                        "full_text": full_text
                    }
                    results.append(result_data)
                else:
                    print(f"Warning: Full text not found in doc store for chunk_id: {chunk_id}")
            
            except Exception as e:
                print(f"Error fetching full text for chunk_id {chunk_id} from SQLite: {e}")

        return results

    def close(self):
        """Closes the SQLite database connection."""
        if self.conn:
            self.conn.close()

