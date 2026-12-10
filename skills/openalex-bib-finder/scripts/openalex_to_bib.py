#!/usr/bin/env python3
"""Query OpenAlex Works API and export clean BibTeX (.bib) entries."""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

OPENALEX_WORKS_URL = "https://api.openalex.org/works"
USER_AGENT = "openalex-bib-finder/1.0 (https://github.com/YafiTiara/ai-agent-skills)"

TYPE_TO_BIBTEX = {
    "article": "article",
    "journal-article": "article",
    "review": "article",
    "book": "book",
    "monograph": "book",
    "edited-book": "book",
    "book-chapter": "incollection",
    "proceedings-article": "inproceedings",
    "dissertation": "phdthesis",
    "preprint": "misc",
    "report": "techreport",
}

STOPWORDS = {
    "a", "an", "the", "of", "in", "on", "at", "for", "to", "and", "or",
    "with", "by", "from", "as", "is", "are", "was", "were", "effect",
    "effects", "impact", "analysis", "study", "role", "influence",
}


def normalize_ascii(text: str) -> str:
    """Convert Unicode text to lowercase ASCII alphanumeric string."""
    decomposed = unicodedata.normalize("NFKD", text)
    ascii_only = decomposed.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]", "", ascii_only.lower())


def clean_bib_text(text: str) -> str:
    """Sanitize text for safe inclusion inside BibTeX braces."""
    text = re.sub(r"\s+", " ", text).strip()
    text = text.replace("{", "(").replace("}", ")")
    text = re.sub(r"(?<!\\)%", r"\%", text)
    text = re.sub(r"(?<!\\)&", r"\&", text)
    return text


def reconstruct_abstract(inverted_index: dict[str, list[int]] | None) -> str:
    """Rebuild plain abstract text from OpenAlex abstract_inverted_index."""
    if not inverted_index:
        return ""
    max_pos = -1
    for positions in inverted_index.values():
        if positions:
            max_pos = max(max_pos, max(positions))
    if max_pos < 0:
        return ""
    words = [""] * (max_pos + 1)
    for word, positions in inverted_index.items():
        for pos in positions:
            if 0 <= pos <= max_pos:
                words[pos] = word
    return " ".join(w for w in words if w).strip()


def format_authors(authorships: list[dict[str, Any]]) -> tuple[str, str]:
    """Return (BibTeX author string, first author surname for citation key)."""
    formatted: list[str] = []
    first_surname = "unknown"
    for idx, authorship in enumerate(authorships):
        author = authorship.get("author") or {}
        name = (author.get("display_name") or "").strip()
        if not name:
            continue
        parts = name.split()
        if len(parts) > 1:
            surname = parts[-1]
            given = " ".join(parts[:-1])
            formatted.append(f"{surname}, {given}")
        else:
            surname = parts[0]
            formatted.append(surname)
        if idx == 0:
            first_surname = normalize_ascii(surname) or "unknown"
    return " and ".join(formatted), first_surname


def make_citation_key(
    first_surname: str,
    year: int | str | None,
    title: str,
    used_keys: set[str],
) -> str:
    """Generate a unique, readable citation key like smith2022capital."""
    year_str = str(year) if year else "nd"
    words = re.findall(r"[A-Za-z0-9]+", title)
    keyword = ""
    for w in words:
        norm = normalize_ascii(w)
        if norm and norm not in STOPWORDS and len(norm) > 2:
            keyword = norm
            break
    if not keyword and words:
        keyword = normalize_ascii(words[0])

    base = f"{first_surname}{year_str}{keyword}"
    if base not in used_keys:
        used_keys.add(base)
        return base

    suffix_ord = ord("a")
    while True:
        candidate = f"{base}{chr(suffix_ord)}"
        if candidate not in used_keys:
            used_keys.add(candidate)
            return candidate
        suffix_ord += 1


def pick_pdf_url(work: dict[str, Any]) -> str:
    """Pick the best candidate PDF URL from OpenAlex location fields."""
    candidates: list[str] = []
    best_oa = work.get("best_oa_location") or {}
    primary_loc = work.get("primary_location") or {}
    oa_info = work.get("open_access") or {}

    for loc in (best_oa, primary_loc):
        pdf_url = (loc.get("pdf_url") or "").strip()
        if pdf_url:
            candidates.append(pdf_url)

    oa_url = (oa_info.get("oa_url") or "").strip()
    if oa_url and oa_url not in candidates:
        candidates.append(oa_url)

    for loc in work.get("locations") or []:
        pdf_url = (loc.get("pdf_url") or "").strip()
        if pdf_url and pdf_url not in candidates:
            candidates.append(pdf_url)

    return candidates[0] if candidates else ""


def download_pdf(url: str, dest_path: Path) -> tuple[bool, str]:
    """Download a PDF URL to dest_path, verifying PDF signature."""
    if not url:
        return False, "no OA/PDF URL"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
            ),
            "Accept": "application/pdf,*/*;q=0.8",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            content_type = (resp.headers.get("Content-Type") or "").lower()
            data = resp.read()
    except urllib.error.HTTPError as exc:
        return False, f"HTTP {exc.code}"
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)

    if data[:4] != b"%PDF" and "application/pdf" not in content_type:
        return False, f"not a PDF ({content_type or 'unknown content-type'})"

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    dest_path.write_bytes(data)
    return True, str(dest_path)


def work_to_bibtex(
    work: dict[str, Any],
    used_keys: set[str],
    include_abstract: bool = False,
) -> tuple[str, dict[str, Any]]:
    """Convert a single OpenAlex work JSON object to a BibTeX entry and summary."""
    raw_type = (work.get("type") or "article").lower()
    bib_type = TYPE_TO_BIBTEX.get(raw_type, "misc")

    title = (work.get("title") or work.get("display_name") or "Untitled").strip()
    year = work.get("publication_year")
    authors_str, first_surname = format_authors(work.get("authorships") or [])
    key = make_citation_key(first_surname, year, title, used_keys)

    primary_loc = work.get("primary_location") or {}
    source = primary_loc.get("source") or {}
    venue = (source.get("display_name") or "").strip()
    issn = (source.get("issn_l") or "").strip()

    biblio = work.get("biblio") or {}
    volume = (biblio.get("volume") or "").strip()
    issue = (biblio.get("issue") or "").strip()
    first_page = (biblio.get("first_page") or "").strip()
    last_page = (biblio.get("last_page") or "").strip()
    pages = ""
    if first_page and last_page and first_page != last_page:
        pages = f"{first_page}--{last_page}"
    elif first_page:
        pages = first_page

    raw_doi = (work.get("doi") or "").strip()
    doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", raw_doi, flags=re.IGNORECASE)

    oa_info = work.get("open_access") or {}
    oa_url = (oa_info.get("oa_url") or "").strip()
    pdf_url = pick_pdf_url(work)
    landing_url = (primary_loc.get("landing_page_url") or work.get("id") or "").strip()
    url = pdf_url or oa_url or landing_url

    fields: list[tuple[str, str]] = []
    if authors_str:
        fields.append(("author", clean_bib_text(authors_str)))
    fields.append(("title", clean_bib_text(title)))
    if venue:
        venue_field = "booktitle" if bib_type in {"inproceedings", "incollection"} else "journal"
        fields.append((venue_field, clean_bib_text(venue)))
    if year:
        fields.append(("year", str(year)))
    if volume:
        fields.append(("volume", clean_bib_text(volume)))
    if issue:
        fields.append(("number", clean_bib_text(issue)))
    if pages:
        fields.append(("pages", clean_bib_text(pages)))
    if doi:
        fields.append(("doi", doi))
    if issn:
        fields.append(("issn", issn))
    if url:
        fields.append(("url", url))

    if include_abstract:
        abstract = reconstruct_abstract(work.get("abstract_inverted_index"))
        if abstract:
            fields.append(("abstract", clean_bib_text(abstract)))

    lines = [f"@{bib_type}{{{key},"]
    for idx, (k, v) in enumerate(fields):
        comma = "," if idx < len(fields) - 1 else ""
        lines.append(f"  {k} = {{{v}}}{comma}")
    lines.append("}")

    summary = {
        "key": key,
        "year": year,
        "cited_by": work.get("cited_by_count", 0),
        "title": title,
        "venue": venue,
        "doi": doi,
        "oa_url": oa_url,
        "pdf_url": pdf_url,
    }
    return "\n".join(lines), summary


def fetch_openalex_works(
    query: str,
    limit: int,
    sort: str,
    from_year: int | None,
    to_year: int | None,
    oa_only: bool,
    work_type: str | None,
    mailto: str | None,
) -> list[dict[str, Any]]:
    """Fetch matching works from OpenAlex API."""
    filters: list[str] = []
    if from_year is not None:
        filters.append(f"from_publication_date:{from_year}-01-01")
    if to_year is not None:
        filters.append(f"to_publication_date:{to_year}-12-31")
    if oa_only:
        filters.append("is_oa:true")
    if work_type:
        filters.append(f"type:{work_type}")

    params: dict[str, str] = {
        "search": query,
        "per-page": str(max(1, min(limit, 50))),
        "sort": sort,
    }
    if filters:
        params["filter"] = ",".join(filters)
    if mailto:
        params["mailto"] = mailto

    url = f"{OPENALEX_WORKS_URL}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"OpenAlex API HTTP {exc.code}: {body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error contacting OpenAlex: {exc.reason}") from exc

    return data.get("results") or []


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Search OpenAlex and export results to a BibTeX (.bib) file."
    )
    parser.add_argument("--query", "-q", required=True, help="Search query string")
    parser.add_argument(
        "--out",
        "-o",
        default="openalex_references.bib",
        help="Output .bib file path (default: openalex_references.bib)",
    )
    parser.add_argument(
        "--limit",
        "-n",
        type=int,
        default=10,
        help="Number of results to fetch (1-50, default: 10)",
    )
    parser.add_argument(
        "--sort",
        default="relevance_score:desc",
        choices=["relevance_score:desc", "cited_by_count:desc", "publication_year:desc"],
        help="Sort order (default: relevance_score:desc)",
    )
    parser.add_argument("--from-year", type=int, help="Minimum publication year")
    parser.add_argument("--to-year", type=int, help="Maximum publication year")
    parser.add_argument("--oa-only", action="store_true", help="Only Open Access works")
    parser.add_argument("--type", dest="work_type", help="OpenAlex work type (e.g. article)")
    parser.add_argument(
        "--include-abstract",
        action="store_true",
        help="Include reconstructed abstract field in .bib entries",
    )
    parser.add_argument(
        "--download-dir",
        "-d",
        help="Optional directory to download Open Access PDFs into (e.g. _referensi)",
    )
    parser.add_argument("--mailto", help="Optional email for OpenAlex polite pool")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    works = fetch_openalex_works(
        query=args.query,
        limit=args.limit,
        sort=args.sort,
        from_year=args.from_year,
        to_year=args.to_year,
        oa_only=args.oa_only,
        work_type=args.work_type,
        mailto=args.mailto,
    )

    if not works:
        print("No works found for the given query/filters.", file=sys.stderr)
        return 1

    used_keys: set[str] = set()
    entries: list[str] = []
    summaries: list[dict[str, Any]] = []
    for work in works:
        bib_entry, summary = work_to_bibtex(
            work, used_keys=used_keys, include_abstract=args.include_abstract
        )
        entries.append(bib_entry)
        summaries.append(summary)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n\n".join(entries) + "\n", encoding="utf-8")

    download_dir = Path(args.download_dir) if args.download_dir else None
    if download_dir:
        download_dir.mkdir(parents=True, exist_ok=True)
        for item in summaries:
            pdf_dest = download_dir / f"{item['key']}.pdf"
            ok, info = download_pdf(item["pdf_url"], pdf_dest)
            item["pdf_status"] = f"downloaded -> {pdf_dest.name}" if ok else f"skipped ({info})"

    print(f"Saved {len(entries)} BibTeX entries to {out_path.resolve()}")
    for i, item in enumerate(summaries, start=1):
        doi_part = f" | DOI: {item['doi']}" if item["doi"] else ""
        oa_part = f" | OA: {item['oa_url']}" if item["oa_url"] else ""
        pdf_part = f" | PDF: {item['pdf_status']}" if "pdf_status" in item else ""
        print(
            f"{i}. [{item['key']}] ({item['year']}, cited: {item['cited_by']}) "
            f"{item['title']} — {item['venue']}{doi_part}{oa_part}{pdf_part}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
