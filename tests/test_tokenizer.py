#test file for tokenizer

import os
import json
import tempfile

from tokenizer import (
    extract_text_from_html,
    tokenize_text,
    stem_tokens,
    tokenize_html,
    tokenize_file,
    tokenize_dataset
)


def test_text_from_html():
    html = "<h1>Hello world</h1><p>I made chicken today.</p>"
    text = extract_text_from_html(html)

    print("text:", text)

    assert "Hello world" in text
    assert "I made chicken today." in text


def test_tokenize_text():
    text = "I ate 2 tacos! The sauce was spicy_good."
    tokens = list(tokenize_text(text))

    print("tokens:", tokens)

    assert tokens == ["i", "ate", "2", "tacos", "the", "sauce", "was", "spicy", "good"]


def test_stemming():
    tokens = ["running", "cooking", "dogs", "connected"]
    stemmed = list(stem_tokens(iter(tokens)))

    print("stemmed:", stemmed)

    assert "run" in stemmed
    assert "cook" in stemmed
    assert "dog" in stemmed
    assert "connect" in stemmed


def test_tokenize_html():
    html = "<h1>Cooking Dinner Tonight</h1><p>I am making 3 chicken tacos.</p>"
    tokens = list(tokenize_html(html))

    print("html tokens:", tokens)

    assert "cook" in tokens
    assert "dinner" in tokens
    assert "tonight" in tokens
    assert "make" in tokens
    assert "3" in tokens
    assert "chicken" in tokens
    assert "taco" in tokens


def test_file_and_dataset():
    with tempfile.TemporaryDirectory() as temp_dir:
        folder = os.path.join(temp_dir, "sample_folder")
        os.makedirs(folder)

        file_path = os.path.join(folder, "page1.json")

        page = {
            "url": "https://example.com/my-page#section",
            "content": "<h1>My Grocery List</h1><p>I need apples and bananas.</p>",
            "encoding": "utf-8"
        }

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(page, f)

        result = tokenize_file(file_path)

        assert result is not None

        url, token_iter = result
        tokens = list(token_iter)

        print("url:", url)
        print("file tokens:", tokens)

        assert url == "https://example.com/my-page"
        assert "groceri" in tokens
        assert "list" in tokens
        assert "appl" in tokens
        assert "banana" in tokens

        dataset_results = list(tokenize_dataset(temp_dir))

        print("dataset results:", dataset_results)

        assert len(dataset_results) == 1


def run_tests():
    test_text_from_html()
    test_tokenize_text()
    test_stemming()
    test_tokenize_html()
    test_file_and_dataset()

    print("all tokenizer tests passed")


if __name__ == "__main__":
    run_tests()
