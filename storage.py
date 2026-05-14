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
        
        sorted_index = dict(sorted(inverted_index.items()))

        # Create a unique filename for each partial index
        file_path = os.path.join(self._index_dir,
            f"partial_index_{self._partial_index_count}.json"
        )
        # Write the sorted partial index to a JSON file
        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(sorted_index, file)

        # Save this file path & its count so we can merge it later
        self._partial_index_files.append(file_path)
        self._partial_index_count += 1

    
    def merge_partial_indexes(self, final_filename: str = "final_index.json") -> str:
        # Merges all partial index files into one final index file.
        pass

    def get_index_size_kb(self, file_path: str) -> float:
        # Returns the size of the index file on disk in KB.
        pass
    
    def get_unique_token_count(self, file_path: str) -> int:
        # Counts how many unique tokens are in the final index.
        pass
