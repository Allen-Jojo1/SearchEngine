import unittest

import analytics
from indexer import *
import storage

class IndexerTests(unittest.TestCase):
    def setUp(self):
        self.indexer = Indexer(analytics.AnalyticsTracker(),
                               storage.Storage(10000, 'sample_indexes'))


    def test_check_duplicate_url(self):
        self.indexer._check_duplicate_url('www.google.com')
        self.indexer._check_duplicate_url('www.youtube.com')
        self.indexer._check_duplicate_url('www.yahoo.com')

        with self.assertRaises(ValueError):
            self.indexer._check_duplicate_url('www.google.com')


    def test_assign_doc_id_to_url(self):
        self.assertEqual(0, self.indexer._assign_url_doc_id_num('www.google.com'))
        self.assertEqual(1, self.indexer._assign_url_doc_id_num('www.youtube.com'))
        self.assertEqual(2, self.indexer._assign_url_doc_id_num('www.yahoo.com'))
        self.assertEqual(0, self.indexer._assign_url_doc_id_num('www.google.com'))

    def test_tokens_only_returns_only_tokens(self):
        tuples = ('token', 'emphasis', 'position'), ('hello', 'bold', [1])

        self.assertEqual(['token', 'hello'], self.indexer._tokens_only(tuples))

if __name__ == '__main__':
    unittest.main()
