# search_main.py
# When started, prompts the user for a search query
#  and returns top URLs

# search_main.py

import os
from search_engine import SearchEngine
import time


def main():
    index_path = os.path.join("partial_indexes", "final_index.jsonl")
    url_map_path = os.path.join("partial_indexes", "doc_id_to_url.json")
    alphabet_index_path = os.path.join("partial_indexes", "alphabet_index.json")

    search_engine = SearchEngine(
        index_path,
        url_map_path,
        alphabet_index_path
    )

    while True:
        query = input("Enter search query or q to quit: ").strip()

        if query.lower() == "q":
            print("Goodbye!")
            break

        if query == "":
            print("Please enter a query.")
            continue

        start_time = time.perf_counter()
        results = search_engine.search(query, top_k=5)
        end_time = time.perf_counter()

        print(f"\nTop 5 results ({int((end_time - start_time) * 1000)} ms):")

        if not results:
            print("No results found.")
        else:
            for number, url in enumerate(results, start=1):
                print(f"{number}. {url}")

        print()


if __name__ == "__main__":
    main()