"""SEC Filing RAG Assistant — Streamlit dashboard.

Modes:
- Ask: grounded Q&A across filings with cited sources.
- Summarize: summarize a chosen filing/section.
- Risks: structured risk-factor extraction (Item 1A).
- Compare: ask one question across two companies, side by side.

Run:  streamlit run app/dashboard.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from app.theme import THEME_CSS
from rag.answer import answer_question, extract_risks, summarize
from rag.retriever import (
    fetch_section_chunks,
    list_indexed_companies,
    retrieve,
)

st.set_page_config(page_title="SEC Filing RAG Assistant", layout="wide")
st.markdown(THEME_CSS, unsafe_allow_html=True)


@st.cache_data(ttl=600)
def indexed():
    try:
        return list_indexed_companies()
    except Exception:  # noqa: BLE001
        return []


def sources_panel(chunks: list[dict]) -> None:
    with st.expander(f"Sources ({len(chunks)} excerpts)", expanded=False):
        for c in chunks:
            score = c.get("score")
            tag = f"{c['chunk_id']} · {c['company_name']} · {c['section']}"
            if score is not None:
                tag += f" · score {score:.3f}"
            st.markdown(f"**{tag}**")
            st.write(c["text"])
            st.divider()


def require_key() -> bool:
    if not os.getenv("ANTHROPIC_API_KEY"):
        st.error("Set ANTHROPIC_API_KEY in your .env to generate answers.")
        return False
    return True


def main() -> None:
    st.title("SEC Filing RAG Assistant")
    st.caption(
        "Ask questions across SEC 10-K filings and get answers grounded in the "
        "actual filing text, with citations."
    )

    companies = indexed()
    if not companies:
        st.warning(
            "No index found. Build it first: run `python build.py` from the "
            "project folder, then reload."
        )
        return

    company_ids = [c[0] for c in companies]
    id_to_name = {c[0]: c[1] for c in companies}

    with st.sidebar:
        st.header("Mode")
        mode = st.radio("", ["Ask", "Summarize", "Risks", "Compare"], label_visibility="collapsed")
        st.divider()
        st.caption("Indexed filings:")
        for cid, name, count in companies:
            st.caption(f"· {name} ({count} chunks)")

    if mode == "Ask":
        scope = st.selectbox(
            "Search scope", ["All companies"] + company_ids,
            format_func=lambda x: x if x == "All companies" else id_to_name.get(x, x),
        )
        question = st.text_input("Question", placeholder="What are the main risk factors?")
        if question and require_key():
            cid = None if scope == "All companies" else scope
            with st.spinner("Retrieving and answering..."):
                chunks = retrieve(question, company_id=cid)
                answer = answer_question(question, chunks)
            st.markdown(answer)
            sources_panel(chunks)

    elif mode == "Summarize":
        cid = st.selectbox("Company", company_ids, format_func=lambda x: id_to_name.get(x, x))
        if st.button("Summarize filing") and require_key():
            with st.spinner("Summarizing..."):
                chunks = fetch_section_chunks(cid, "")  # all sections for the company
                out = summarize(chunks)
            st.markdown(out)
            sources_panel(chunks[:6])

    elif mode == "Risks":
        cid = st.selectbox("Company", company_ids, format_func=lambda x: id_to_name.get(x, x))
        if st.button("Extract risk factors") and require_key():
            with st.spinner("Extracting..."):
                chunks = fetch_section_chunks(cid, "Risk Factors")
                out = extract_risks(chunks)
            st.markdown(out)
            sources_panel(chunks[:8])

    else:  # Compare
        col_a, col_b = st.columns(2)
        with col_a:
            a = st.selectbox("Company A", company_ids, index=0,
                             format_func=lambda x: id_to_name.get(x, x))
        with col_b:
            b = st.selectbox("Company B", company_ids, index=min(1, len(company_ids) - 1),
                             format_func=lambda x: id_to_name.get(x, x))
        question = st.text_input("Question to ask both", placeholder="How is competition described?")
        if question and require_key():
            for col, cid in ((col_a, a), (col_b, b)):
                with col:
                    st.subheader(id_to_name.get(cid, cid))
                    with st.spinner("Working..."):
                        chunks = retrieve(question, company_id=cid)
                        st.markdown(answer_question(question, chunks))
                        sources_panel(chunks)


if __name__ == "__main__":
    main()
