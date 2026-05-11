"""
Inverted-index posting schema (Milestone 1).

Each posting represents one stemmed token's aggregated presence in a single
document. For MS1 we store only (doc_id, tf). ``tf`` is a *weighted* term
frequency: each token occurrence contributes the weight of the region it was
extracted from (title, heading level, bold, or body). IDF is intentionally
omitted until a later milestone.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal, Mapping

Region = Literal["title", "h1", "h2", "h3", "bold", "body"]


@dataclass(frozen=True, slots=True)
class FieldWeights:
    """Per-occurrence multipliers by extraction region."""

    title: float = 3.0
    h1: float = 3.0
    h2: float = 2.0
    h3: float = 2.0
    bold: float = 2.0
    body: float = 1.0

    def weight_for(self, region: Region) -> float:
        """Return the weight for a logical region name."""
        return float(getattr(self, region))


DEFAULT_FIELD_WEIGHTS = FieldWeights()


@dataclass(frozen=True, slots=True)
class Posting:
    """
    One row in a token's posting list.

    - ``doc_id``: dense integer in ``[0, num_docs)`` (stable after indexing).
    - ``tf``: sum of region weights for every occurrence of the token in that
      document (not normalized by document length).
    """

    doc_id: int
    tf: float

    def __post_init__(self) -> None:
        if self.doc_id < 0:
            raise ValueError("doc_id must be non-negative")
        if self.tf < 0:
            raise ValueError("tf must be non-negative")

    def to_jsonable(self) -> dict[str, int | float]:
        """Serialize for JSON / sidecar index files."""
        return {"doc_id": self.doc_id, "tf": self.tf}

    @classmethod
    def from_jsonable(cls, data: Mapping[str, Any]) -> Posting:
        """Deserialize from ``to_jsonable`` output."""
        return cls(doc_id=int(data["doc_id"]), tf=float(data["tf"]))
