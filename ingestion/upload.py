from io import BytesIO

from ingestion.indexer import chunk_pdf_data, clean_pdf_data
from ingestion.loader import PdfLoader


def load_upload(name: str, data: bytes) -> list[dict]:
    """Turn an uploaded PDF or TXT file into chunks with page numbers."""
    if name.lower().endswith(".pdf"):
        pages = PdfLoader(BytesIO(data)).load_pdf()
    else:
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = data.decode("cp1252", errors="replace")
        pages = [{"page": 1, "text": text}]

    chunks = chunk_pdf_data(clean_pdf_data(pages))
    return [{**chunk, "source": name} for chunk in chunks]
