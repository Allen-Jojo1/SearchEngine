"""
Milestone 1: lenient HTML parsing, region-weighted alphanumeric tokens, Porter stems.

Regions follow ``Region`` / ``FieldWeights``: each token occurrence is labeled
with the ancestor tag that yields the *largest* configured weight (so e.g.
text inside ``<h1><strong>...`` is treated as ``h1``, not ``bold``).
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from functools import lru_cache

from bs4 import BeautifulSoup, Comment, NavigableString, Tag
from nltk.stem import PorterStemmer

from ics_search.posting import DEFAULT_FIELD_WEIGHTS, FieldWeights, Region

_TOKEN_RE = re.compile(r"[A-Za-z0-9]+")

_stemmer = PorterStemmer()


def _tag_region(tag_name: str) -> Region | None:
    if tag_name == "title":
        return "title"
    if tag_name == "h1":
        return "h1"
    if tag_name == "h2":
        return "h2"
    if tag_name == "h3":
        return "h3"
    if tag_name in ("strong", "b"):
        return "bold"
    return None


def _skip_text_parent_chain(start: Tag | None) -> bool:
    cur: Tag | BeautifulSoup | None = start
    while cur is not None and isinstance(cur, Tag):
        if cur.name.lower() in ("script", "style", "noscript"):
            return True
        cur = cur.parent
    return False


def _effective_region(text_node: NavigableString, weights: FieldWeights) -> Region | None:
    parent = text_node.parent
    if parent is None or not isinstance(parent, Tag):
        return None
    if _skip_text_parent_chain(parent):
        return None

    best_w = weights.body
    best_region: Region = "body"
    cur: Tag | BeautifulSoup | None = parent
    while cur is not None and isinstance(cur, Tag):
        if cur.name.lower() in ("script", "style", "noscript"):
            return None
        r = _tag_region(cur.name.lower())
        if r is not None:
            w = weights.weight_for(r)
            if w > best_w:
                best_w = w
                best_region = r
        cur = cur.parent
    return best_region


def tokenize_alphanumeric(fragment: str) -> list[str]:
    """Return lowercase ASCII alphanumeric runs (assignment token definition)."""
    return [m.group(0).lower() for m in _TOKEN_RE.finditer(fragment)]


@lru_cache(maxsize=300_000)
def stem_token(token: str) -> str:
    """Porter stem a single lowercased token (cached for indexer throughput)."""
    if not token:
        return ""
    return _stemmer.stem(token)


def iter_weighted_stems(
    html: str,
    weights: FieldWeights = DEFAULT_FIELD_WEIGHTS,
) -> Iterator[tuple[str, float]]:
    """
    Yield ``(stem, weight)`` for each token occurrence in ``html``.

    ``html`` may be malformed; parsing uses ``lxml`` via BeautifulSoup. Plain
    text or minimal markup still yields ``body``-weighted tokens.
    """
    soup = BeautifulSoup(html or "", "lxml")

    for node in soup.descendants:
        if isinstance(node, Comment):
            continue
        if not isinstance(node, NavigableString):
            continue
        text = str(node)
        if not text or not text.strip():
            continue

        region = _effective_region(node, weights)
        if region is None:
            continue

        w = weights.weight_for(region)
        for raw in tokenize_alphanumeric(text):
            stem = stem_token(raw)
            if stem:
                yield stem, float(w)
