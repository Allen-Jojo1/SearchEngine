# main.py

import argparse
import os

import analytics
from indexer import Indexer
from storage import Storage
from tokenizer import tokenize_dataset


def _attach_default_emphasis(document_iter):
    """
    Tokenizer yields (url, iterator of str). TokenProcessor expects (token, emphasis_type).
    Wrap each token as (token, 'none') until the tokenizer emits real emphasis tags.
    """
    for url, token_iter in document_iter:
        def pair_gen(tokens):
            for token in tokens:
                yield (token, "none")
        yield (url, pair_gen(token_iter))


def main():
    parser = argparse.ArgumentParser(
        description="Build inverted index from JSON dataset (Milestone 1 pipeline)."
    )
    parser.add_argument(
        "--data-dir",
        default="dataset",
        help="Folder of JSON pages (url + content fields).",
    )
    parser.add_argument(
        "--index-dir",
        default="partial_indexes",
        help="Where partial and final JSONL index files are written.",
    )
    parser.add_argument(
        "--postings-threshold",
        type=int,
        default=10000,
        help="In-memory postings before storage writes a partial index file.",
    )
    parser.add_argument(
        "--statistics",
        default="statistics.txt",
        help="Tab-separated stats written by the indexer finalize step.",
    )
    parser.add_argument(
        "--report",
        default="report.txt",
        help="Human-readable report from analytics (uses final index if present).",
    )
    args = parser.parse_args()

    if not os.path.isdir(args.data_dir):
        raise SystemExit("Data directory not found: %s" % args.data_dir)

    analytics_obj = analytics.AnalyticsTracker()
    storage_obj = Storage(args.postings_threshold, args.index_dir)
    indexer = Indexer(analytics_obj, storage_obj)

    doc_iter = tokenize_dataset(args.data_dir)
    indexer.process_full_document_iterator(_attach_default_emphasis(doc_iter))

    try:
        indexer.finalize(args.statistics)
    except (IndexError, OSError) as err:
        print("Warning during finalize (no index files or merge issue): %s" % err)

    final_path = os.path.join(args.index_dir, "final_index.jsonl")
    if os.path.isfile(final_path):
        analytics_obj.set_unique_token_amount(
            storage_obj.get_unique_token_count(final_path)
        )
        analytics_obj.calculate_index_size_kb(final_path)

    analytics_obj.write_report_txt(args.report)
    print("Done. Statistics: %s  Report: %s" % (args.statistics, args.report))


if __name__ == "__main__":
    main()
