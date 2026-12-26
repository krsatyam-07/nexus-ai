import pytest
from app.rag.ingest import _chunk_text, _extract_text


def test_chunk_text_basic():
    text = "A" * 2000
    chunks = _chunk_text(text, chunk_size=800, overlap=150)
    assert len(chunks) > 1
    for chunk in chunks:
        assert len(chunk) <= 800


def test_chunk_text_empty():
    chunks = _chunk_text("")
    assert chunks == []


def test_extract_text_plain():
    content = b"Hello NexusAI"
    result = _extract_text(content, "text/plain", "test.txt")
    assert "Hello NexusAI" in result


def test_chunk_overlap():
    text = "word " * 400  # 2000 chars
    chunks = _chunk_text(text, chunk_size=100, overlap=20)
    # Each chunk should not exceed chunk_size
    for chunk in chunks:
        assert len(chunk) <= 100
