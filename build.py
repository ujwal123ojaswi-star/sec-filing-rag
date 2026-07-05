"""Build the index end to end:  python build.py

Fetches the latest 10-K per company, parses + chunks the target sections, then
embeds and stores the vectors in DuckDB. After this, launch the dashboard with:
    streamlit run app/dashboard.py
"""
from __future__ import annotations

from ingest.embed_index import index
from ingest.fetch_filings import fetch_all
from ingest.parse_chunks import build_chunks


def main() -> None:
    print("==> [1/3] Fetching latest 10-K filings from EDGAR")
    fetch_all()

    print("\n==> [2/3] Parsing + chunking target sections")
    n_chunks = build_chunks()
    if n_chunks == 0:
        raise SystemExit("No chunks produced. Check the fetch step / section patterns.")

    print("\n==> [3/3] Embedding + indexing into DuckDB")
    index()

    print("\nDone. Launch the dashboard with:")
    print("    streamlit run app/dashboard.py")


if __name__ == "__main__":
    main()
