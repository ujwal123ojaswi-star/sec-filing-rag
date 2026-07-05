"""Download the most recent 10-K primary document for each company.

Uses the SEC submissions API to find the latest 10-K's accession number and
primary document filename, then downloads that document to data/raw/.
"""
from __future__ import annotations

import time

import httpx

from ingest.config import (
    ARCHIVES_BASE,
    COMPANIES,
    FORM_TYPE,
    RAW_DIR,
    SEC_USER_AGENT,
    SUBMISSIONS_URL,
)

REQUEST_PAUSE_SECONDS = 0.3
HEADERS = {"User-Agent": SEC_USER_AGENT}


def _latest_filing(submissions: dict) -> tuple[str, str]:
    """Return (accession_number, primary_document) for the most recent FORM_TYPE."""
    recent = submissions["filings"]["recent"]
    rows = zip(
        recent["form"],
        recent["accessionNumber"],
        recent["primaryDocument"],
        recent["filingDate"],
    )
    for form, accession, primary_doc, _date in rows:
        if form == FORM_TYPE:
            return accession, primary_doc
    raise ValueError(f"No {FORM_TYPE} found in recent filings")


def fetch_filing(company: dict, client: httpx.Client) -> str:
    """Download one company's latest 10-K; return the saved file path."""
    subs = client.get(
        SUBMISSIONS_URL.format(cik=company["cik"]), headers=HEADERS, timeout=30.0
    )
    subs.raise_for_status()
    accession, primary_doc = _latest_filing(subs.json())

    accession_nodash = accession.replace("-", "")
    cik_int = str(int(company["cik"]))  # path uses CIK without leading zeros
    url = f"{ARCHIVES_BASE}/{cik_int}/{accession_nodash}/{primary_doc}"

    doc = client.get(url, headers=HEADERS, timeout=60.0)
    doc.raise_for_status()
    out_path = RAW_DIR / f"{company['company_id']}_10k.html"
    out_path.write_text(doc.text, encoding="utf-8")
    print(f"[fetch] {company['company_id']}: {accession} -> {out_path.name}")
    return str(out_path)


def fetch_all() -> None:
    with httpx.Client() as client:
        for company in COMPANIES:
            try:
                fetch_filing(company, client)
            except Exception as exc:  # noqa: BLE001
                print(f"[fetch] WARNING {company['company_id']}: {exc}")
            time.sleep(REQUEST_PAUSE_SECONDS)


if __name__ == "__main__":
    fetch_all()
