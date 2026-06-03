# indexer.py

# Handles creating inverted index, using
#   tokenizer's output to get the tokens of a document
#   token_processor.py to parse the tokens into a frequency/scoring dictionary
#   storage's storage_obj to store the inverted index to disk
#   analytics's analytics_obj to track the statistics for report

# Extra credit: skips exact/near duplicate pages and stores word positions for retrieval

import hashlib
import token_processor


class Indexer:
    def __init__(self, analytics_obj, storage_obj, anchor_words=None):
        self._doc_id_to_url_dict = dict()
        self._unique_url_hash_set = set()
        self._next_doc_id = 0

        # Changed: postings are dicts (doc_id, frequency, tfidf_score) so storage can json.dump them directly.
        self._inverted_index = dict()  # token -> list of posting dicts (JSON-friendly)
        self._analytics_obj = analytics_obj
        self._storage_obj = storage_obj
        self._token_processor = token_processor.TokenProcessor()
        self._anchor_words = anchor_words or {}

        # EXTRA CREDIT CHANGE START: duplicate detection state

        # Stores hashes of pages we have already indexed
        # If another page has the same hash, it is an exact duplicate
        self._seen_exact_content_hashes = set()

        # Stores SimHash signatures in buckets which helps us find near-duplicate pages
        # without comparing against every page
        self._simhash_buckets = dict()

        # Maximum allowed Hamming distance for two SimHash signatures
        # to be considered near duplicates.
        self._near_duplicate_threshold = 1

        # Counters so we can report how many duplicate pages were skipped.
        self.exact_duplicate_count = 0
        self.near_duplicate_count = 0

        # EXTRA CREDIT CHANGE END

    def process_full_document_iterator(self, doc_iter):
        """Given an iterator of document tuples, processes them into inverted indexes."""
        # Essentially the main() of this class
        for (url, token_iter) in doc_iter:
            # EXTRA CREDIT CHANGE START: only count documents that are non-duplicates

            # _process_single_document now returns True if the page was indexed
            # and False if it was skipped because it was a duplicate or invalid
            indexed = self._process_single_document(url, token_iter)

            # Only increase document count if the document was actually indexed
            if indexed:
                self._analytics_obj.increment_doc_amount()
                print(f'Finished processing document URL: {url}')

            # EXTRA CREDIT CHANGE END

    def finalize(self):
        """Flush last in-memory inverted index and merge all indexes into
        final index via storage object then write statistics.txt."""
        self._storage_obj.flush_inverted_to_disk(self._inverted_index)

        # Merge all partial indexes into final index, then delete all remaining partial indexes.
        final_path = self._storage_obj.merge_all_partial_indexes()
        self._storage_obj.delete_all_partial_index_files()

        # Writes an alphabet index to save offsets for starting base of query words.
        self._storage_obj.write_alphabet_index(final_path)

        # Saves the doc_id-to-URL map to disk so search can return URLs from posting doc_ids.
        self._storage_obj.write_doc_id_to_url(self._doc_id_to_url_dict)

        # Pre-compute per-document L2 norms for cosine similarity scoring at query time.
        self._storage_obj.write_doc_norms(final_path, len(self._doc_id_to_url_dict))

        # EXTRA CREDIT CHANGE: print duplicate detection summary
        # These print statements help show that duplicate detection actually ran.
        print(f"Exact duplicate pages skipped: {self.exact_duplicate_count}")
        print(f"Near duplicate pages skipped: {self.near_duplicate_count}")

    # EXTRA CREDIT CHANGE START: exact and near duplicate detection helpers
    def _exact_content_hash(self, tokens_only) -> str:
        """Returns the hash value of a token list."""
        # Join all tokens into one normalized string
        # This makes pages with the same token sequence produce the same hash
        content_string = " ".join(tokens_only)

        # MD5 gives us a stable fingerprint for exact duplicate detection
        return hashlib.md5(content_string.encode("utf-8")).hexdigest()

    def _simhash(self, tokens_only: list) -> int:
        """Given an array of tokens, returns their simhash signature."""
        # SimHash creates a compact signature for the page
        # Similar pages should have similar signatures
        vector = [0] * 64

        for token in tokens_only:
            # Hash each token into a 64-bit-ish integer
            token_hash = hashlib.md5(token.encode("utf-8")).hexdigest()

            # Convert the first 16 hexadecimal (= 64 bits) characters into integer form.
            token_int = int(token_hash[:16], 16)

            # For each bit, add or subtract from the vector
            # This builds a fingerprint of the whole page
            for bit in range(64):
                if token_int & (1 << bit):
                    vector[bit] += 1
                else:
                    vector[bit] -= 1

        signature = 0

        # Convert the vector back into a 64-bit signature
        # Positive values become 1 bits, negative/zero values become 0 bits
        for bit in range(64):
            if vector[bit] > 0:
                signature |= (1 << bit)

        return signature

    def _hamming_distance(self, sig1: int, sig2: int) -> int:
        """Returns the hamming distance of two simhash signatures."""
        # Hamming distance counts how many bits are different
        # between two SimHash signatures
        return bin(sig1 ^ sig2).count("1")

    def _simhash_band_keys(self, signature: int) -> list[int]:
        """Split the 64-bit SimHash signature into 4 bands of 16 bits,
        returning a list of those bands."""
        # This lets us quickly find possible near duplicates
        band_keys = []

        for band in range(4):
            shift = band * 16

            # Keep only 16 bits for this band
            band_value = (signature >> shift) & 0xFFFF

            # Store both band number and band value so different bands do not mix
            band_keys.append((band, band_value))

        return band_keys

    def _is_near_duplicate(self, signature: int) -> bool:
        """Returns True if the given signature is a near-duplicate of
        pre-existing signatures."""
        # Find possible near-duplicate candidates using the SimHash buckets
        candidates = set()

        for band_key in self._simhash_band_keys(signature):
            if band_key in self._simhash_buckets:
                for existing_signature in self._simhash_buckets[band_key]:
                    candidates.add(existing_signature)

        # Compare against only the candidates from matching buckets
        for existing_signature in candidates:
            distance = self._hamming_distance(signature, existing_signature)

            # If the Hamming distance is small enough,
            # we treat the page as a near duplicate
            if distance <= self._near_duplicate_threshold:
                return True

        return False

    def _store_simhash_signature(self, signature: int) -> None:
        """Store this SimHash signature in every band bucket it belongs to."""
        # Future pages can use these buckets to find possible near duplicates
        for band_key in self._simhash_band_keys(signature):
            if band_key not in self._simhash_buckets:
                self._simhash_buckets[band_key] = []

            self._simhash_buckets[band_key].append(signature)

    def _tokens_only(self, token_tuples):
        """Given a list of token tuples, returns a list of only the tokens."""
        # token_tuples contains items like:
        # (token, emphasis_type, position)
        # For duplicate detection, we only care about the actual token text

        return [x for x, y, z in token_tuples]

    def _is_duplicate_page(self, token_tuples) -> bool:
        """Given token tuples, returns True if the document the token tuples
        represent is a duplicate of a previously-processed document."""
        # Convert token tuples into just a list of tokens
        tokens_only = self._tokens_only(token_tuples)

        # Empty pages should not be treated as duplicates
        if not tokens_only:
            return False

        # First check for exact duplicate pages using MD5 hash
        exact_hash = self._exact_content_hash(tokens_only)

        if exact_hash in self._seen_exact_content_hashes:
            self.exact_duplicate_count += 1
            return True

        # If it is not an exact duplicate, check for near duplicate using SimHash
        simhash_signature = self._simhash(tokens_only)

        if self._is_near_duplicate(simhash_signature):
            self.near_duplicate_count += 1
            return True

        # If the page is unique, store its exact hash and SimHash signature
        self._seen_exact_content_hashes.add(exact_hash)
        self._store_simhash_signature(simhash_signature)

        return False

    # EXTRA CREDIT CHANGE END

    # EXTRA CREDIT CHANGE: posting now stores positions too
    def _upsert_posting(self, token, doc_id, freq, tfidf_score, positions=None):
        """Adds a new posting or updates an existing posting based
        on given posting information."""
        # Get the current posting list for this token, if it already exists.
        lst = self._inverted_index.get(token)

        if positions is None:
            positions = []

        # Create the posting for this token in this document.
        # positions tells us where the token appeared in the document.
        row = {"doc_id": doc_id, "frequency": freq,
               "tfidf_score": tfidf_score,
               "positions": positions
               }

        # If this token has never been seen before, start a new postings list.
        if lst is None:
            self._inverted_index[token] = [row]
            return

        # If this token already has a posting for the same document,
        # merge the frequency, score, and positions.
        for i, old in enumerate(lst):
            if old["doc_id"] == doc_id:
                old_positions = old.get("positions", [])

                lst[i] = {
                    "doc_id": doc_id,
                    "frequency": old["frequency"] + freq,
                    "tfidf_score": old.get("tfidf_score", 0.0) + tfidf_score,
                    "positions": old_positions + positions,
                }
                return

        # If this token exists but not for this document, add a new posting.
        lst.append(row)


    def _merge_anchor_words(self, token_score_dict: dict, url: str) -> None:
        """Add anchor text from other pages that link
        to this URL into the document's tokens."""
        for word in self._anchor_words.get(url, []):
            if word not in token_score_dict:
                # EXTRA CREDIT CHANGE: anchor words do not have real page positions
                token_score_dict[word] = [0, 0, []]

            token_score_dict[word][0] += 1
            token_score_dict[word][1] += 1


    def _process_single_document(self, url: str, token_tuple_iter: 'iter(tuple(str, str, int))') -> bool:
        """Given an iterator of token tuples, processes the token information
        into the inverted index."""
        # EXTRA CREDIT CHANGE: convert iterator to list for duplicate detection and position processing

        # token_tuple_iter is an iterator, so normally it can only be used once.
        # We convert it into a list so we can use it for duplicate detection first,
        # and then still pass it into token_processor afterward
        token_tuples = list(token_tuple_iter)

        # Skip the page if it is an exact duplicate or near duplicate
        if self._is_duplicate_page(token_tuples):
            print(f"Skipping duplicate or near-duplicate page: {url}")
            return False

        doc_id = self._assign_url_doc_id_num(url)
        token_score_dict = self._token_processor.process_tokens(iter(token_tuples)) or {}
        self._merge_anchor_words(token_score_dict, url)

        # Added: if process_tokens returns nothing (stub), skip instead of calling .items() on None.
        if not token_score_dict:
            return False

        # Changed: Build inverted index postings from the score dict
        # and flush if it surpasses size threshold.
        for token, score in token_score_dict.items():
            # EXTRA CREDIT CHANGE: score now includes positions

            # score format:
            # [frequency, tfidf_score/importance_score, positions]
            frequency, tfidf_score, positions = score

            if frequency <= 0:
                continue
            self._upsert_posting(token, doc_id, frequency, tfidf_score, positions)

        self._storage_obj.flush_if_threshold_reached(self._inverted_index)

        return True

    def _assign_url_doc_id_num(self, url: str) -> int:
        """Given a URL, returns its assigned document id."""
        try:
            self._check_duplicate_url(url)
        except ValueError as v:
            print(v)  # Print error to tell if dataset is flawed
            for doc_id, dict_url in self._doc_id_to_url_dict.items():
                # If not found existing in doc_id dictionary, continues & creates new entry.
                if dict_url == url:
                    return doc_id

        self._doc_id_to_url_dict[self._next_doc_id] = url
        self._next_doc_id += 1

        return self._next_doc_id - 1

    def _check_duplicate_url(self, url: str):
        """Raises ValueError if provided URL is a duplicate."""
        url_hash = hash(url)

        if url_hash not in self._unique_url_hash_set:
            self._unique_url_hash_set.add(url_hash)
        else:
            raise ValueError('Found duplicate URL: %s' % url)
