"""CLI: Milestone 1 index construction — ``python -m ics_search corpus out_dir``."""

from __future__ import annotations

import argparse
from pathlib import Path

from ics_search.indexer import (
    build_index_files,
    format_m1_analytics_report,
    index_disk_footprint_kb,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Milestone 1: build inverted index JSON files from the ICS corpus.",
    )
    parser.add_argument(
        "corpus",
        type=Path,
        help="Path to developer corpus .zip or extracted folder",
    )
    parser.add_argument(
        "output_dir",
        type=Path,
        help="Directory for documents.json and inverted_index.json",
    )
    parser.add_argument(
        "--progress-every",
        type=int,
        default=500,
        metavar="N",
        help="Print progress every N documents (0 disables)",
    )
    args = parser.parse_args()

    records, index, _ = build_index_files(
        args.corpus,
        args.output_dir,
        progress_every=args.progress_every,
    )
    kb = index_disk_footprint_kb(args.output_dir)
    report = format_m1_analytics_report(
        num_indexed_documents=len(records),
        num_unique_tokens=len(index),
        index_disk_size_kb=kb,
    )
    print(report, end="", flush=True)


if __name__ == "__main__":
    main()
