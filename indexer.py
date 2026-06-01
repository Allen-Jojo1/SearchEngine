# indexer.py

# Handles creating inverted index, using
#   tokenizer's output to get the tokens of a document
#   token_processor.py to parse the tokens into a frequency/scoring dictionary
#   storage's storage_obj to store the inverted index to disk
#   analytics's analytics_obj to track the statistics for report
#

import token_processor



class Indexer:
    def __init__(self, analytics_obj, storage_obj, anchor_words=None):
        self._doc_id_to_url_dict = dict()
        self._unique_url_hash_set = set()
        self._next_doc_id = 0

        # Changed: postings are dicts (doc_id, frequency, tfidf_score) so storage can json.dump them directly.
        self._inverted_index = dict()   # token -> list of posting dicts (JSON-friendly)
        self._analytics_obj = analytics_obj
        self._storage_obj = storage_obj
        self._token_processor = token_processor.TokenProcessor()
        self._anchor_words = anchor_words or {}
        # Added: remember every token seen so unique_tokens in statistics stays correct after partial flushes.


    def process_full_document_iterator(self, doc_iter):
        # Essentially the main() of this class
        for (url, token_iter) in doc_iter:
            self._analytics_obj.increment_doc_amount()
            self._process_single_document(url, token_iter)
            print(f'Finished processing document URL: {url}')

    # Added: flush last in-memory chunk via storage then write statistics.txt
    # (intended to be called once from main).
    def finalize(self):
        self._storage_obj.flush_inverted_to_disk(self._inverted_index)

        final_path = self._storage_obj.merge_all_partial_indexes()
        self._storage_obj.delete_all_partial_index_files()

        self._storage_obj.write_alphabet_index(final_path)

        # Saves the doc_id-to-URL map to disk so search can return URLs from posting doc_ids.
        self._storage_obj.write_doc_id_to_url(self._doc_id_to_url_dict)

        # Pre-compute per-document L2 norms for cosine similarity scoring at query time.
        self._storage_obj.write_doc_norms(final_path, len(self._doc_id_to_url_dict))


    # Added: insert or merge one posting per (token, doc_id).
    def _upsert_posting(self, token, doc_id, freq, tfidf_score):
        lst = self._inverted_index.get(token)
        row = {"doc_id": doc_id, "frequency": freq,
               "tfidf_score": tfidf_score
               }
        if lst is None:
            self._inverted_index[token] = [row]
            return
        for i, old in enumerate(lst):
            if old["doc_id"] == doc_id:
                lst[i] = {
                    "doc_id": doc_id,
                    "frequency": old["frequency"] + freq,
                    "tfidf_score": old.get("tfidf_score", 0.0) + tfidf_score,
                }
                return
        lst.append(row)

    def _merge_anchor_words(self, token_score_dict: dict, url: str) -> None:
        # Add anchor text from other pages that link to this URL into the document's tokens.
        for word in self._anchor_words.get(url, []):
            if word not in token_score_dict:
                token_score_dict[word] = [0, 0]

            token_score_dict[word][0] += 1
            token_score_dict[word][1] += 1

    def _process_single_document(self, url: str, token_tuple_iter: 'iter(tuple(str, str))') -> None:
        doc_id = self._assign_url_doc_id_num(url)
        token_score_dict = self._token_processor.process_tokens(token_tuple_iter) or {}
        self._merge_anchor_words(token_score_dict, url)

        # Added: if process_tokens returns nothing (stub), skip instead of calling .items() on None.
        if not token_score_dict:
            return

        # Changed: Build inverted index postings from the score dict and maybe flush.
        for token, score in token_score_dict.items():
            frequency, tfidf_score = score
            if frequency <= 0:
                continue
            self._upsert_posting(token, doc_id, frequency, tfidf_score)

        self._storage_obj.flush_if_threshold_reached(self._inverted_index)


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
