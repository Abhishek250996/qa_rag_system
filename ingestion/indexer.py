import argparse
from pathlib import Path

from ingestion.loader import PdfLoader
from ingestion.cleaner import TextCleaner
from ingestion.chunker import Text_Chunker
from retrieval.embeddings import EmbeddingModel
from retrieval.vector_store import StoreVector


def read_pdf(pdf_path):
    pdf_path = Path(pdf_path)

    # Step 1: PDF load karo
    pdf_loader = PdfLoader(pdf_path)
    pages = pdf_loader.load_pdf()
    print(f"PDF loaded successfully: {len(pages)} pages.")

    # Step 2: Text clean karo
    cleaned_pages = clean_pdf_data(pages)
    print("Text cleaning completed.")

    # Step 3: Chunks banao
    chunks = chunk_pdf_data(cleaned_pages)
    print("Chunking completed.")

    print(f"\nTotal pages: {len(pages)}")
    print(f"Total chunks: {len(chunks)}")

    if not chunks:
        print("No chunks found. Indexing stopped.")
        return []

    # File name in the ID, so chunks from different PDFs do not clash
    for chunk in chunks:
        chunk["chunk_id"] = f"{pdf_path.name}-{chunk['chunk_id']}"
        chunk["source"] = pdf_path.name

    # Step 4: Embeddings generate karo
    embedding_model = EmbeddingModel()
    texts = [chunk["text"] for chunk in chunks]
    embeddings = embedding_model.embed_documents(texts)
    print(f"Generated embeddings: {len(embeddings)}")

    # Step 5: ChromaDB mein store karo
    vector_store = StoreVector()
    # Same file dobara index ho to purane chunks replace karo
    vector_store.collection.delete(where={"source": pdf_path.name})
    vector_store.add_documents(chunks, embeddings)
    print(f"Total chunks in ChromaDB: {vector_store.collection.count()}")

    print("\nFirst chunk:")
    print(chunks[0])

    return chunks


def clean_pdf_data(pdf_data: list) -> list:
    cleaned_pages = []

    for page_data in pdf_data:
        text = page_data["text"]

        clean_text = TextCleaner.clean_text(text)

        cleaned_pages.append({
            "page": page_data["page"],
            "text": clean_text
        })

    return cleaned_pages


def chunk_pdf_data(cleaned_pages: list) -> list:
    chunker = Text_Chunker(chunk_size=500, overlap=50)
    all_chunks = []

    for page_data in cleaned_pages:
        text = page_data["text"]

        page_chunks = chunker.split_text(text)

        for chunk in page_chunks:
            all_chunks.append({
                "chunk_id": len(all_chunks),
                "page": page_data["page"],
                "text": chunk
            })

    return all_chunks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Save PDF files to the index.")
    parser.add_argument("pdf_paths", nargs="+", help="one or more PDF files")
    for path in parser.parse_args().pdf_paths:
        read_pdf(path)
