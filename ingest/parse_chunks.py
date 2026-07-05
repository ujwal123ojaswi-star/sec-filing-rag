"""Turn raw filing HTML into clean, chunked text ready for embedding.

Pipeline per filing: strip HTML -> isolate target sections (Item 1A, Item 7) ->
split each section into overlapping chunks. Output is one JSON object per chunk
written to data/chunks.jsonl.

The section-isolation and chunking functions are pure (no HTML deps) so they can
be unit-tested directly; the BeautifulSoup import is deferred into html_to_text.
"""
from __future__ import annotations

import json
import re

from ingest.config import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    CHUNKS_PATH,
    COMPANIES,
    RAW_DIR,
    SECTIONS,
)


def html_to_text(html: str) -> str:
    """Strip HTML tags and collapse whitespace. (Deferred bs4 import.)"""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    text = soup.get_text(separator=" ")
    return re.sub(r"\s+", " ", text).strip()


def extract_section(text: str, start_pattern: str, end_pattern: str) -> str:
    """Return the slice of `text` from the start pattern up to the end pattern.

    Falls back to the whole text if the start pattern isn't found. Uses the LAST
    match of the start pattern, since 10-Ks mention 'Item 1A' in the table of
    contents before the real section begins.
    """
    starts = list(re.finditer(start_pattern, text, flags=re.IGNORECASE))
    if not starts:
        return ""
    start = starts[-1].start()
    end_match = re.search(end_pattern, text[start + 1:], flags=re.IGNORECASE)
    end = start + 1 + end_match.start() if end_match else len(text)
    return text[start:end].strip()


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Split text into overlapping windows, breaking on whitespace near the edge."""
    if not text:
        return []
    chunks: list[str] = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + size, n)
        # nudge the cut to the nearest space so we don't split mid-word
        if end < n:
            space = text.rfind(" ", start + size - overlap, end)
            if space != -1:
                end = space
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= n:
            break
        start = max(end - overlap, start + 1)
    return chunks


def build_chunks() -> int:
    """Read every raw filing, chunk its target sections, write chunks.jsonl."""
    records: list[dict] = []
    for company in COMPANIES:
        path = RAW_DIR / f"{company['company_id']}_10k.html"
        if not path.exists():
            print(f"[parse] skip {company['company_id']}: no raw file")
            continue
        full_text = html_to_text(path.read_text(encoding="utf-8"))
        for label, start_pat, end_pat in SECTIONS:
            section_text = extract_section(full_text, start_pat, end_pat)
            if not section_text:
                print(f"[parse] {company['company_id']}: '{label}' not found")
                continue
            for i, chunk in enumerate(chunk_text(section_text)):
                records.append(
                    {
                        "chunk_id": f"{company['company_id']}-{label[:6]}-{i:04d}",
                        "company_id": company["company_id"],
                        "company_name": company["company_name"],
                        "section": label,
                        "text": chunk,
                    }
                )
        print(f"[parse] {company['company_id']}: cumulative {len(records)} chunks")

    with CHUNKS_PATH.open("w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec) + "\n")
    print(f"[parse] wrote {len(records)} chunks -> {CHUNKS_PATH}")
    return len(records)


if __name__ == "__main__":
    build_chunks()
