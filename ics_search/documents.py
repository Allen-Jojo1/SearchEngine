"""
Corpus document model (Milestone 1 — index construction).

Scan the developer corpus (extracted folder or ``.zip``), assign dense ``doc_id``
values in sorted path order, normalize URLs (strip fragments), and expose a
serializable document table plus helpers to reload page JSON.
"""

from __future__ import annotations

import json
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, Mapping, Sequence
from urllib.parse import urlparse, urlunparse


@dataclass(frozen=True, slots=True)
class DocumentRecord:
    """One indexed document: stable id, canonical URL, corpus-relative path."""

    doc_id: int
    url: str
    path: str
    encoding: str | None


@dataclass(frozen=True, slots=True)
class CorpusJsonPage:
    """Fields read from each corpus JSON object (plus ``doc_id`` at index time)."""

    url: str
    content: str
    encoding: str | None


def normalize_corpus_url(url: str) -> str:
    """
    Strip leading/trailing whitespace and remove the URL fragment (``#...``).

    Query string is preserved; only ``fragment`` is cleared, per assignment.
    """
    stripped = url.strip()
    if not stripped:
        raise ValueError("url is empty")
    parts = urlparse(stripped)
    return urlunparse(
        (parts.scheme, parts.netloc, parts.path, parts.params, parts.query, "")
    )


def load_corpus_json_page(data: Mapping[str, Any]) -> CorpusJsonPage:
    """Parse a corpus JSON dict into structured fields."""
    try:
        raw_url = data["url"]
        content = data["content"]
    except KeyError as exc:
        raise ValueError(f"missing required JSON key: {exc.args[0]}") from exc
    if not isinstance(raw_url, str) or not isinstance(content, str):
        raise ValueError("'url' and 'content' must be strings")
    enc = data.get("encoding")
    if enc is not None and not isinstance(enc, str):
        raise ValueError("'encoding' must be a string or null")
    return CorpusJsonPage(
        url=normalize_corpus_url(raw_url),
        content=content,
        encoding=enc,
    )


def _is_corpus_json_member(name: str) -> bool:
    return name.endswith(".json") and not name.endswith("/")


def _iter_sorted_json_relpaths_from_zip(zf: zipfile.ZipFile) -> list[str]:
    return sorted(n for n in zf.namelist() if _is_corpus_json_member(n))


def _iter_sorted_json_relpaths_from_dir(root: Path) -> list[str]:
    paths = sorted(p for p in root.rglob("*.json") if p.is_file())
    return [p.relative_to(root).as_posix() for p in paths]


def _read_json_text_from_zip(zf: zipfile.ZipFile, member: str) -> str:
    return zf.read(member).decode("utf-8")


def _read_json_text_from_dir(root: Path, rel_posix: str) -> str:
    rel = Path(*rel_posix.split("/")) if rel_posix else Path()
    path = root / rel
    return path.read_text(encoding="utf-8")


def _load_page_from_json_text(text: str) -> CorpusJsonPage:
    return load_corpus_json_page(json.loads(text))


def _parse_corpus_page_json_text(text: str, record: DocumentRecord) -> CorpusJsonPage:
    page = _load_page_from_json_text(text)
    if page.url != record.url:
        # Defensive: table should match file; mismatch means stale table or edits.
        raise ValueError(
            f"URL mismatch for {record.path!r}: table has {record.url!r}, file has {page.url!r}"
        )
    return page


def read_corpus_page_from_zip(zf: zipfile.ZipFile, record: DocumentRecord) -> CorpusJsonPage:
    """
    Like :func:`read_corpus_page`, but reads from an already-open ``ZipFile``.

    This avoids reopening the archive once per document during indexing.
    """
    text = _read_json_text_from_zip(zf, record.path)
    return _parse_corpus_page_json_text(text, record)


def read_corpus_page(corpus_path: Path, record: DocumentRecord) -> CorpusJsonPage:
    """
    Load and parse the JSON page for ``record`` from a corpus directory or zip.

    ``corpus_path`` must be the same root used when building ``record`` (folder
    containing ``DEV/...`` or the ``.zip`` file).
    """
    if corpus_path.is_dir():
        text = _read_json_text_from_dir(corpus_path, record.path)
        return _parse_corpus_page_json_text(text, record)
    if corpus_path.is_file() and corpus_path.suffix.lower() == ".zip":
        with zipfile.ZipFile(corpus_path, "r") as zf:
            return read_corpus_page_from_zip(zf, record)
    raise ValueError(
        "corpus_path must be a directory or a .zip file: " + str(corpus_path)
    )


def build_document_table(
    corpus_path: Path | str,
    *,
    on_error: Literal["raise", "skip"] = "raise",
) -> tuple[list[DocumentRecord], list[tuple[str, str]]]:
    """
    Walk the corpus and build ``DocumentRecord`` rows with contiguous ids.

    Returns ``(records, failures)`` where ``failures`` is a list of
    ``(relative_path, error_message)`` for entries skipped when ``on_error`` is
    ``\"skip\"``.
    """
    root = Path(corpus_path)
    failures: list[tuple[str, str]] = []

    records: list[DocumentRecord] = []
    next_id = 0

    if root.is_dir():
        rel_paths = _iter_sorted_json_relpaths_from_dir(root)
        for rel in rel_paths:
            try:
                text = _read_json_text_from_dir(root, rel)
                page = _load_page_from_json_text(text)
            except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
                msg = f"{type(exc).__name__}: {exc}"
                if on_error == "raise":
                    raise
                failures.append((rel, msg))
                continue

            records.append(
                DocumentRecord(
                    doc_id=next_id,
                    url=page.url,
                    path=rel,
                    encoding=page.encoding,
                )
            )
            next_id += 1
    elif root.is_file() and root.suffix.lower() == ".zip":
        with zipfile.ZipFile(root, "r") as zf:
            rel_paths = _iter_sorted_json_relpaths_from_zip(zf)
            for rel in rel_paths:
                try:
                    text = _read_json_text_from_zip(zf, rel)
                    page = _load_page_from_json_text(text)
                except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
                    msg = f"{type(exc).__name__}: {exc}"
                    if on_error == "raise":
                        raise
                    failures.append((rel, msg))
                    continue

                records.append(
                    DocumentRecord(
                        doc_id=next_id,
                        url=page.url,
                        path=rel,
                        encoding=page.encoding,
                    )
                )
                next_id += 1
    else:
        raise ValueError(
            "corpus_path must be a directory or a .zip file: " + str(root)
        )

    return records, failures


def document_records_to_jsonable(records: Sequence[DocumentRecord]) -> dict[str, Any]:
    """Serialize for a single JSON index sidecar file."""
    return {
        "version": 1,
        "documents": [
            {
                "doc_id": r.doc_id,
                "url": r.url,
                "path": r.path,
                "encoding": r.encoding,
            }
            for r in records
        ],
    }


def save_document_table(records: Sequence[DocumentRecord], path: Path | str) -> None:
    """Write the document table to ``path`` (UTF-8 JSON)."""
    out_path = Path(path)
    out_path.write_text(
        json.dumps(document_records_to_jsonable(records), ensure_ascii=False, indent=2)
        + "\n",
        encoding="utf-8",
    )
