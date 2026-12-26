
import chromadb

from retrieval.embeddings import EmbeddingModel
from retrieval.retriever import Retriever
from retrieval.vector_store import StoreVector
from retrieval.reranker import Reranker
from ingestion.indexer import read_pdf
from retrieval.reranker import Reranker

def test_retrieve_relevant_document():
    db = chromadb.Client()
    collection = db.get_or_create_collection(name="retriever_test")

    embedding_model = EmbeddingModel()

    documents = [
        "Customers can request a refund within 7 days.",
        "The office is open from Monday to Friday."
    ]

    embeddings = embedding_model.embed_documents(documents)

    collection.add(
        ids=["test-0", "test-1"],
        documents=documents,
        embeddings=embeddings,
        metadatas=[{"page": 1}, {"page": 2}]
    )

    vector_store = StoreVector.__new__(StoreVector)
    vector_store.collection = collection

    retriever = Retriever(vector_store, embedding_model)
    results = retriever.retrieve("What is the refund policy?", top_k=1)

    assert len(results["documents"][0]) == 1
    assert "refund" in results["documents"][0][0].lower()



def test_reranker_ranks_relevant_document_higher():
    reranker = Reranker()

    question = "What is the refund policy?"

    documents = [
        "The office is open from Monday to Friday.",
        "Customers can request a refund within 7 days."
    ]

    results = reranker.rerank(
        question=question,
        documents=documents,
        top_k=2
    )

    assert len(results) == 2
    assert "refund" in results[0]["text"].lower()
    assert results[0]["score"] >= results[1]["score"]




def test_retriever_with_real_pdf(sample_pdf, tmp_path, monkeypatch):
    # Temporary folder, so the test never writes to the real index
    monkeypatch.chdir(tmp_path)
    chunks = read_pdf(sample_pdf)

    assert len(chunks) > 0, "PDF se koi chunks nahi mile"

    embedding_model =EmbeddingModel()
    vector_store = StoreVector()


       # Confirm karo ki persistent collection mein data hai
    assert vector_store.collection.count() > 0, "ChromaDB collection empty hai"

    retriever = Retriever(vector_store,embedding_model)

    question = "What is the refund Policy"
    results = retriever.retrieve(question, top_k=5)

    documents = results["documents"][0]
    print("\nQuestion:", question)
    print("\nRetrieved documents:")
    for i, document in enumerate(documents, start=1):
        print(f"{i}. {document}")


    reranker = Reranker()
    reranked = reranker.rerank(
        question=question,
        documents=documents,
        top_k=3
    )

    print("\nReranked documents:")
    for i, item in enumerate(reranked, start=1):
        print(f"{i}. Score: {item['score']:.4f} | {item['text']}")    
