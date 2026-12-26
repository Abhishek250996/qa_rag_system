from pathlib import Path

import pytest

SAMPLE_FOLDER = Path(__file__).resolve().parent.parent / "data" / "sample_documents"


@pytest.fixture
def sample_pdf():
    """Any PDF from the sample folder, whatever its name."""
    pdfs = sorted(SAMPLE_FOLDER.glob("*.pdf"))
    if not pdfs:
        pytest.skip(f"No PDF in {SAMPLE_FOLDER}")
    return pdfs[0]
