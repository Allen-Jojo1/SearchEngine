# storage.py


class Storage:
    def __init__(self, postings_size_threshold: int):
        self._postings_size_threshold = postings_size_threshold     # Amount of postings before writing required

    def write_partial_index_to_disk(self, inverted_index: dict):
        # inverted_index = dict[str, list[posting_named_tuple]]
        #   where posting_named_tuple has data members:
        #       .doc_id -> int
        #       .frequency -> int
        #       .tfidf_score -> int
        pass
