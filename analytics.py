# analytics.py
import json
import os 

class AnalyticsTracker:
    def __init__(self):
        self.doc_amount = 0
        self.unique_token_amount = 0    # Calculate using unique token set or final combined index on disk
        self.total_size = 0     # Perhaps calculate this at the end

    def increment_doc_amount(self) -> None:
        self.doc_amount += 1

    def calculate_unique_token_count(self, file_path: str) -> int:
        # Counts unique tokens in the index file and records it.
        unique_tokens = set()

        with open(file_path, "r", encoding="utf-8") as file:
            for line in file:
                entry = json.loads(line)
                unique_tokens.add(hash(entry["token"]))

        self.unique_token_amount = len(unique_tokens)

    def calculate_index_size_kb(self, file_path: str) -> float:
        # Get size of the final index file in bytes
        size_bytes = os.path.getsize(file_path)
        self.total_size = size_bytes / 1024
        return self.total_size

    def generate_report_text(self) -> str:
        return (
            "Assignment 3 - Milestone 1 Report\n\n"
            f"Number of indexed documents - {self.doc_amount}\n"
            f"Number of unique tokens - {self.unique_token_amount}\n"
            f"Total size of index on disk - {self.total_size:.2f} KB\n"
        )

    def write_report_txt(self, file_path: str = "report.txt") -> None:
        with open(file_path, "w", encoding="utf-8") as file:
            file.write(self.generate_report_text())