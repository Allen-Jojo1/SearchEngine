import unittest
from storage import *


class MyTestCase(unittest.TestCase):
    def setUp(self):
        self.storage = Storage(10, 'partial_indexes')
        self.storage2 = Storage(10, 'sample_indexes')

    def test_write_partial_index_to_disk_follows_formatting(self):
        test_dictionary = {'my': [{'doc_id': 0, 'frequency': 10}],
                           'token': [{'doc_id': 0, 'frequency': 5}]}
        self.storage.write_partial_index_to_disk(test_dictionary)

        self.assertEqual(True, os.path.exists('partial_indexes\\partial_index_0.jsonl'))

    def test_write_partial_index_to_disk_does_so_in_alphabetical_order(self):
        test_dictionary = {'my': [{'doc_id': 0, 'frequency': 10}],
                           'tokens': [{'doc_id': 0, 'frequency': 5}],
                           'apple': [{'doc_id': 2, 'frequency': 7}],
                           'bapple': [{'doc_id': 3, 'frequency': 2}]}
        self.storage.write_partial_index_to_disk(test_dictionary)

        self.assertEqual(True, os.path.exists('partial_indexes\\partial_index_0.jsonl'))

        with open('partial_indexes\\partial_index_0.jsonl', 'r') as file:
            text_chunk = file.read()
            self.assertEqual(True, text_chunk.index('apple') < text_chunk.index('bapple'))
            self.assertEqual(True, text_chunk.index('bapple') < text_chunk.index('my'))
            self.assertEqual(True, text_chunk.index('my') < text_chunk.index('tokens'))


    def test_get_partial_index_identifier_works_for_numbers_and_dashes(self):
        file_path1 = 'partial_indexes\\partial_index_0.jsonl'
        file_path2 = 'partial_indexes\\partial_index_0-10.jsonl'

        self.assertEqual('0', self.storage.get_partial_index_identifier(file_path1))
        self.assertEqual('0-10', self.storage.get_partial_index_identifier(file_path2))


    # def test_merge_two_partial_indexes_work(self):
    #     self.storage2.merge_two_partial_indexes('sample_indexes\\partial_index_0.jsonl',
    #                                             'sample_indexes\\partial_index_1.jsonl')
    #
    #     self.assertEqual(True, os.path.exists('sample_indexes\\partial_index_0-1.jsonl'))
    #     with (open('sample_indexes\\partial_index_0.jsonl', 'r') as file0,
    #           open('sample_indexes\\partial_index_1.jsonl', 'r') as file1,
    #           open('sample_indexes\\partial_index_0-1.jsonl', 'r') as file01):
    #         line0 = file0.readline()
    #         line1 = file1.readline()
    #         line01 = file01.readline()
    #         self.assertNotEqual(line0, line1)
    #         self.assertNotEqual(line0, line01)
    #         self.assertNotEqual(line1, line01)
    #
    # def test_merge_allpartial_indexes_work(self):
    #     self.storage2._partial_index_files = ['sample_indexes\\partial_index_0.jsonl',
    #                                           'sample_indexes\\partial_index_1.jsonl',
    #                                           'sample_indexes\\partial_index_2.jsonl',
    #                                           'sample_indexes\\partial_index_3.jsonl',
    #                                           'sample_indexes\\partial_index_4.jsonl',
    #                                           'sample_indexes\\partial_index_5.jsonl',
    #                                           ]
    #     self.storage2.merge_all_partial_indexes()



if __name__ == '__main__':
    unittest.main()
