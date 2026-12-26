from uuid import uuid4

import chromadb


class StoreVector:

    def __init__(self):
        self.db = chromadb.PersistentClient(path="storage/chroma_db")
        self.collection = self.db.get_or_create_collection(name="documents")

    @classmethod
    def in_memory(cls):
        """A temporary store with its own collection; nothing is saved to disk."""
        store = cls.__new__(cls)
        store.db = chromadb.EphemeralClient()
        store.collection = store.db.create_collection(name=f"upload-{uuid4().hex}")
        return store

    def add_documents(self, chunks: list, embeddings: list):

        documents = [chunk['text'] for chunk in chunks]
        ids = [str(chunk["chunk_id"]) for chunk in chunks]

        metadatas = [
            {key: chunk[key] for key in ("page", "source") if key in chunk}
            for chunk in chunks
        ]

        self.collection.add(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas
        )

        return self.collection
