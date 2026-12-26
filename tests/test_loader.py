from ingestion.loader import PdfLoader
from ingestion.cleaner import TextCleaner

def test_load_and_clean_pdf(sample_pdf):
    loader = PdfLoader(sample_pdf)
    data = loader.load_pdf()

    clean_data = TextCleaner.clean_text(data[0]["text"])
    
    assert len(data) > 0
    assert "page" in data[0]
    assert "text" in data[0]

    assert(clean_data)
    assert isinstance(clean_data, str)
    assert clean_data.strip() != ""
    print(f"Extracted {len(data)} pages successfully.")
 