"""Retrieve the most relevant chunks for a query via cosine similarity in DuckDB."""
from __future__ import annotations

import duckdb

from ingest.config import TOP_K, VECTOR_DB_PATH
from rag.embeddings import embed_query


def retrieve(question: str, company_id: str | None = None, k: int = TOP_K) -> list[dict]:
    """Return the top-k chunks (with similarity scores) for the question.

    company_id None searches all companies; otherwise restricts to one.
    """
    q_vec = embed_query(question)
    con = duckdb.connect(str(VECTOR_DB_PATH), read_only=True)
    try:
        rows = con.execute(
            "SELECT chunk_id, company_id, company_name, section, text, "
            "       list_cosine_similarity(embedding::DOUBLE[], ?::DOUBLE[]) AS score "
            "FROM chunks "
            "WHERE (? IS NULL OR company_id = ?) "
            "ORDER BY score DESC "
            "LIMIT ?",
            [q_vec, company_id, company_id, k],
        ).fetchall()
        cols = ["chunk_id", "company_id", "company_name", "section", "text", "score"]
        return [dict(zip(cols, r)) for r in rows]
    finally:
        con.close()


def fetch_section_chunks(company_id: str, section_prefix: str) -> list[dict]:
    """Return all chunks for a company whose section starts with the given text
    (used by summarize / risk-extraction, which don't need similarity ranking)."""
    con = duckdb.connect(str(VECTOR_DB_PATH), read_only=True)
    try:
        rows = con.execute(
            "SELECT chunk_id, company_id, company_name, section, text "
            "FROM chunks WHERE company_id = ? AND section LIKE ? "
            "ORDER BY chunk_id",
            [company_id, f"{section_prefix}%"],
        ).fetchall()
        cols = ["chunk_id", "company_id", "company_name", "section", "text"]
        return [dict(zip(cols, r)) for r in rows]
    finally:
        con.close()


def list_indexed_companies() -> list[tuple[str, str, int]]:
    """Return (company_id, company_name, chunk_count) for everything indexed."""
    con = duckdb.connect(str(VECTOR_DB_PATH), read_only=True)
    try:
        return con.execute(
            "SELECT company_id, any_value(company_name), count(*) "
            "FROM chunks GROUP BY company_id ORDER BY company_id"
        ).fetchall()
    finally:
        con.close()
