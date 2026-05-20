# indexer_main.py
# Constructs the index on start

import os

import analytics
from indexer import Indexer
from storage import Storage
from tokenizer import tokenize_dataset

def main():
    data_dir = 'dataset'
    index_dir = 'partial_indexes'
    postings_threshold = 10000
    statistics_path = 'statistics.txt'
    report_path = 'report.txt'

    if not os.path.isdir(data_dir):
        raise SystemExit("Data directory not found: %s" % data_dir)

    analytics_obj = analytics.AnalyticsTracker()
    storage_obj = Storage(postings_threshold, index_dir)
    indexer = Indexer(analytics_obj, storage_obj)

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
        analytics_obj.set_unique_token_amount(
            storage_obj.get_unique_token_count(final_path)
        )
        analytics_obj.calculate_index_size_kb(final_path)

    analytics_obj.write_report_txt(report_path)
    print("Done. Report: %s" % (report_path))


if __name__ == "__main__":
    main()
