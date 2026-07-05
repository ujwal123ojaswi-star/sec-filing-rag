"""Unit tests for the pure pipeline helpers (no network, no DB needed)."""
from ingest.parse_chunks import chunk_text, extract_section
from rag.answer import format_context


def test_chunk_text_basic():
    text = "word " * 1000  # 5000 chars
    chunks = chunk_text(text, size=1000, overlap=120)
    assert len(chunks) >= 5
    assert all(len(c) <= 1000 for c in chunks)


def test_chunk_text_empty():
    assert chunk_text("") == []


def test_chunk_text_short():
    assert chunk_text("just a little text") == ["just a little text"]


def test_chunk_overlap_progresses():
    # Ensure the loop always advances and terminates on awkward input.
    text = "x" * 2500
    chunks = chunk_text(text, size=1000, overlap=120)
    assert len(chunks) == 3


def test_extract_section_found():
    text = ("... table of contents Item 1A Risk Factors ... "
            "Item 1A Risk Factors We face many risks including competition. Item 1B Unresolved")
    section = extract_section(text, r"item\s*1a\.?\s*risk\s*factors", r"item\s*1b\.?")
    assert "competition" in section
    assert "Unresolved" not in section  # stops at Item 1B


def test_extract_section_missing():
    assert extract_section("no such heading here", r"item\s*1a", r"item\s*1b") == ""


def test_format_context_labels_each_chunk():
    chunks = [
        {"chunk_id": "WMT-Risk F-0001", "company_name": "Walmart Inc.",
         "section": "Risk Factors (Item 1A)", "text": "Some risk text."},
        {"chunk_id": "TGT-Risk F-0002", "company_name": "Target Corporation",
         "section": "Risk Factors (Item 1A)", "text": "Other risk text."},
    ]
    ctx = format_context(chunks)
    assert "[WMT-Risk F-0001]" in ctx
    assert "[TGT-Risk F-0002]" in ctx
    assert "Some risk text." in ctx
