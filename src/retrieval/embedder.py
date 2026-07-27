from sentence_transformers import SentenceTransformer

MODEL = "intfloat/multilingual-e5-small"
_model = None

def get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL)
    return _model


def embed_passages(texts):
    return get_model().encode(["passage: " + t for t in texts], normalize_embeddings=True).tolist()

def embed_query(text):
    return get_model().encode("query: " + text, normalize_embeddings=True).tolist()
