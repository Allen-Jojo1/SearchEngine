import unittest
from search_engine import *


class MyTestCase(unittest.TestCase):
    def setUp(self):
        self.search_engine = SearchEngine('partial_indexes\\final_index.jsonl',
                                          'partial_indexes\\doc_id_to_url.json',
                                          'partial_indexes\\alphabet_index.json')

    def test_search_engine_returns_results_on_search(self):
        query1 = 'cristina lopes'
        query2 = 'machine learning'
        query3 = 'ACM'
        query4 = 'master of software engineering'

        # Assume SearchEngine.search(query: str) -> list[str]
        result1 = self.search_engine.search(query1)
        result2 = self.search_engine.search(query2)
        result3 = self.search_engine.search(query3)
        result4 = self.search_engine.search(query4)

        self.assertGreater(len(result1), 0)
        self.assertGreater(len(result2), 0)
        self.assertGreater(len(result3), 0)
        self.assertGreater(len(result4), 0)



if __name__ == '__main__':
    unittest.main()
