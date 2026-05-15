# storage.py

import json
import os

class Storage:
    def __init__(self, postings_size_threshold: int,
                 index_dir: str):
        self._postings_size_threshold = postings_size_threshold     # Amount of postings before writing required
        self._index_dir = index_dir
        self._partial_index_count = 0
        self._partial_index_files = []
        os.makedirs(self._index_dir, exist_ok=True)

    def write_partial_index_to_disk(self, inverted_index: dict):
        # inverted_index = dict[str, list[posting_named_tuple]]
        #   where posting_named_tuple has data members:
        #       .doc_id -> int
        #       .frequency -> int
        #       .tfidf_score -> int
        if not inverted_index:
            return

        file_path = os.path.join(
            self._index_dir,
            f"partial_index_{self._partial_index_count}.jsonl"
        )

        with open(file_path, "w", encoding="utf-8") as file:
            for token, postings in sorted(inverted_index.items()):
                line = {
                    "token": token,
                    "postings": postings
                }
                file.write(json.dumps(line) + "\n")

        self._partial_index_files.append(file_path)
        self._partial_index_count += 1

    def posting_count(self, inverted_index):
        """How many (token, doc_id) postings are held in this in-memory inverted index."""
        total = 0
        for postings in inverted_index.values():
            total += len(postings)
        return total

    def flush_inverted_to_disk(self, inverted_index):
        """Write a non-empty inverted index as one partial file, then clear the dict in place."""
        if not inverted_index:
            return
        self.write_partial_index_to_disk(inverted_index)
        inverted_index.clear()

    def flush_if_threshold_reached(self, inverted_index):
        """Spill to disk when RAM posting count reaches postings_size_threshold."""
        if self.posting_count(inverted_index) >= self._postings_size_threshold:
            self.flush_inverted_to_disk(inverted_index)

    def partial_indexes_total_size_kb(self):
        """Sum on-disk size (KB) of all partial index files written so far."""
        total = 0.0
        for fp in self._partial_index_files:
            total += os.path.getsize(fp) / 1024.0
        return total

    def merge_partial_indexes(self, final_filename: str = "final_index.jsonl") -> str:
        # PROBLEM: Final file is not formatted to be processed by the search engine
        # Merges all partial index files into one final index file.
        
        final_path = os.path.join(self._index_dir, final_filename)

        with open(final_path, "w", encoding="utf-8") as final_file:
            for file_path in self._partial_index_files:
                with open(file_path, "r", encoding="utf-8") as partial_file:
                    for line in partial_file:
                        entry = json.loads(line)
                        final_file.write(json.dumps(entry) + "\n")

        return final_path

    def get_index_size_kb(self, file_path: str) -> float:
        # Returns the size of the index file on disk in KB.

        size_bytes = os.path.getsize(file_path)
        return size_bytes / 1024 #converting to kil byte
    
    def get_unique_token_count(self, file_path: str) -> int:
    # REFACTOR: Use unique hash values to save on memory
    # Counts unique tokens in a JSONL index file.

        unique_tokens = set()

        with open(file_path, "r", encoding="utf-8") as file:
            for line in file:
                entry = json.loads(line)
                unique_tokens.add(entry["token"])

        return len(unique_tokens)