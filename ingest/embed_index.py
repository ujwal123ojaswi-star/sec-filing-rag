"""Embed the chunks from chunks.jsonl and store them in DuckDB.

Free embedding tiers rate-limit requests (e.g. Gemini free tier ~100/min), so
this paces the batches and automatically waits + retries on a 429 rather than
crashing. The DuckDB table holds the text alongside its embedding, so retrieval
is a single cosine-similarity query against the same file.
"""
from __future__ import annotations

import json
import time

import duckdb

from ingest.config import CHUNKS_PATH, VECTOR_DB_PATH
from rag.embeddings import embed_texts

EMBED_BATCH = 20          # texts per request (small = friendlier to free tiers)
INTER_BATCH_SLEEP = 13    # seconds between batches (keeps us under ~100/min)
MAX_RETRIES = 8           # on rate-limit (429), wait and retry this many times
RATE_LIMIT_WAIT = 60      # seconds to wait when rate limited


def _load_chunks() -> list[dict]:
    if not CHUNKS_PATH.exists():
        raise FileNotFoundError(f"{CHUNKS_PATH} missing. Run the parse step first.")
    with CHUNKS_PATH.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _embed_with_retry(batch: list[str]) -> list[list[float]]:
    """Embed a batch, waiting and retrying if the provider rate-limits us."""
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return embed_texts(batch, input_type="document")
        except Exception as exc:  # noqa: BLE001
            msg = str(exc).lower()
            is_rate_limit = any(
                s in msg for s in ("429", "quota", "rate", "resource_exhausted")
            )
            if is_rate_limit and attempt < MAX_RETRIES:
                print(f"[index] rate limited; waiting {RATE_LIMIT_WAIT}s "
                      f"(retry {attempt}/{MAX_RETRIES})")
                time.sleep(RATE_LIMIT_WAIT)
                continue
            raise


def index() -> int:
    """Embed all chunks (paced) and (re)build the `chunks` table in the vector DB."""
    chunks = _load_chunks()
    texts = [c["text"] for c in chunks]

    vectors: list[list[float]] = []
    for i in range(0, len(texts), EMBED_BATCH):
        batch = texts[i:i + EMBED_BATCH]
        vectors.extend(_embed_with_retry(batch))
        print(f"[index] embedded {min(i + EMBED_BATCH, len(texts))}/{len(texts)}")
        if i + EMBED_BATCH < len(texts):
            time.sleep(INTER_BATCH_SLEEP)

    con = duckdb.connect(str(VECTOR_DB_PATH))
    try:
        con.execute("DROP TABLE IF EXISTS chunks")
        con.execute(
            "CREATE TABLE chunks ("
            "chunk_id VARCHAR, company_id VARCHAR, company_name VARCHAR, "
            "section VARCHAR, text VARCHAR, embedding FLOAT[])"
        )
        rows = [
            [c["chunk_id"], c["company_id"], c["company_name"],
             c["section"], c["text"], vec]
            for c, vec in zip(chunks, vectors)
        ]
        con.executemany("INSERT INTO chunks VALUES (?, ?, ?, ?, ?, ?)", rows)
        n = con.execute("SELECT count(*) FROM chunks").fetchone()[0]
        print(f"[index] stored {n} vectors -> {VECTOR_DB_PATH}")
    finally:
        con.close()
    return len(chunks)


if __name__ == "__main__":
    index()
