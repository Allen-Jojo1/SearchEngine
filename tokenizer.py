# tokenizer.py

# Iterates through each JSON file in the dataset and returns: (url, token_iterator)
# Output format: Iterator[Tuple[str, Iterator[Tuple[str, str, int]]]]
# Each token tuple is now: (token, emphasis_type, position)

# Extra Credit Changes: Position & Anchor Words

from bs4 import (BeautifulSoup,
                 XMLParsedAsHTMLWarning,
                 MarkupResemblesLocatorWarning)  #includes requirements.txt for both
import json
from nltk.stem import PorterStemmer
import os
import re
from typing import Iterator, Tuple, Optional
from urllib.parse import urljoin
import warnings

# Ignore warning for dataset files that look like XML but are still okay to parse as HTML
warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
# Ignore warning for dataset content that looks like a URL instead of normal HTML
warnings.filterwarnings("ignore", category=MarkupResemblesLocatorWarning)

# Create one stemmer object that we reuse for every token
stemmer = PorterStemmer()


def stem_token(token: str) -> str:
    """Stem one token, removing its stem. Example: "running" -> "run"."""
    return stemmer.stem(token)


def _clean_url(url: str) -> str:
    """Removes the fragment part from a URL and returns the cleaned URL."""
    return url.split("#")[0]


# EXTRA CREDIT CHANGE START: Extracted anchor words (words containing hyperlinks) from all pages
def extract_anchor_words_from_page(page_url: str, html_content: str) -> dict[str, list[str]]:
    """Collect stemmed anchor text tokens keyed by target URL from one page."""
    anchor_words = {}

    # Parse HTML into soup object
    try:
        soup = BeautifulSoup(html_content, "html.parser")
    except Exception as error:
        print(f"Skipping anchor extraction for broken HTML: {error}")
        return anchor_words

    # Find all hyperlinks on the current page, and adds their entry of
    # (target_url -> list[anchor_tokens]) to the anchor_words dictionary.
    for anchor in soup.find_all("a"):
        href = anchor.get("href")
        anchor_text = anchor.get_text(" ", strip=True)

        if not href or not anchor_text:
            continue

        try:
            target_url = _clean_url(urljoin(page_url, href))
        except ValueError:
            continue

        if target_url not in anchor_words:
            anchor_words[target_url] = []

        for token in tokenize_text(anchor_text):
            anchor_words[target_url].append(stem_token(token))

    return anchor_words


def extract_anchor_words_from_directory(data_dir: str) -> dict[str, list[str]]:
    """Collect stemmed anchor text tokens keyed by target URL from all pages in given directory."""
    # First pass over the dataset: map target URL -> anchor text tokens from all linking pages
    anchor_words = {}

    # Counts how many JSON files we have checked so we can print progress
    file_count = 0

    # Walk through the dataset folder and all of its subfolders
    for root, dirs, files in os.walk(data_dir):
        for filename in files:
            # Skip anything that is not a JSON file
            if not filename.endswith(".json"):
                continue

            file_count += 1

            # Print progress every 500 files so it does not look stuck
            if file_count % 500 == 0:
                print(f"Collected anchor words from {file_count} files...")

            # Build the full path to the JSON file
            file_path = os.path.join(root, filename)

            try:
                # Open and load the JSON page
                with open(file_path, "r", encoding="utf-8") as file:
                    page = json.load(file)

                # Get this page's URL and HTML content
                page_url = page.get("url", "")
                content = page.get("content", "")

                # If the page is missing either one, skip it
                if not page_url or not content:
                    continue

                # Extract anchor text from this page
                # Result format: target_url -> list of stemmed anchor words
                page_anchors = extract_anchor_words_from_page(_clean_url(page_url), content)

                # Add this page's anchor words into the overall anchor_words dictionary
                for target_url, words in page_anchors.items():
                    if target_url not in anchor_words:
                        anchor_words[target_url] = []

                    # Add all anchor words pointing to this target URL
                    anchor_words[target_url].extend(words)

            except Exception as error:
                # If one file is broken, skip it instead of crashing the whole indexer
                print(f"Skipping anchor extraction for {file_path}: {error}")

    # Print final progress when the first pass is done
    print(f"Finished collecting anchor words from {file_count} files.")

    return anchor_words

# EXTRA CREDIT CHANGE END


def tokenize_text(text: str) -> Iterator[str]:
    """Given text, yields all alphanumeric words"""
    lower_text = text.lower()

    # "CS-121 is fun!" becomes "cs", "121", "is", "fun"....(finding every alphanumeric sequence shown)
    for match in re.finditer(r"[A-Za-z0-9]+", lower_text):
        # Yield one token at a time instead of storing all tokens in a list
        yield match.group()


# EXTRA CREDIT CHANGE: added position tracking to each token
def tokenize_text_with_emphasis(text: str,
                                emphasis_type: str,
                                start_position: int) -> Tuple[list[Tuple[str, str, int]], int]:
    """Turns text into tokens, preserving emphasis type and tracking position"""
    # Output format: tuple[list[tuple[stemmed_token, emphasis_type, token_position]], text_line_start_position]
    # Example: tuple[list[tuple["comput", "bold", 4], ...], 3]
    token_tuples = []
    position = start_position

    for token in tokenize_text(text):
        stemmed_token = stem_token(token)
        token_tuples.append((stemmed_token, emphasis_type, position))
        position += 1

    return token_tuples, position


# EXTRA CREDIT CHANGE START: tokenize_html now returns (token, emphasis_type, position),
#  tracking position for all tokens.
def tokenize_html(html_content: str) -> Iterator[Tuple[str, str, int]]:
    """Given HTML content, returns iterator of token info tuples, containing
    (token_text, emphasis_type, position)."""
    try:
        soup = BeautifulSoup(html_content, "html.parser")
    except Exception as error:
        print(f"Skipping broken HTML page: {error}")
        return

    # EXTRA CREDIT CHANGE: position counter for word positions
    position = 0

    # Title words are important
    for title_tag in soup.find_all("title"):
        title_text = title_tag.get_text(" ")
        # EXTRA CREDIT CHANGE: title tokens now include positions
        token_tuples, position = tokenize_text_with_emphasis(title_text, "title", position)
        yield from token_tuples

    # Header words are important
    for header_tag in soup.find_all(["h1", "h2", "h3"]):
        header_text = header_tag.get_text(" ")
        # EXTRA CREDIT CHANGE: header tokens now include positions
        token_tuples, position = tokenize_text_with_emphasis(header_text, "header", position)
        yield from token_tuples

    # Bold words are important
    for bold_tag in soup.find_all(["b", "strong"]):
        bold_text = bold_tag.get_text(" ")
        # EXTRA CREDIT CHANGE: bold tokens now include positions
        token_tuples, position = tokenize_text_with_emphasis(bold_text, "bold", position)
        yield from token_tuples

    # Reset position back to 0; we will only use normal text position for search for consistency
    position = 0

    # Normal visible text
    normal_text = soup.get_text(" ")
    # EXTRA CREDIT CHANGE: normal tokens now include positions
    token_tuples, position = tokenize_text_with_emphasis(normal_text, "none", position)
    yield from token_tuples

# EXTRA CREDIT CHANGE END


# EXTRA CREDIT CHANGE: token iterator now contains (token, emphasis_type, position)
def tokenize_file(file_path: str) -> Optional[Tuple[str, Iterator[Tuple[str, str, int]]]]:
    """Reads one JSON file using file path and returns: (url, token_iterator);
    should return None if the file is missing a URL or content"""

    try:
        # Convert json file into Python dictionary
        with open(file_path, "r", encoding="utf-8") as file:
            page = json.load(file)

        # Initialize URL and content from JSON file
        url = page.get("url", "")
        content = page.get("content", "")

        # If either is missing, skip this file
        if not url or not content:
            return None

        # Remove the fragment part of the URL..anything after #
        clean_url = _clean_url(url)

        # Convert this page's HTML content into stemmed tokens
        token_iterator = tokenize_html(content)

        # Return the URL and its token iterator
        return clean_url, token_iterator

    except Exception as error:
        # If the file is broken or unreadable, skip it instead of crashing.
        print(f"Skipping {file_path}: {error}")
        return None


# EXTRA CREDIT CHANGE: dataset iterator now yields token iterators with positions
def tokenize_dataset(data_dir: str) -> Iterator[Tuple[str, Iterator[Tuple[str, str, int]]]]:
    """Iterates through all JSON files in the dataset folder and
    returns an iterator containing token information for each page"""
    # Output format: Iterator[Tuple[page_url, Iterator[Tuple[token, emphasis_type, position]]]]

    # Walk through set folder and all subfolders
    for root, dirs, files in os.walk(data_dir):
        # dirs not used (os.walk handles subfolders automatically)
        for filename in files:
            if not filename.endswith(".json"):
                continue

            # Create the full path to the JSON file and tokenize file at path
            file_path = os.path.join(root, filename)
            result = tokenize_file(file_path)

            # If the file was valid, yield URL and token iterator
            if result is not None:
                yield result
