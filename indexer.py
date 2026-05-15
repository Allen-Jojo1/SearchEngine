# indexer.py

# Handles creating inverted index, using
#   tokenizer's output to get the tokens of a document
#   token_processer.py to parse the tokens into a frequency/scoring dictionary
#   storage's storage_obj to store the inverted index to disk
#   analytics's analytics_obj to track the statistics for report
#

import token_processor


class Indexer:
    def __init__(self, analytics_obj, storage_obj):
        self._doc_id_to_url_dict = dict()
        self._unique_url_hash_set = set()
        self._next_doc_id = 0

        self._inverted_index = dict()   # token -> Postings object
        self._analytics_obj = analytics_obj
        self._storage_obj = storage_obj
        self._token_processor = token_processor.TokenProcessor()


    def process_full_document_iterator(self, doc_iter: 'document iterator') -> None:
        # Essentially the main() of this class
        for (url, token_iter) in doc_iter:
            self._analytics_obj.doc_amount += 1
            self._process_single_document(url, token_iter)


    def _process_single_document(self, url: str, token_tuple_iter: 'iter(tuple(str, str))') -> None:
        doc_id = self._assign_url_doc_id_num(url)
        token_score_dict = self._token_processor.process_tokens(token_tuple_iter)

        for token, score_tuple in token_score_dict.items():
            pass


    def _assign_url_doc_id_num(self, url) -> int:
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


    def _check_duplicate_url(self, url: str) -> None:
        url_hash = hash(url)

        if url_hash not in self._unique_url_hash_set:
            self._unique_url_hash_set.add(url_hash)
        else:
            raise ValueError(f'Found duplicate URL: {url}')