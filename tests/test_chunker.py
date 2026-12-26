
from ingestion.chunker import Text_Chunker


def test_normal_text():
    chunk_data = Text_Chunker(
        chunk_size=4, overlap=1
    ).split_text("ABCDEFGHIJ")

    assert chunk_data == ["ABCD", "DEFG", "GHIJ"]


def test_empty_text():
    chunk_data = Text_Chunker( chunk_size=4, overlap=1).split_text("")

    assert chunk_data == []


def test_short_text():
    chunk_data = Text_Chunker( chunk_size=4, overlap=1).split_text("ABC")

    assert chunk_data == ["ABC"]
