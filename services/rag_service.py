
import logging

from retrieval.embeddings import EmbeddingModel
from retrieval.vector_store import StoreVector
from retrieval.retriever import Retriever
from retrieval.reranker import Reranker
from generation.answer_generator import AnswerGenerator

logger = logging.getLogger(__name__)


class RAGService:
    def __init__(self):
        self.embedding_model = EmbeddingModel()
        self.vector_store = StoreVector()
        self.retriever = Retriever(
            self.vector_store,
            self.embedding_model
        )
        self.reranker = Reranker()
        self.answer_generator = AnswerGenerator()

    def add_document(self, store: StoreVector, doc_id: str, chunks: list) -> list[str]:
        """Add one uploaded document to an in-memory store. Returns its chunk IDs."""
        # The document ID keeps chunks from different files apart
        chunks = [
            {**chunk, "chunk_id": f"{doc_id}-{chunk['chunk_id']}"}
            for chunk in chunks
        ]
        embeddings = self.embedding_model.embed_documents(
            [chunk["text"] for chunk in chunks]
        )
        store.add_documents(chunks, embeddings)
        return [chunk["chunk_id"] for chunk in chunks]

    def ask(
        self,
        question: str,
        top_k: int = 5,
        vector_store: StoreVector | None = None
    ) -> dict:
        """Find sources and answer in one step."""
        sources = self.find_sources(question, top_k, vector_store)
        return {
            "answer": self.answer(question, sources),
            "sources": sources
        }

    def find_sources(
        self,
        question: str,
        top_k: int = 5,
        vector_store: StoreVector | None = None
    ) -> list[dict]:
        """Return the most relevant chunks, best first. Fast: no Gemini call."""
        # 1. Retrieve documents (from the saved index unless a store is given)
        retriever = self.retriever
        if vector_store is not None:
            retriever = Retriever(vector_store, self.embedding_model)

        results = retriever.retrieve(
            question,
            top_k=top_k
        )

        documents = results["documents"][0]
        metadatas = results["metadatas"][0]

        if not documents:
            return []

        # 2. Preserve page metadata
        chunks = [
            {
                "text": text,
                "page": metadata.get("page"),
                "source": metadata.get("source")
            }
            for text, metadata in zip(documents, metadatas)
        ]

        # 3. Rerank documents
        reranked = self.reranker.rerank(
            question=question,
            documents=[chunk["text"] for chunk in chunks],
            top_k=3
        )

        # 4. Match reranked documents with original metadata
        remaining_chunks = chunks.copy()
        ranked_chunks = []

        for item in reranked:
            for index, chunk in enumerate(remaining_chunks):
                if chunk["text"] == item["text"]:
                    ranked_chunks.append({
                        "text": chunk["text"],
                        "page": chunk["page"],
                        "source": chunk["source"],
                        "score": item["score"]
                    })
                    remaining_chunks.pop(index)
                    break

        # 5. Reject low-relevance results
        if not ranked_chunks or ranked_chunks[0]["score"] <= -2:
            return []

        # 6. Keep only chunks above the provisional threshold
        return [
            chunk for chunk in ranked_chunks
            if chunk["score"] > -2
        ]

    def answer(self, question: str, sources: list[dict]) -> str:
        """Write the answer from the sources. Slow: calls Gemini."""
        if not sources:
            return "I could not find the answer in the provided documents."

        # Name the file when it is known
        context = "\n\n".join(
            f"[{source['source']}, page {source['page']}]\n{source['text']}"
            if source["source"] else source["text"]
            for source in sources
        )

        try:
            return self.answer_generator.generate_answer(
                question=question,
                context=context
            )
        except Exception:
            # Gemini is busy or unreachable: still show what was found
            logger.exception("Answer generation failed")
            return "Here are the closest passages. Open a source to read it."
