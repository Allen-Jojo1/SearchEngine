# rebuild_alphabet_main.py
# Assuming that final index is already built, this program
#  rebuilds the alphabet while skipping the index building step.
# (For use after alphabet optimization changes)
from storage import Storage


def main() -> None:
    final_index_storage_folder = 'partial_indexes'
    storage_obj = Storage(1, final_index_storage_folder)
    storage_obj.write_alphabet_index(final_index_storage_folder + '\\final_index.jsonl')
    print(f'Successfully updated alphabet index!')

if __name__ == '__main__':
    main()