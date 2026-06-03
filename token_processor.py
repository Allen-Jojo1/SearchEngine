# token_processor.py
# Processes tokens of a specific document into a frequency/scoring dictionary

# Input token format: Iterator[Tuple[str, str, int]]
# Each token tuple is: (token, emphasis_type, position)
# Output format: dict[token] -> [frequency, weighted_score, positions]

class TokenProcessor:
    def __init__(self, weight_dict: dict = None):
        if weight_dict is None:
            weight_dict = {'none': 1,
                           'bold': 2,
                           'header': 5,
                           'title': 5}
        self._check_weight_dict_has_correct_format(weight_dict)
        self._weight_dict = weight_dict


    # EXTRA CREDIT CHANGE: now handles position as the third item in each token tuple
    def process_tokens(self, token_tuple_iter: 'iter(tuple(str, str, int))') -> dict[str, list]:
        """Given an iterator of token information, returns a frequency/importance score dictionary
        for each unique token, where token -> (frequency, importance score, position_list)."""
        token_to_posting_dict = dict()

        for token, emphasis_type, position in token_tuple_iter:
            if token not in token_to_posting_dict:
                token_to_posting_dict[token] = [0, 0, []]

            posting = token_to_posting_dict[token]
            posting[0] += 1
            posting[1] += self._emphasis_type_to_weight(emphasis_type)
            posting[2].append(position)

        return token_to_posting_dict


    def _emphasis_type_to_weight(self, emphasis_type: str) -> int:
        """Returns the weight associated with the token's emphasis type,
        defaulting to none if not in known emphasis types."""
        if emphasis_type not in self._weight_dict:
            emphasis_type = 'none'

        return self._weight_dict[emphasis_type]


    def _check_weight_dict_has_correct_format(self, weight_dict: dict) -> None:
        """Checks whether the weight dictionary mapping has all required
        emphasis types. Raises ValueError if not."""
        required_terms = 'none', 'bold', 'header', 'title'
        for term in required_terms:
            if term not in weight_dict:
                raise ValueError(f'Weight dictionary does not contain {term}!')
