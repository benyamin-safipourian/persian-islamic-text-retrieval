import sqlite3
from pathlib import Path
from qdrant_client import QdrantClient
from .embedder import embed_query 
from qdrant_client import models
from .reranker import Reranker
from src.data_processing.parser import OpenITIParser

COLLECTION = "corpus"

class Retriever:
    def __init__(self, qdrant_path: str = "data/qdrant_db", db_path: str = "data/docs.db"):
        """
        Initializes the Retriever.

        Args:
            qdrant_path (str): Path to the Qdrant storage directory.
            db_path (str): Path to the SQLite document store.
        """
        self.client = QdrantClient(path=qdrant_path)
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row 
        self.reranker = Reranker()
        self.parser = OpenITIParser(raw_data_dir=".", output_dir=".")

    def search(self, query: str, top_k: int = 5, initial_k: int = 30) -> list[dict]:
        """
        Searches for relevant documents based on a query.

        Args:
            query (str): The search query.
            top_k (int): The number of top results to return.

        Returns:
            list[dict]: A list of dictionaries, each containing the score, 
                        payload (metadata + snippet), and the full text of a relevant document.
        """
        normalized_query = self.parser.normalize_text(query)
        query_vector = embed_query(normalized_query)


        try:
            search_result = self.client.query_points(
                collection_name=COLLECTION,
                query=query_vector,
                limit=initial_k,
                with_payload=True 
            )
            hits = search_result.points
        except Exception as e:
            print(f"Error during Qdrant search: {e}")
            return []

        candidates = []
        cursor = self.conn.cursor()

        for hit in hits:
            if not hit.payload or "text_uid" not in hit.payload:
                continue

            text_uid = hit.payload["text_uid"]
            cursor.execute("SELECT full_text FROM docs WHERE text_uid=?", (str(text_uid),))
            row = cursor.fetchone()
            full_text = row["full_text"] if row else None

            if not full_text:
                continue

            candidates.append(
                {
                    "dense_score": float(hit.score),
                    **hit.payload,
                    "full_text": full_text
                }
            )

        if not candidates:
            return []

        reranked = self.reranker.rerank(normalized_query, candidates, top_k=top_k)
        return reranked

    def close(self):
        """Closes the SQLite database connection."""
        if self.conn:
            self.conn.close()

