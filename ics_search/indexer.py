"""
Milestone 1: build the inverted index from the corpus and write it to disk.

Produces ``documents.json`` and ``inverted_index.json`` only (no search / load APIs).
"""

from __future__ import annotations

import json
import time
import zipfile
from collections import defaultdict
from collections.abc import Mapping, MutableMapping, Sequence
from pathlib import Path
from typing import Any, Literal

from ics_search.documents import (
    DocumentRecord,
    build_document_table,
    read_corpus_page,
    read_corpus_page_from_zip,
    save_document_table,
)
from ics_search.html_tokens import iter_weighted_stems
from ics_search.posting import DEFAULT_FIELD_WEIGHTS, FieldWeights, Posting


def _accumulate_postings(
    corpus_path: Path,
    records: Sequence[DocumentRecord],
    weights: FieldWeights,
    *,
    progress_every: int = 0,
) -> dict[str, dict[int, float]]:
    """term -> doc_id -> weighted tf (partial postings)."""
    acc: MutableMapping[str, dict[int, float]] = defaultdict(dict)
    t0 = time.perf_counter()

    def index_one(rec: DocumentRecord, page_content: str) -> None:
        for stem, w in iter_weighted_stems(page_content, weights):
            by_doc = acc[stem]
            by_doc[rec.doc_id] = by_doc.get(rec.doc_id, 0.0) + w

    if corpus_path.is_file() and corpus_path.suffix.lower() == ".zip":
        with zipfile.ZipFile(corpus_path, "r") as zf:
            for i, rec in enumerate(records):
                page = read_corpus_page_from_zip(zf, rec)
                index_one(rec, page.content)
                if progress_every and (i + 1) % progress_every == 0:
                    dt = time.perf_counter() - t0
                    print(
                        f"indexed {i + 1}/{len(records)} docs ({dt:.1f}s elapsed)",
                        flush=True,
                    )
    elif corpus_path.is_dir():
        for i, rec in enumerate(records):
            page = read_corpus_page(corpus_path, rec)
            index_one(rec, page.content)
            if progress_every and (i + 1) % progress_every == 0:
                dt = time.perf_counter() - t0
                print(
                    f"indexed {i + 1}/{len(records)} docs ({dt:.1f}s elapsed)",
                    flush=True,
                )
    else:
        raise ValueError(
            "corpus_path must be a directory or a .zip file: " + str(corpus_path)
        )

    return dict(acc)


def _finalize_postings(
    partial: Mapping[str, Mapping[int, float]],
) -> dict[str, list[Posting]]:
    """Convert sparse doc maps into sorted posting lists."""
    out: dict[str, list[Posting]] = {}
    for term, by_doc in partial.items():
        out[term] = sorted(
            (Posting(doc_id=d, tf=tf) for d, tf in by_doc.items()),
            key=lambda p: p.doc_id,
        )
    return out


def _inverted_index_to_jsonable(index: Mapping[str, Sequence[Posting]]) -> dict[str, Any]:
    return {
        "version": 1,
        "terms": {
            term: [p.to_jsonable() for p in plist]
            for term, plist in sorted(index.items())
        },
    }


def _save_inverted_index(index: Mapping[str, Sequence[Posting]], path: Path | str) -> None:
    """Write postings as compact UTF-8 JSON (no indent)."""
    p = Path(path)
    payload = _inverted_index_to_jsonable(index)
    p.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )


def build_index_files(
    corpus_path: Path | str,
    output_dir: Path | str,
    *,
    weights: FieldWeights = DEFAULT_FIELD_WEIGHTS,
    on_error: Literal["raise", "skip"] = "skip",
    progress_every: int = 500,
) -> tuple[list[DocumentRecord], dict[str, list[Posting]], list[tuple[str, str]]]:
    """
    Build ``documents.json`` and ``inverted_index.json`` under ``output_dir``.

    Returns ``(documents, inverted_index, document_table_failures)``.
    """
    root = Path(corpus_path)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    records, failures = build_document_table(root, on_error=on_error)
    if on_error == "raise" and failures:
        raise RuntimeError(f"unexpected failures with on_error=raise: {failures[:5]}")

    print(f"document table: {len(records)} docs ({len(failures)} skipped)", flush=True)
    partial = _accumulate_postings(
        root, records, weights, progress_every=progress_every
    )
    index = _finalize_postings(partial)

    save_document_table(records, out / "documents.json")
    _save_inverted_index(index, out / "inverted_index.json")

    return records, index, failures


def index_disk_footprint_kb(output_dir: Path | str) -> float:
    """Sum UTF-8 byte sizes of ``documents.json`` and ``inverted_index.json`` in KB."""
    base = Path(output_dir)
    total = 0
    for name in ("documents.json", "inverted_index.json"):
        p = base / name
        if p.is_file():
            total += p.stat().st_size
    return total / 1024.0


def format_m1_analytics_report(
    num_indexed_documents: int,
    num_unique_tokens: int,
    index_disk_size_kb: float,
) -> str:
    """
    Plain-text table for the Milestone 1 PDF (minimum required analytics).

    Copy the returned string into your report or run from the CLI after indexing.
    """
    lines = [
        "Milestone 1 - index analytics (minimum)",
        "",
        f"{'Metric':<40} {'Value'}",
        f"{'Number of indexed documents':<40} {num_indexed_documents}",
        f"{'Number of unique tokens (stemmed)':<40} {num_unique_tokens}",
        f"{'Total index size on disk (KB)':<40} {index_disk_size_kb:.2f}",
        "",
        "Index files: documents.json, inverted_index.json",
    ]
    return "\n".join(lines) + "\n"
