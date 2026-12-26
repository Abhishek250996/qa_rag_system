from sentence_transformers  import SentenceTransformer

class EmbeddingModel:
    def __init__(self):
        self.model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

    def embed_text(self, text: str):
        """Takes a list of text chunks and returns a list of vector embeddings."""

        return self.model.encode(text)

    
    def embed_documents(self, texts: list[str]):

        embeded_text = []

        for i in texts:
            embeded_text.append(self.model.encode(i))

        return embeded_text
