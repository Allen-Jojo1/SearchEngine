# search_engine.py
# Contains the SearchEngine class required for search_main.py

# Extra credit: uses word positions from postings to boost documents where query terms appear close together

import json
import math
import os
import re
import time

from nltk.stem import PorterStemmer

from storage import is_alphanum


class SearchEngine:
    def __init__(self, index_path: str, url_map_path: str, alphabet_index_path: str):
        # final_index.jsonl stores tokens and their postings
        self.index_path = index_path

        # doc_id_to_url.json stores URLs by doc_id
        # In our storage.py, this is saved as a list
        self.url_map_path = url_map_path

        # alphabet_index.json stores byte offsets for each starting letter
        self.alphabet_index_path = alphabet_index_path

        self.stemmer = PorterStemmer()

        # Load doc_id -> URL list
        self.urls_by_doc_id = self._load_url_map()

        # Total number of documents, used for IDF calculation
        self.total_docs = len(self.urls_by_doc_id)

        # Load alphabet offsets for faster lookup
        self.alphabet_offsets = self._load_alphabet_index()

        # Load per-document L2 norms for cosine similarity
        self.doc_norms = self._load_doc_norms()

    def _load_url_map(self) -> dict:
        """Returns the loaded URL to document ID map from file."""
        # Loads doc_id_to_url.json
        # This file is a list where urls_by_doc_id[doc_id] gives the URL
        with open(self.url_map_path, "r", encoding="utf-8") as file:
            return json.load(file)

    def _load_doc_norms(self) -> dict:
        """Returns the loaded document ID to normalization score map from file."""
        norms_path = os.path.join(os.path.dirname(self.index_path), "doc_norms.json")
        if not os.path.isfile(norms_path):
            print("Warning: doc_norms.json not found — rebuild the index to enable cosine similarity.")
            return {}
        with open(norms_path, "r", encoding="utf-8") as file:
            raw = json.load(file)
        return {int(k): v for k, v in raw.items()}

    def _load_alphabet_index(self) -> dict:
        """Returns the loaded alphabet to file position map from file."""
        # Loads alphabet_index.json if it exists
        # If it does not exist, we return an empty dictionary and search from the start
        if not os.path.isfile(self.alphabet_index_path):
            return {}

        with open(self.alphabet_index_path, "r", encoding="utf-8") as file:
            return json.load(file)

    def _tokenize_query(self, query: str) -> list[str]:
        """Returns a list of all stemmed tokens from the given query."""
        # Find all alphanumeric sequences and lowercase them
        raw_tokens = re.findall(r"[A-Za-z0-9]+", query.lower())

        # Stem each query token so it matches the index
        stemmed_tokens = []

        for token in raw_tokens:
            stemmed_tokens.append(self.stemmer.stem(token))

        return stemmed_tokens

    def _get_start_offset(self, token: str) -> int:
        """Returns the starting offset into the index file for a given token."""
        # Uses alphabet_index.json to decide where to start reading final_index.jsonl
        # If token starts with alphanumeric characters, start at that base's byte offset
        # If not, start from the beginning

        if not token:
            return 0

        max_token_base_size = 3         # Alphabet supports up to 3 starting characters
        start_chars = token[:min(len(token), max_token_base_size)]

        # Check for non-alphabet characters and use only alphabet character base
        max_position = 0
        for char in start_chars:
            if not is_alphanum(char):
                break
            else:
                max_position += 1

        return int(self.alphabet_offsets.get(start_chars[:max_position], 0))


    def _find_postings_for_token(self, target_token: str):
        """Returns the postings list associated with the given token."""
        # Finds the posting list for one token
        # A posting list tells us which docs contain the token

        start_offset = self._get_start_offset(target_token)

        with open(self.index_path, "rb") as file:
            file.seek(start_offset)
            count = 0
            while True:
                line = file.readline()
                count += 1

                if not line:
                    break

                try:
                    entry = json.loads(line.decode("utf-8"))
                except json.JSONDecodeError:
                    continue

                # Skip malformed lines.
                if (not isinstance(entry, dict) or
                    "token" not in entry or
                    "postings" not in entry):
                    continue

                current_token = entry["token"]

                # Found the target token.
                if current_token == target_token:
                    # print(f'Found posting {target_token} at line: {count}')
                    return entry["postings"]

                # Since final_index.jsonl is sorted alphabetically,
                # if we passed the target token, we can stop looking
                if current_token > target_token:
                    break

        return []


    def _doc_id_to_url(self, doc_id: int):
        """Converts doc_id into URL using the URL list."""
      
        if doc_id < 0 or doc_id >= len(self.urls_by_doc_id):
            return None

        return self.urls_by_doc_id[doc_id]


    def _remove_duplicate_query_tokens(self, query_tokens: list) -> list[str]:
        """Remove duplicate query tokens from given list, while keeping order."""
        unique_query_tokens = []
        seen_tokens = set()

        for token in query_tokens:
            if token not in seen_tokens:
                unique_query_tokens.append(token)
                seen_tokens.add(token)

        return unique_query_tokens

    # EXTRA CREDIT CHANGE START: use word positions to boost close query terms
    def _minimum_position_distance(self, positions1: list[int], positions2: list[int]) -> int:
        """Given two position lists for two different terms, returns minimum
        distance between these terms (assumed to be adjacent)."""
        # If either token has no positions, we cannot calculate distance.
        if not positions1 or not positions2:
            return None

        # Sort positions so we can compare them efficiently.
        positions1 = sorted(positions1)
        positions2 = sorted(positions2)

        i = 0
        j = 0
        best_distance = None

        # Walk through both position lists to find the closest pair.
        while i < len(positions1) and j < len(positions2):
            distance = abs(positions1[i] - positions2[j])

            if best_distance is None or distance < best_distance:
                best_distance = distance

            # Move the pointer with the smaller position.
            if positions1[i] < positions2[j]:
                i += 1
            else:
                j += 1

        return best_distance


    def _proximity_boost(self, doc_id, posting_dicts):
        """Returns a proximity bonus score, given the doc id of the document
        and the posting dictionaries that contain the word positions."""
        # Proximity only matters for multi-word queries.
        if len(posting_dicts) < 2:
            return 0.0

        total_boost = 0.0

        # Compare neighboring query terms, like "machine" then "learning".
        for i in range(len(posting_dicts) - 1):
            token1, doc_dict1 = posting_dicts[i]
            token2, doc_dict2 = posting_dicts[i + 1]

            values1 = doc_dict1.get(doc_id)
            values2 = doc_dict2.get(doc_id)

            if values1 is None or values2 is None:
                continue

            positions1 = values1.get("positions", [])
            positions2 = values2.get("positions", [])

            # Find how close the two query terms appear in this document.
            min_distance = self._minimum_position_distance(positions1, positions2)

            if min_distance is None:
                continue

            # Bigger boost if the query terms are right next to each other.
            if min_distance == 1:
                total_boost += 2.0
            elif min_distance <= 3:
                total_boost += 1.0
            elif min_distance <= 10:
                total_boost += 0.5

        return total_boost
    # EXTRA CREDIT CHANGE END

        # EXTRA CREDIT CHANGE: postings now include positions
    def _postings_to_doc_dict(self, postings: list[dict]) -> dict:
        """Converts given postings list back to a postings dictionary,
        merging any duplicate doc id entries."""
        # Converts postings list into:
        # doc_id -> {"frequency": frequency, "importance": importance_score, "positions": positions}
        #
        # frequency is used for TF.

        doc_dict = {}

        for posting in postings:
            doc_id = int(posting["doc_id"])
            frequency = int(posting.get("frequency", 0))

            # If tfidf_score exists, use it as an importance boost
            # If not, fall back to frequency
            importance = float(posting.get("tfidf_score", frequency))
            positions = posting.get("positions", [])

            if doc_id not in doc_dict:
                doc_dict[doc_id] = {
                    "frequency": 0,
                    "importance": 0.0,
                    "positions": []
                }

            doc_dict[doc_id]["frequency"] += frequency
            doc_dict[doc_id]["importance"] += importance
            doc_dict[doc_id]["positions"].extend(positions)

        return doc_dict

    def _gather_all_posting_dicts(self, tokens: list[str]) -> list[tuple[str, dict]]:
        """Given a list of tokens, returns a list of corresponding token to posting dictionaries."""
        posting_dicts = []
        for token in tokens:
            posting_find_start = time.perf_counter()
            postings = self._find_postings_for_token(token)
            # print(f'{token} - Finding postings: {int((time.perf_counter() - posting_find_start) * 1000)}')

            if not postings:
                # Token missing from index entirely — skip it for ranked union,
                # and note we can't do a full AND anymore
                continue

            doc_dict = self._postings_to_doc_dict(postings)
            posting_dicts.append((token, doc_dict))

        return posting_dicts

    def _perform_boolean_and_retrieval(self, posting_dicts: list[tuple[str, dict]]) -> set[int]:
        """Given the list of all postings, returns a set of document IDs that
        fulfill the boolean AND query."""
        shortest_index = 0
        shortest_posting = len(posting_dicts[0][1])
        for i, (token, doc_dict) in enumerate(posting_dicts):
            if len(doc_dict) < shortest_posting:
                shortest_posting = len(doc_dict)
                shortest_index = i

        common_doc_ids = set(posting_dicts[shortest_index][1].keys())
        for i, (token, doc_dict) in enumerate(posting_dicts):
            if i == shortest_index:
                continue
            common_doc_ids = common_doc_ids.intersection(doc_dict.keys())
            if not common_doc_ids:
                break

        return common_doc_ids

    def _perform_boolean_or_retrieval(self, posting_dicts: list[tuple[str, dict]]) -> set[int]:
        """Given the list of all postings, returns a set of document IDs that
        fulfill the boolean OR query."""
        all_doc_ids = set()
        for token, doc_dict in posting_dicts:
            all_doc_ids.update(doc_dict.keys())

        # Cap fallback candidates to avoid scoring too many docs on common words.
        MAX_FALLBACK_DOCS = 10000
        if len(all_doc_ids) > MAX_FALLBACK_DOCS:
            all_doc_ids = set()
            sorted_by_rarity = sorted(posting_dicts, key=lambda x: len(x[1]))
            for token, doc_dict in sorted_by_rarity:
                all_doc_ids.update(doc_dict.keys())
                if len(all_doc_ids) >= MAX_FALLBACK_DOCS:
                    break
        return all_doc_ids


    def _score_results(self, candidate_doc_ids: list[int],
                       posting_dicts: list[tuple[str, dict]],
                       idf_by_token: dict,
                       using_fallback: bool,
                       query_norm: float) -> list[tuple[str, float]]:
        """Scores each document based on tf-idf scores and cosine similarity."""
        scored_results = []

        for doc_id in candidate_doc_ids:
            dot_product = 0.0
            terms_matched = 0

            for token, doc_dict in posting_dicts:
                values = doc_dict.get(doc_id)

                if values is None:
                    continue

                terms_matched += 1
                tf = values["frequency"]
                importance = values["importance"]
                idf = idf_by_token[token]

                # Document vector component: (weighted_tf) * idf
                # Dot product contribution: query_component(idf) * doc_component(weighted_tf * idf)
                weighted_tf = tf + 0.1 * importance
                dot_product += weighted_tf * (idf ** 2)

            # Document L2 norm (pre-computed over all terms in the doc at index time)
            doc_norm = self.doc_norms.get(doc_id, 1.0)

            denominator = query_norm * doc_norm
            score = dot_product / denominator if denominator > 0.0 else 0.0

            # In fallback mode, penalize documents that are missing query terms
            # so full-match docs still outrank partial-match docs
            if using_fallback:
                coverage = terms_matched / len(posting_dicts)
                score *= coverage

            # EXTRA CREDIT CHANGE START: add proximity boost from word positions
            # This helps phrase-like queries rank higher when the words appear close together
            score += self._proximity_boost(doc_id, posting_dicts)
            # EXTRA CREDIT CHANGE END

            url = self._doc_id_to_url(doc_id)

            if url:
                scored_results.append((url, score))

        return scored_results


    def search_with_scores(self, query: str, top_k: int = 5) -> list[tuple[str, float]]:
        """Given a query and a top-k number of results, returns a list of
        the resulting URLs and their scores."""
        # Main retrieval function.
        # Returns a list of:
        #   [(url, score), ...]
        # Tier 1: tries boolean AND (all terms must appear)
        # Tier 2: if fewer than top_k results, falls back to ranked union (partial matches allowed)

        # Step 1: Process query tokens
        query_tokens = self._tokenize_query(query)
        if not query_tokens:
            return []

        unique_query_tokens = self._remove_duplicate_query_tokens(query_tokens)

        # Step 2: Gather postings for those query tokens
        posting_start = time.perf_counter()
        posting_dicts = self._gather_all_posting_dicts(unique_query_tokens)
        if not posting_dicts:
            return []

        posting_end = time.perf_counter()
        # print(f'Finding postings: {int((posting_end - posting_start) * 1000)} ms')

        # Step 3: Perform boolean AND retrieval first
        common_doc_ids = self._perform_boolean_and_retrieval(posting_dicts)

        # Step 4: Add on results for boolean OR retrieval if not enough results
        if len(common_doc_ids) < top_k:
            all_doc_ids = self._perform_boolean_or_retrieval(posting_dicts)
            candidate_doc_ids = all_doc_ids
            using_fallback = True
        else:
            candidate_doc_ids = common_doc_ids
            using_fallback = False

        # Step 5: Pre-compute IDF for each query token (df = number of docs containing it)
        idf_by_token = {}
        for token, doc_dict in posting_dicts:
            df = len(doc_dict)
            idf_by_token[token] = math.log(self.total_docs / df) if df > 0 else 0.0

        # Step 6: Calculate L2 norm for query: sqrt( sum(idf^2) ) over unique query terms
        query_norm = math.sqrt(sum(idf ** 2 for idf in idf_by_token.values()))

        # Step 7: Calculate the scores of each document
        scored_results = self._score_results(candidate_doc_ids,
                                             posting_dicts,
                                             idf_by_token,
                                             using_fallback,
                                             query_norm)

        scoring_end = time.perf_counter()
        # print(f'Scoring results: {int((scoring_end - posting_end) * 1000)} ms')

        # Sort by highest score
        # If scores tie, sort alphabetically by URL
        scored_results.sort(key=lambda result: (-result[1], result[0]))
        sorting_end = time.perf_counter()
        # print(f'Sorting all results: {int((sorting_end - scoring_end) * 1000)} ms')

        return scored_results[:top_k]

    def search(self, query: str, top_k: int = 5):
        """Performs the search and removes the resulting scores."""
        # search_main.py expects this function to return only URLs
        # So we call search_with_scores and remove the scores

        scored_results = self.search_with_scores(query, top_k)

        return [url for url, score in scored_results]
