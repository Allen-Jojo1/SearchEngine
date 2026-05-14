# tokenizer.py
# Iterates through each JSON file in the dataset and returns: (url, token_iterator)
# Output format: Iterator[Tuple[str, Iterator[str]]] as said on structured document

import os
import json
import re
from typing import Iterator, Tuple, Optional

from bs4 import BeautifulSoup #includes requirements.txt for both
from nltk.stem import PorterStemmer


# Create one stemmer object that we reuse for every token
stemmer = PorterStemmer()


def extract_text_from_html(html_content: str) -> str: #Converts raw HTML into plain visible text
    #parses the HTML content
    soup = BeautifulSoup(html_content, "html.parser")
  
    return soup.get_text(" ")
    #should remove HTML tags and separates text with spaces


def tokenize_text(text: str) -> Iterator[str]: #Finds all alphanumeric tokens in the text
  
    lower_text = text.lower()
  
    # "CS-121 is fun!" becomes "cs", "121", "is", "fun"....(finding every alphanumeric sequence shown)
    for match in re.finditer(r"[A-Za-z0-9]+", lower_text):

        # Yield one token at a time instead of storing all tokens in a list
        yield match.group()


def stem_tokens(tokens: Iterator[str]) -> Iterator[str]: #Applies Porter stemming to each token

    for token in tokens:

        # Stem the token....ex: "running" becomes "run".
        yield stemmer.stem(token)


def tokenize_html(html_content: str) -> Iterator[str]: #Converts one page's HTML content into an iterator of stemmed tokens

    #Remove HTML tags and get plain text
    text = extract_text_from_html(html_content)

    #Break text into lowercase alphanumeric tokens
    tokens = tokenize_text(text)

    #Stem each one
    stemmed_tokens = stem_tokens(tokens)

    #Return the final token iterator
    return stemmed_tokens


def tokenize_file(file_path: str) -> Optional[Tuple[str, Iterator[str]]]:
    #Reads one JSON file and returns: (url, token_iterator)
    #should return None if the file is missing a URL or content

    try:
        with open(file_path, "r", encoding="utf-8") as file:

            #Load the JSON data into a Python dict
            page = json.load(file)

        #Get the URL field from the JSON file
        url = page.get("url", "")

        #Get the HTML content 
        content = page.get("content", "")

        #If eitheris missing, skip this file
        if not url or not content:
            return None

        #Remove the fragment part of the URL..anything after #
        clean_url = url.split("#")[0]

        #Convert this page's HTML content into stemmed tokens
        token_iterator = tokenize_html(content)

        #Return the URL and its token iterator
        return clean_url, token_iterator

    except Exception as error:
        #If the file is broken or unreadable, skip it instead of crashing.
        print(f"Skipping {file_path}: {error}")
        return None


def tokenize_dataset(data_dir: str) -> Iterator[Tuple[str, Iterator[str]]]: # Iterates through all JSON files in the dataset folder
    #walk through set folder and all subfolders
    for root, dirs, files in os.walk(data_dir):
            #dirs not used(os.walk handles subfolders auto)
        for filename in files:

            if not filename.endswith(".json"):
                continue

            #Create the full path to the JSON file
            file_path = os.path.join(root, filename)

            result = tokenize_file(file_path)

            #If the file was valid, yield URL and token iterator
            if result is not None:
                yield result





