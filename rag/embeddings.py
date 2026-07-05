"""Embeddings provider abstraction.

Default (free): Google Gemini via its OpenAI-compatible endpoint — no credit
card required. Falls back to Voyage AI or OpenAI if their keys are set instead.
All three use pure-Python SDKs that install cleanly on Python 3.14 (unlike a
local sentence-transformers/onnxruntime model). Imports are deferred so the app
loads even if only one provider's SDK is installed.
"""
from __future__ import annotations

import os

from ingest.config import (
    GEMINI_BASE_URL,
    GEMINI_EMBED_MODEL,
    OPENAI_EMBED_MODEL,
    VOYAGE_MODEL,
)


def _provider() -> str:
    if os.getenv("GEMINI_API_KEY"):
        return "gemini"
    if os.getenv("VOYAGE_API_KEY"):
        return "voyage"
    if os.getenv("OPENAI_API_KEY"):
        return "openai"
    raise RuntimeError(
        "No embeddings key found. Set GEMINI_API_KEY (free, no card, "
        "https://aistudio.google.com/apikey) or VOYAGE_API_KEY or OPENAI_API_KEY in .env"
    )


def _openai_style_embed(texts: list[str], *, api_key: str, model: str,
                        base_url: str | None = None) -> list[list[float]]:
    from openai import OpenAI

    client = OpenAI(api_key=api_key, base_url=base_url)
    resp = client.embeddings.create(model=model, input=texts)
    return [list(d.embedding) for d in resp.data]


def embed_texts(texts: list[str], input_type: str = "document") -> list[list[float]]:
    """Embed a batch of texts. input_type ('document'/'query') is used by Voyage."""
    provider = _provider()

    if provider == "gemini":
        return _openai_style_embed(
            texts,
            api_key=os.environ["GEMINI_API_KEY"],
            model=GEMINI_EMBED_MODEL,
            base_url=GEMINI_BASE_URL,
        )

    if provider == "voyage":
        import voyageai

        client = voyageai.Client(api_key=os.environ["VOYAGE_API_KEY"])
        result = client.embed(texts, model=VOYAGE_MODEL, input_type=input_type)
        return [list(v) for v in result.embeddings]

    return _openai_style_embed(
        texts, api_key=os.environ["OPENAI_API_KEY"], model=OPENAI_EMBED_MODEL
    )


def embed_query(text: str) -> list[float]:
    return embed_texts([text], input_type="query")[0]
