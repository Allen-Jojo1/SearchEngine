# indexer_main.py
# Constructs the index on start

import os

from analytics import AnalyticsTracker
from indexer import Indexer
from storage import Storage
from tokenizer import extract_anchor_words_from_directory, tokenize_dataset


def main():
    data_dir = 'dataset'
    index_dir = 'partial_indexes'
    postings_threshold = 1000000
    report_path = 'report.txt'

    if not os.path.isdir(data_dir):
        raise SystemExit("Data directory not found: %s" % data_dir)

    analytics_obj = AnalyticsTracker()                      # Track M1 analytics, like unique token count
    storage_obj = Storage(postings_threshold, index_dir)    # Write partial indexes to disk & merge them

    print('Collecting anchor words...')
    anchor_words = extract_anchor_words_from_directory(data_dir)

    indexer = Indexer(analytics_obj, storage_obj, anchor_words)  # Parses data & creates partial index

    doc_iter = tokenize_dataset(data_dir)
    print('Finished tokenization!')
    indexer.process_full_document_iterator(doc_iter)
    print('Finished indexing!')

    try:
        indexer.finalize()
    except (IndexError, OSError) as err:
        print("Warning during finalize (no index files or merge issue): %s" % err)

    final_path = os.path.join(index_dir, "final_index.jsonl")
    if os.path.isfile(final_path):
        analytics_obj.calculate_unique_token_count(final_path)
        analytics_obj.calculate_index_size_kb(final_path)

    analytics_obj.write_report_txt(report_path)
    print("Done. Report: %s" % report_path)


if __name__ == "__main__":
    main()
