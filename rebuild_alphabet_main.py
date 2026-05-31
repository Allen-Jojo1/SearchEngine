# rebuild_alphabet_main.py
# Assuming that final index is already built, this program
#  rebuilds the alphabet while skipping the index building step.
# (For use after alphabet optimization changes)
import json

from storage import Storage


def main() -> None:
    final_index_storage_folder = 'partial_indexes'
    with open(final_index_storage_folder + '\\doc_id_to_url.json') as file:
        doc_id_length = len(json.load(file))
    storage_obj = Storage(1, final_index_storage_folder)
    storage_obj.write_alphabet_index(final_index_storage_folder + '\\final_index.jsonl')
    print(f'Successfully updated alphabet index!')
    storage_obj.write_doc_norms(final_index_storage_folder + '\\final_index.jsonl', doc_id_length)
    print(f'Successfully updated doc norms!')


if __name__ == '__main__':
    main()