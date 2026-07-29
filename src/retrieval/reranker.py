from sentence_transformers import CrossEncoder

class Reranker:
    def __init__(self, model_name: str = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"):
        self.model_name = model_name
        self.model = None
        self.is_available = False

        try:
            self.model = CrossEncoder(model_name)
            self.is_available = True
        except Exception as e:
            print(f"[WARN] Failed to load reranker '{model_name}': {e}")
            self.model = None
            self.is_available = False

    def rerank(self, query: str, candidates: list[dict], top_k: int = 5) -> list[dict]:
        """
        candidates: list of dicts, each dict must contain 'full_text' or 'snippet'
        """
        pairs = []

        for c in candidates:
            text = c.get("full_text") or c.get("snippet") or ""
            pairs.append((query, text))

        scores = self.model.predict(pairs)

        reranked = []
        for c, s in zip(candidates, scores):
            item = dict(c)
            item["rerank_score"] = float(s)
            reranked.append(item)

        reranked.sort(key=lambda x: x["rerank_score"], reverse=True)
        return reranked[:top_k]
