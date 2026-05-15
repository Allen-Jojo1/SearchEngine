# indexer.py

# Handles creating inverted index, using
#   tokenizer's output to get the tokens of a document
#   token_processor.py to parse the tokens into a frequency/scoring dictionary
#   storage's storage_obj to store the inverted index to disk
#   analytics's analytics_obj to track the statistics for report
#

# Added: import os for summing partial index file sizes (KB) in statistics.txt.
import os
import token_processor


# Added: map token_processor score values (int/tuple/dict) to one integer frequency per posting.
def _frequency_from_score(score):
    if score is None:
        return 0
    if isinstance(score, (int, float)):
        return int(score)
    if isinstance(score, (list, tuple)):
        if not score:
            return 0
        return int(score[0])
    if isinstance(score, dict):
        for key in ("frequency", "tf", "score", "count"):
            if key in score and score[key] is not None:
                return int(score[key])
        return 0
    return 1


class Indexer:
    def __init__(self, analytics_obj, storage_obj):
        self._doc_id_to_url_dict = dict()
        self._unique_url_hash_set = set()
        self._next_doc_id = 0

        # Changed: postings are dicts (doc_id, frequency, tfidf_score) so storage can json.dump them directly.
        self._inverted_index = dict()   # token -> list of posting dicts (JSON-friendly)
        self._analytics_obj = analytics_obj
        self._storage_obj = storage_obj
        self._token_processor = token_processor.TokenProcessor()
        # Added: remember every token seen so unique_tokens in statistics stays correct after partial flushes.
        self._all_tokens_seen = set()

    def process_full_document_iterator(self, doc_iter):
        # Essentially the main() of this class
        for (url, token_iter) in doc_iter:
            self._analytics_obj.doc_amount += 1
            self._process_single_document(url, token_iter)

    # Added: flush last in-memory chunk to disk then write statistics.txt (intended to be called once from main).
    def finalize(self, statistics_path="statistics.txt"):
        self._flush_inverted_to_disk()
        self._write_statistics(statistics_path)

    # Added: count (token, doc_id) postings in RAM to compare against storage postings_size_threshold.
    def _posting_count(self):
        total = 0
        for postings in self._inverted_index.values():
            total += len(postings)
        return total

    # Added: write current inverted index through storage then clear it (no-op if empty).
    def _flush_inverted_to_disk(self):
        if not self._inverted_index:
            return
        self._storage_obj.write_partial_index_to_disk(self._inverted_index)
        self._inverted_index = dict()

    # Added: spill a partial index via storage when RAM posting count reaches the configured threshold.
    def _maybe_flush(self):
        if self._posting_count() >= self._storage_obj._postings_size_threshold:
            self._flush_inverted_to_disk()

    # Added: insert or merge one posting per (token, doc_id) and record token for unique-token statistics.
    def _upsert_posting(self, token, doc_id, freq):
        self._all_tokens_seen.add(token)
        lst = self._inverted_index.get(token)
        row = {"doc_id": doc_id, "frequency": freq, "tfidf_score": 0.0}
        if lst is None:
            self._inverted_index[token] = [row]
            return
        for i, old in enumerate(lst):
            if old["doc_id"] == doc_id:
                lst[i] = {
                    "doc_id": doc_id,
                    "frequency": old["frequency"] + freq,
                    "tfidf_score": old.get("tfidf_score", 0.0),
                }
                return
        lst.append(row)

    def _process_single_document(self, url: str, token_tuple_iter: 'iter(tuple(str, str))') -> None:
        doc_id = self._assign_url_doc_id_num(url)
        token_score_dict = self._token_processor.process_tokens(token_tuple_iter)
        # Added: if process_tokens returns nothing (stub), skip instead of calling .items() on None.
        if not token_score_dict:
            return

        # Changed: replaced empty loop—build inverted index postings from the score dict and maybe flush.
        for token, score in token_score_dict.items():
            freq = _frequency_from_score(score)
            if freq <= 0:
                continue
            self._upsert_posting(token, doc_id, freq)

        self._maybe_flush()

    # Added: write statistics.txt (tab-separated) with doc count, unique tokens, and total KB of partial index files.
    def _write_statistics(self, path):
        docs = self._analytics_obj.doc_amount
        unique = len(self._all_tokens_seen)
        kb = 0.0
        files = getattr(self._storage_obj, "_partial_index_files", None) or []
        for fp in files:
            kb += os.path.getsize(fp) / 1024.0
        with open(path, "w", encoding="utf-8") as f:
            f.write("indexed_documents\t%d\n" % docs)
            f.write("unique_tokens\t%d\n" % unique)
            f.write("index_size_kb\t%.4f\n" % kb)

    def _assign_url_doc_id_num(self, url):
        try:
            self._check_duplicate_url(url)
        except ValueError as v:
            print(v)    # Print error to tell if dataset is flawed
            for doc_id, dict_url in self._doc_id_to_url_dict.items():
                if dict_url == url:
                    return doc_id

        self._doc_id_to_url_dict[self._next_doc_id] = url
        self._next_doc_id += 1

        return self._next_doc_id - 1

    def _check_duplicate_url(self, url):
        url_hash = hash(url)

        if url_hash not in self._unique_url_hash_set:
            self._unique_url_hash_set.add(url_hash)
        else:
            raise ValueError('Found duplicate URL: %s' % url)
