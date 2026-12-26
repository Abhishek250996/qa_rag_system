

class Retriever:
    def __init__(self, vector_store, embedding_model):

        self.vector_store = vector_store
        self.embedding_model = embedding_model

    def retrieve(self, question: str, top_k: int = 4):

        query = self.embedding_model.embed_text(question)

        results = self.vector_store.collection.query(query_embeddings = [query],n_results=top_k) 

        return results   