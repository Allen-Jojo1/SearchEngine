# storage.py

import json
import math
import os
from pathlib import Path


def is_alphanum(char: str) -> bool:
    return ("a" <= char <= "z") or ("0" <= char <= "9")


class Storage:
    def __init__(self, postings_size_threshold: int,
                 index_dir: str):
        self._postings_size_threshold = postings_size_threshold  # Amount of postings before writing required
        self._index_dir = index_dir     # Used as location for storing partial & merged indexes
        self._partial_index_count = 0   # Used for naming partial indexes
        self._merge_count = 0           # Used for naming merged indexes
        self._partial_index_files = []  # Used to keep track of indexes to merge
        os.makedirs(self._index_dir, exist_ok=True)

    #
    # Writing partial index
    #
    def write_partial_index_to_disk(self, inverted_index: dict):
        # inverted_index = dict[str, list[postings_dict]]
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
        """Returns the amount of (token, doc_id) postings that are held in this inverted index."""
        total = 0
        for postings in inverted_index.values():
            total += len(postings)
        return total

    def flush_if_threshold_reached(self, inverted_index):
        """Spill to disk when postings count reaches or surpasses postings_size_threshold."""
        if self.posting_count(inverted_index) >= self._postings_size_threshold:
            self.flush_inverted_to_disk(inverted_index)

    def flush_inverted_to_disk(self, inverted_index):
        """Write a non-empty inverted index as one partial file, then clear the dict in place."""
        if not inverted_index:
            return
        self.write_partial_index_to_disk(inverted_index)
        inverted_index.clear()

    def partial_indexes_total_size_kb(self):
        """Sum on-disk size (KB) of all partial index files written so far."""
        total = 0.0
        for fp in self._partial_index_files:
            total += os.path.getsize(fp) / 1024.0
        return total

    def get_partial_index_identifier(self, file_path: str) -> str:
        """
        Given file path, returns its identifier (number or number dash combination)
        """
        filename = os.path.basename(file_path)
        numbers = '0123456789'
        for char_index in range(len(filename)):
            if filename[char_index] in numbers:
                start_index = char_index
                break
        else:
            return ''

        for char_index in range(len(filename) - 1, -1, -1):
            if filename[char_index] in numbers:
                end_index = char_index
                break
        else:
            return ''

        return filename[start_index:end_index + 1]

    # EXTRA CREDIT CHANGE START: helper for merging postings from the same document
    def _merge_same_doc_postings(self, posting1: dict, posting2: dict) -> dict:
        positions1 = posting1.get("positions", [])  # Get the word positions from both postings.
        positions2 = posting2.get("positions", [])

        # If the same token appears in the same document across partial indexes,
        # combine the frequency, importance score, and word positions.
        return {
            "doc_id": posting1["doc_id"],
            "frequency": posting1.get("frequency", 0) + posting2.get("frequency", 0),
            "tfidf_score": posting1.get("tfidf_score", 0.0) + posting2.get("tfidf_score", 0.0),
            "positions": positions1 + positions2
        }
    # EXTRA CREDIT CHANGE END

    # EXTRA CREDIT CHANGE START: updated to merge positions safely
    def merge_two_entries(self, entry1: dict, entry2: dict) -> dict:
        """Given two postings of the same token, merges them into sorted order."""
        assert entry1['token'] == entry2['token']

        postings1 = entry1['postings']
        postings2 = entry2['postings']
        final_postings = []

        i = 0
        j = 0

        # Merge the two posting lists while keeping doc_id order.
        while i < len(postings1) and j < len(postings2):
            posting1 = postings1[i]
            posting2 = postings2[j]

            if posting1['doc_id'] < posting2['doc_id']:
                final_postings.append(posting1)
                i += 1

            elif posting2['doc_id'] < posting1['doc_id']:
                final_postings.append(posting2)
                j += 1

            else:
                # Same token and same doc_id, so merge frequency, score, and positions.
                final_postings.append(self._merge_same_doc_postings(posting1, posting2))
                i += 1
                j += 1

        # Add any leftover postings from the first list.
        while i < len(postings1):
            final_postings.append(postings1[i])
            i += 1

        # Add any leftover postings from the second list.
        while j < len(postings2):
            final_postings.append(postings2[j])
            j += 1

        return {'token': entry1['token'],
                'postings': final_postings}
    # EXTRA CREDIT CHANGE END

    def merge_two_partial_indexes(self, file_path1: str, file_path2: str) -> str:
        """
        Given two file paths, merges the partial indexes into new file
        and returns new file path
        """
        merged_path = os.path.join(
            self._index_dir,
            f"merged_index_{self._merge_count}.jsonl"
        )
        self._merge_count += 1
        line1 = None  # for file1's current line
        line2 = None  # for file2's current line

        with (open(merged_path, 'w', encoding='utf-8') as merged_file,
              open(file_path1, 'r', encoding='utf-8') as file1,
              open(file_path2, 'r', encoding='utf-8') as file2):
            while True:
                # Loop to capture one line from each partial index file, arranging them in sorted order,
                #   and merging any entry that shares the token name.
                if line1 is None:
                    line1 = file1.readline()
                    if line1 == '':
                        # Crash-prevention using empty dictionary placeholder
                        line1 = '{}'

                if line2 is None:
                    line2 = file2.readline()
                    if line2 == '':
                        line2 = '{}'

                if line1 == '{}' and line2 == '{}':
                    # EOF reached, exit loop
                    break

                entry1 = json.loads(line1)
                entry2 = json.loads(line2)

                if 'token' in entry1 and 'token' in entry2 and entry1['token'] == entry2['token']:
                    # Both lines exist and have same token; merge the two and write it in
                    merged_entry = self.merge_two_entries(entry1, entry2)
                    merged_file.write(json.dumps(merged_entry) + '\n')
                    line1, line2 = None, None

                elif (('token' not in entry2 and 'token' in entry1) or
                      ('token' in entry1 and entry1['token'] < entry2['token'])):
                    # entry1 comes first alphabetically or entry2 finished, write entry1 in
                    merged_file.write(json.dumps(entry1) + '\n')
                    line1 = None

                else:
                    # entry2 comes first alphabetically or entry1 finished, write it in
                    merged_file.write(json.dumps(entry2) + '\n')
                    line2 = None

        return merged_path

    def merge_all_partial_indexes(self, final_filename: str = "final_index.jsonl") -> str:
        # Merges all partial index files into one final index file.
        final_path = os.path.join(self._index_dir, final_filename)

        # Merge two partial indexes at one time
        file1 = None
        file2 = None
        with open(final_path, "w", encoding="utf-8") as final_file:
            while len(self._partial_index_files) > 1:
                # Iterate the list as a copy to allow mid-iteration modification
                for file_path in self._partial_index_files[:]:
                    # Fill in file1 and file2 buffers, then merge when both are full
                    if file1 is None:
                        file1 = file_path
                    elif file2 is None:
                        file2 = file_path

                    if file1 and file2:
                        print(f'Merging files: {file1} and {file2}')
                        self._partial_index_files.remove(file1)
                        self._partial_index_files.remove(file2)
                        self._partial_index_files.append(self.merge_two_partial_indexes(file1, file2))
                        file1 = None
                        file2 = None

                # Reset state after current iteration ends
                file1 = None
                file2 = None

            last_file_path = self._partial_index_files[0]
            with open(last_file_path, "r", encoding="utf-8") as last_file:
                for line in last_file:
                    entry = json.loads(line)
                    final_file.write(json.dumps(entry) + "\n")

        return final_path

    def delete_all_partial_index_files(self) -> None:
        partial_index_folder = Path(self._index_dir)
        for file in partial_index_folder.iterdir():
            if file.is_file() and (file.name.startswith('partial_index')
                                   or file.name.startswith('merged_index')):
                file.unlink()
                print(f'Removed partial index: {file.name}')

    # Writes a-z byte offsets (not character positions) into final_index.jsonl for search seeks.
    def write_alphabet_index(self, final_index_path: str) -> str:
        # Updated to handle 3-length multi-letters like "aab aac aad", with regular letters "a b c d" still
        # existing for number or special characters
        alphabet = "abcdefghijklmnopqrstuvwxyz1234567890"
        alphabet_offsets = dict()

        # Creates the empty buffers for each offset combination
        for letter in alphabet:
            # Crafts the a, b, c combinations
            alphabet_offsets[letter] = None
            for letter2 in alphabet:
                # Crafts the aa, ab, ac..., az, ba... combinations
                alphabet_offsets[letter + letter2] = None
                for letter3 in alphabet:
                    # Crafts the aaa, aab, aac..., aaz, baa... combinations
                    alphabet_offsets[letter + letter2 + letter3] = None

        # Fill in the empty buffers for each offset if available
        with open(final_index_path, "rb") as final_file:
            while True:
                byte_offset = final_file.tell()
                line = final_file.readline()
                if not line:
                    break

                token = json.loads(line.decode("utf-8")).get("token", "")
                if token:
                    char_base = ''
                    for i in range(min(3, len(token))):
                        # Loops until length 3 or token ends
                        current_char = token[i].lower()
                        if not is_alphanum(current_char):
                            break

                        if alphabet_offsets[char_base + current_char] is None:
                            alphabet_offsets[char_base + current_char] = byte_offset

                        char_base += current_char

        # Correct missing values to its previous neighbor value
        last_offset = 0
        for letter in alphabet:
            letter_base = letter
            if alphabet_offsets[letter_base] is None:
                alphabet_offsets[letter_base] = last_offset
            else:
                last_offset = alphabet_offsets[letter_base]

            for letter2 in alphabet:
                letter_base = letter + letter2
                if alphabet_offsets[letter_base] is None:
                    alphabet_offsets[letter_base] = last_offset
                else:
                    last_offset = alphabet_offsets[letter_base]

                for letter3 in alphabet:
                    letter_base = letter + letter2 + letter3
                    if alphabet_offsets[letter_base] is None:
                        alphabet_offsets[letter_base] = last_offset
                    else:
                        last_offset = alphabet_offsets[letter_base]

        alphabet_index_path = os.path.join(self._index_dir, "alphabet_index.json")
        with open(alphabet_index_path, "w", encoding="utf-8") as file:
            json.dump(alphabet_offsets, file)

        return alphabet_index_path

    # Saves the doc_id-to-URL map to disk so search can return URLs from posting doc_ids.
    def write_doc_id_to_url(self, doc_id_to_url_dict: dict) -> str:
        urls_by_doc_id = [None] * len(doc_id_to_url_dict)
        for doc_id, url in doc_id_to_url_dict.items():
            urls_by_doc_id[doc_id] = url

        file_path = os.path.join(self._index_dir, "doc_id_to_url.json")
        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(urls_by_doc_id, file)

        return file_path

    def write_doc_norms(self, final_index_path: str, total_docs: int) -> str:
        # Scan the final index once to compute each document's L2 norm (total distance).
        # norm(d) = sqrt( sum over all terms t in d of (weighted_tf(t,d) * idf(t))^2 )
        # where weighted_tf = tf + 0.1 * emphasis_weight, matching the dot-product formula in search.

        # Doc norms contains the sqrt() of all term tf-idf scores squared combined
        doc_sq_sums = {}

        with open(final_index_path, "r", encoding="utf-8") as f:
            for line in f:
                entry = json.loads(line)
                postings = entry.get("postings", [])
                df = len(postings)

                if df == 0 or total_docs == 0:
                    continue

                idf = math.log(total_docs / df)

                for posting in postings:
                    doc_id = posting["doc_id"]
                    tf = posting.get("frequency", 0)
                    importance = float(posting.get("tfidf_score", tf))
                    component = (tf + 0.1 * importance) * idf
                    doc_sq_sums[doc_id] = doc_sq_sums.get(doc_id, 0.0) + component * component

        doc_norms = {str(doc_id): math.sqrt(sq) for doc_id, sq in doc_sq_sums.items()}

        norms_path = os.path.join(self._index_dir, "doc_norms.json")
        with open(norms_path, "w", encoding="utf-8") as f:
            json.dump(doc_norms, f)

        return norms_path

    def get_index_size_kb(self, file_path: str) -> float:
        # Returns the size of the index file on disk in KB.

        size_bytes = os.path.getsize(file_path)
        return size_bytes / 1024  # converting to kilo byte

    def get_unique_token_count(self, file_path: str) -> int:
        # Counts unique tokens in a JSONL index file.

        unique_tokens = set()

        with open(file_path, "r", encoding="utf-8") as file:
            for line in file:
                entry = json.loads(line)
                unique_tokens.add(entry["token"])

        return len(unique_tokens)

