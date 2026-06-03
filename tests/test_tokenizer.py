# test file for tokenizer using unittest

import os
import json
import tempfile
import unittest

from tokenizer import (
    tokenize_text,
    stem_token,
    tokenize_text_with_emphasis,
    tokenize_html,
    tokenize_file,
    tokenize_dataset
)


class TestTokenizer(unittest.TestCase):

    def test_tokenize_text(self):
        text = "I ate 2 tacos! The sauce was spicy_good."
        tokens = list(tokenize_text(text))

        self.assertEqual(
            tokens,
            ["i", "ate", "2", "tacos", "the", "sauce", "was", "spicy", "good"]
        )

    def test_stemming(self):
        tokens = ["running", "cooking", "dogs", "connected"]
        stemmed = []

        for token in tokens:
            stemmed.append(stem_token(token))

        self.assertIn("run", stemmed)
        self.assertIn("cook", stemmed)
        self.assertIn("dog", stemmed)
        self.assertIn("connect", stemmed)

    def test_tokenize_text_with_emphasis(self):
        result, position = list(tokenize_text_with_emphasis("running dogs", "bold", 0))

        self.assertIn(("run", "bold", 0), result)
        self.assertIn(("dog", "bold", 1), result)

    def test_tokenize_html(self):
        html = """
        <html>
            <head>
                <title>Cooking Dinner</title>
            </head>
            <body>
                <h1>Chicken Tacos</h1>
                <p>I am making 3 chicken tacos.</p>
                <strong>Very Spicy</strong>
            </body>
        </html>
        """

        tokens = list(tokenize_html(html))

        self.assertIn(("cook", "title", 0), tokens)
        self.assertIn(("dinner", "title", 1), tokens)

        self.assertIn(("chicken", "header", 2), tokens)
        self.assertIn(("taco", "header", 3), tokens)

        self.assertIn(("veri", "bold", 4), tokens)
        self.assertIn(("spici", "bold", 5), tokens)

        self.assertIn(("make", "none", 6), tokens)
        self.assertIn(("3", "none", 7), tokens)
        self.assertIn(("chicken", "none", 8), tokens)
        self.assertIn(("taco", "none", 9), tokens)

    def test_file_and_dataset(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = os.path.join(temp_dir, "sample_folder")
            os.makedirs(folder)

            file_path = os.path.join(folder, "page1.json")

            page = {
                "url": "https://example.com/my-page#section",
                "content": """
                    <html>
                        <head>
                            <title>My Grocery List</title>
                        </head>
                        <body>
                            <h1>Fresh Apples</h1>
                            <p>I need bananas today.</p>
                            <b>Buy Milk</b>
                            <a href="google.com">Google Here</a>
                        </body>
                    </html>
                """,
                "encoding": "utf-8"
            }

            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(page, f)

            result = tokenize_file(file_path)

            self.assertIsNotNone(result)

            url, token_iter = result
            tokens = list(token_iter)

            self.assertEqual(url, "https://example.com/my-page")

            self.assertIn(("groceri", "title", 1), tokens)
            self.assertIn(("list", "title", 2), tokens)

            self.assertIn(("fresh", "header", 3), tokens)
            self.assertIn(("appl", "header", 4), tokens)

            self.assertIn(("buy", "bold", 5), tokens)
            self.assertIn(("milk", "bold", 6), tokens)

            self.assertIn(("banana", "none", 7), tokens)
            self.assertIn(("today", "none", 8), tokens)

            self.assertIn(("googl", "none", 11), tokens)
            self.assertIn(("here", "none", 12), tokens)

            dataset_results = list(tokenize_dataset(temp_dir))

            self.assertEqual(len(dataset_results), 1)


if __name__ == "__main__":
    unittest.main()




