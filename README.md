# SEC Filing RAG Assistant

**Live app:** _<add your Streamlit Community Cloud URL here once deployed>_

Ask plain-English questions across companies' SEC 10-K filings and get answers
grounded in the actual filing text — with citations to the exact passages, and a
refusal to answer when the filings don't support it. Plus filing summaries,
structured risk-factor extraction, and side-by-side company comparison.

> Example: *"What are Target's biggest risk factors, and how do they compare to Walmart's?"*
> → a cited answer drawn only from each company's Item 1A.

## Architecture

```
SEC EDGAR (10-K)  ─►  fetch + parse + chunk  ─►  embeddings (Voyage/OpenAI)
                                                        │
                                                        ▼
                                       DuckDB vector store  (text + FLOAT[] embedding)
                                                        │
                          query ─► embed ─► cosine top-k ─┤
                                                        ▼
                              Anthropic (grounded answer + citations)
                                                        │
                                                        ▼
                                          Streamlit dashboard
```

## Why DuckDB instead of ChromaDB

The usual choice is a dedicated vector DB, but ChromaDB does not currently install
on Python 3.14 (onnxruntime has no 3.14 wheels, it pulls Pydantic v1, and hnswlib
won't compile). DuckDB has built-in vector similarity (`list_cosine_similarity`),
runs anywhere, and needs no server — so it's the vector store here. On Python 3.13
you could swap in ChromaDB if you specifically want that.

## Stack

Python 3.11+ · httpx · BeautifulSoup · DuckDB (vector store) · Google Gemini (free — generation + embeddings) · Streamlit

Gemini is used through its OpenAI-compatible endpoint, so a single **free** API
key (no credit card) powers both the answers and the embeddings. Anthropic and
Voyage are supported as optional alternatives (`pip install -e ".[anthropic]"`
or `".[voyage]"`).

## Run it locally

```bash
# 1. environment
python -m venv .venv
.venv\Scripts\activate              # Windows  (source .venv/bin/activate on Mac/Linux)
pip install -e .

# 2. credentials
copy .env.example .env              # Windows  (cp on Mac/Linux)
#   set SEC_USER_AGENT and GEMINI_API_KEY  (free key: https://aistudio.google.com/apikey)

# 3. build the index (fetch -> parse -> embed)
python build.py

# 4. dashboard
streamlit run app/dashboard.py
```

`build.py` downloads each company's latest 10-K, extracts Item 1A (risk factors)
and Item 7 (MD&A), chunks them, embeds the chunks, and stores the vectors in
DuckDB. Edit the company list in `ingest/config.py`.

Run the tests (pipeline helpers run with no network; just `pytest`):

```bash
pip install -e ".[dev]"
pytest
```

## How retrieval works

`rag/retriever.py` embeds the question and ranks chunks by
`list_cosine_similarity` in DuckDB. `rag/answer.py` builds a prompt containing
only the top-k chunks and instructs the model to answer from them, cite each
claim by chunk id, and say "not in the filings" otherwise. The dashboard always
shows the retrieved source passages next to the answer — that's the trust feature.

## Limitations (and interview talking points)

- Section extraction uses heading heuristics; some filings format Item 1A/Item 7
  unusually and may fall back to less precise slices.
- Retrieval is brute-force cosine over a few thousand chunks — perfect at this
  scale; for millions of chunks you'd add an ANN index (e.g. DuckDB VSS / HNSW).
- Answers are only as good as retrieval; the cited-sources panel lets a reader
  verify every claim against the filing.
