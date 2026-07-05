"""Central configuration for the SEC filing RAG assistant."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# --- paths -------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
CHUNKS_PATH = DATA_DIR / "chunks.jsonl"
VECTOR_DB_PATH = DATA_DIR / "vectors.duckdb"
RAW_DIR.mkdir(parents=True, exist_ok=True)

# --- SEC ---------------------------------------------------------------------
SEC_USER_AGENT = os.getenv("SEC_USER_AGENT", "SEC Filing RAG contact@example.com")
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"
ARCHIVES_BASE = "https://www.sec.gov/Archives/edgar/data"

# Which companies to index. cik must be 10-digit zero-padded.
COMPANIES = [
    {"company_id": "WMT", "company_name": "Walmart Inc.", "cik": "0000104169"},
    {"company_id": "TGT", "company_name": "Target Corporation", "cik": "0000027419"},
    {"company_id": "COST", "company_name": "Costco Wholesale Corp.", "cik": "0000909832"},
]

FORM_TYPE = "10-K"  # which filing to pull per company

# Sections to extract from the 10-K (keeps chunk counts + embedding cost down).
# Each entry: (label, start_pattern, end_pattern). Patterns are case-insensitive.
SECTIONS = [
    ("Risk Factors (Item 1A)", r"item\s*1a\.?\s*risk\s*factors", r"item\s*1b\.?"),
    ("MD&A (Item 7)", r"item\s*7\.?\s*management.?s\s*discussion", r"item\s*7a\.?"),
]

# --- chunking ----------------------------------------------------------------
CHUNK_SIZE = 1000      # characters
CHUNK_OVERLAP = 120    # characters

# --- models / providers ------------------------------------------------------
# Default (free): Google Gemini, used for BOTH generation and embeddings via its
# OpenAI-compatible endpoint, so a single free key (GEMINI_API_KEY, no credit
# card) powers the whole app. Anthropic / Voyage / OpenAI are optional fallbacks.
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
GEMINI_CHAT_MODEL = os.getenv("GEMINI_CHAT_MODEL", "gemini-2.5-flash")
GEMINI_EMBED_MODEL = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001")

# Optional fallbacks
VOYAGE_MODEL = os.getenv("VOYAGE_MODEL", "voyage-3")
OPENAI_EMBED_MODEL = os.getenv("OPENAI_EMBED_MODEL", "text-embedding-3-small")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6")

TOP_K = 6  # chunks retrieved per query
