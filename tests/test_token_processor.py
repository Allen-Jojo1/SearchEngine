import unittest
from token_processor import *

class TokenProcessorTests(unittest.TestCase):
    def setUp(self):
        custom_weight_dict = {'none': 1,
                              'bold': 2,
                              'header': 5,
                              'title': 5}
        self.token_processor = TokenProcessor(custom_weight_dict)

    def test_raises_error_on_incorrect_weight_dict(self):
        with self.assertRaises(ValueError):
            TokenProcessor({})

        with self.assertRaises(ValueError):
            TokenProcessor({'bold': 2,
                            'header': 5,
                            'title': 5})

        with self.assertRaises(ValueError):
            TokenProcessor({'none': 1,
                            'header': 5,
                            'title': 5})

        with self.assertRaises(ValueError):
            TokenProcessor({'none': 1,
                            'bold': 2,
                            'title': 5})

        with self.assertRaises(ValueError):
            TokenProcessor({'none': 1,
                            'bold': 2,
                            'header': 5})


    def test_processing_tokens_work_with_none_as_default(self):
        tokens = ('like', 'none'), ('turtle', 'None'), ('animal', '')
        expected_dict = {'like': [1, 1],
                         'turtle': [1, 1],
                         'animal': [1, 1]}
        self.assertEqual(expected_dict, self.token_processor.process_tokens(tokens))


    def test_processing_tokens_work_with_weight(self):
        tokens = ('like', 'bold'), ('turtle', 'header'), ('animal', 'title')
        expected_dict = {'like': [1, 2],
                         'turtle': [1, 5],
                         'animal': [1, 5]}
        self.assertEqual(expected_dict, self.token_processor.process_tokens(tokens))


if __name__ == '__main__':
    unittest.main()
