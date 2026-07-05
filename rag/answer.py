"""Grounded generation: turn retrieved chunks into cited answers via Anthropic.

The prompt-building and citation-formatting helpers are pure (no network) so
they can be unit-tested. The Anthropic client import is deferred into the call.
"""
from __future__ import annotations

import os

from ingest.config import ANTHROPIC_MODEL, GEMINI_BASE_URL, GEMINI_CHAT_MODEL

ANSWER_SYSTEM = """\
You answer questions about SEC filings using ONLY the provided excerpts.
Rules:
- Use only information in the excerpts. Do not use outside knowledge.
- Cite every claim with the excerpt id in square brackets, e.g. [WMT-Risk F-0003].
- If the excerpts do not contain the answer, say so plainly. Do not guess.
- Be concise and specific."""

SUMMARY_SYSTEM = (
    "Summarize the provided SEC filing excerpts in 4-6 sentences, using only "
    "what they contain. Note which company they are from."
)

RISK_SYSTEM = (
    "From the provided risk-factor excerpts, list the distinct risk factors as "
    "short bullet points (one line each). Use only the excerpts. Do not invent risks."
)


def format_context(chunks: list[dict]) -> str:
    """Render retrieved chunks as an id-labelled context block for the prompt."""
    blocks = []
    for c in chunks:
        blocks.append(f"[{c['chunk_id']}] ({c['company_name']} - {c['section']})\n{c['text']}")
    return "\n\n".join(blocks)


def _complete(system: str, user: str, max_tokens: int = 700) -> str:
    """Generate text. Default free provider: Gemini (via OpenAI-compatible API);
    falls back to Anthropic if ANTHROPIC_API_KEY is set instead."""
    if os.getenv("GEMINI_API_KEY"):
        from openai import OpenAI

        client = OpenAI(api_key=os.environ["GEMINI_API_KEY"], base_url=GEMINI_BASE_URL)
        resp = client.chat.completions.create(
            model=GEMINI_CHAT_MODEL,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return (resp.choices[0].message.content or "").strip()

    if os.getenv("ANTHROPIC_API_KEY"):
        from anthropic import Anthropic

        client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
        message = client.messages.create(
            model=ANTHROPIC_MODEL,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return "".join(b.text for b in message.content if b.type == "text").strip()

    raise RuntimeError(
        "No generation key found. Set GEMINI_API_KEY (free, no card, "
        "https://aistudio.google.com/apikey) or ANTHROPIC_API_KEY in .env"
    )


def answer_question(question: str, chunks: list[dict]) -> str:
    if not chunks:
        return "No indexed excerpts matched this question."
    user = f"Excerpts:\n\n{format_context(chunks)}\n\nQuestion: {question}"
    return _complete(ANSWER_SYSTEM, user)


def summarize(chunks: list[dict]) -> str:
    if not chunks:
        return "Nothing indexed for that selection."
    return _complete(SUMMARY_SYSTEM, format_context(chunks))


def extract_risks(chunks: list[dict]) -> str:
    if not chunks:
        return "No risk-factor excerpts found for that company."
    return _complete(RISK_SYSTEM, format_context(chunks), max_tokens=900)
