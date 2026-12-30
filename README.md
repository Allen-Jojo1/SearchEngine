# Information Retrieval Search Engine

A disk-based search engine built in Python for an Information Retrieval course project. The system indexes a large collection of web pages and supports ranked search using inverted indexing, TF-IDF/cosine similarity, duplicate detection, word-position indexing, proximity scoring, and a Flask web interface.

> Note: This was a group project. This fork is used to showcase my project experience and individual contributions.

## Features

* Built an inverted index over **38K+ web pages**
* Ranked results using **TF-IDF/cosine similarity**
* Used Boolean AND retrieval with Boolean OR fallback for partial matches
* Stored partial indexes as sorted **JSONL** files and merged them into a final disk-based index
* Added exact duplicate detection using **MD5 hashing**
* Added near-duplicate detection using **SimHash**, **Hamming distance**, and band-based candidate lookup
* Stored word positions and added proximity scoring for multi-word queries
* Built a Flask web interface to display top-ranked URLs with scores and response time

## Technologies Used

* Python
* Flask
* NLTK PorterStemmer
* JSON / JSONL
* HTML
* MD5
* SimHash
* Hamming distance

## Project Structure

```text
.
├── .gitignore                       # Files and folders Git should ignore
├── README.md                        # Project documentation
├── requirements.txt                 # Python dependencies needed to run the project
├── report.txt                       # Project report or indexing/search summary output
├── test_queries.txt                 # Sample queries used to test search result quality
├── indexer_main.py                  # Main entry point for running the indexing pipeline
├── search_main.py                   # Command-line entry point for running searches
├── rebuild_alphabet_main.py         # Rebuilds alphabet_index.json for faster token lookup
├── indexer.py                       # Builds the inverted index and handles duplicate detection
├── tokenizer.py                     # Tokenizes pages, stems terms, and tracks word positions
├── token_processor.py               # Processes token frequency, importance weights, and positions
├── storage.py                       # Writes partial indexes, merges index files, and saves helper files
├── search_engine.py                 # Handles query processing, retrieval, ranking, and proximity scoring
├── analytics.py                     # Reports index statistics such as document count, token count, and index size
├── web_app.py                       # Flask web interface for searching
└── partial_indexes/                 # Generated index and helper files
    ├── partial_index_*.jsonl        # Temporary partial indexes created during indexing
    ├── merged_index_*.jsonl         # Temporary merged indexes created during index merging
    ├── final_index.jsonl            # Final merged inverted index used by the search engine
    ├── doc_id_to_url.json           # Maps internal document IDs back to original URLs
    ├── alphabet_index.json          # Prefix-to-byte-offset map for faster lookup in final_index.jsonl
    └── doc_norms.json               # Precomputed document norms used for cosine similarity scoring
```
Note: The files inside partial_indexes/ are generated after running the indexing pipeline and may not be included in the repository if the index files are too large.


## How It Works

The search engine first tokenizes and stems each page, then builds an inverted index that maps each token to the documents where it appears. Each posting stores the document ID, term frequency, weighted importance score, and word positions.

To handle a large index, the program writes partial indexes to disk as sorted **JSONL** files. These files are later merged into one final index. JSONL is used because each token entry can be read and merged line by line without loading the entire index into memory.

When a user searches a query, the engine tokenizes and stems the query, finds matching postings, performs Boolean AND retrieval first, and falls back to Boolean OR retrieval if there are not enough full-match results. Candidate documents are ranked using TF-IDF/cosine similarity and proximity scoring.

## Extra Credit Features

### Duplicate Detection

Exact duplicates are detected using **MD5 hashing** of each page’s normalized token sequence. If a new page has the same hash as a previous page, it is skipped.

Near duplicates are detected using **SimHash**. Each page gets a 64-bit similarity signature, and signatures are compared using **Hamming distance**. To make this faster, signatures are split into bands so the system only compares likely near-duplicate candidates.

### Word Positions and Proximity Scoring

The index stores the positions where each token appears in a document. During search, the engine checks how close neighboring query terms appear.

For example, a document containing:

```text
machine learning
```

will receive a higher score than a document where `"machine"` and `"learning"` appear far apart.

The proximity boost uses:

```text
distance 1      → +2.0
distance <= 3   → +1.0
distance <= 10  → +0.5
more than 10    → no boost
```

## Flask Web Interface

The Flask app provides a simple browser-based search interface. Users enter a query, and the app displays the top 5 URLs with relevance scores and search time.

Example:

```text
http://127.0.0.1:5000/?q=machine+learning
```

## How to Run

### 1. Clone the repository

```bash
git clone https://github.com/yourusername/information-retrieval-search-engine.git
cd information-retrieval-search-engine
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

On Windows:

```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install flask nltk
```

### 4. Build the index

```bash
python3 indexer_main.py
```

### 5. Run the web app

```bash
python3 web_app.py
```

Then open:

```text
http://127.0.0.1:5000
```

## My Contributions

My main contributions included:

* Implementing search ranking with TF-IDF/cosine similarity and Boolean AND/OR retrieval
* Adding exact and near-duplicate detection using MD5, SimHash, and Hamming distance
* Extending the index to store word positions for proximity-based ranking
* Preserving word positions during partial index merging
* Building the Flask interface to display ranked search results

## Notes

This project was completed as part of a group Information Retrieval course project. This repository is used to demonstrate project experience and my individual technical contributions.
