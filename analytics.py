# analytics.py

class AnalyticsTracker:
    def __init__(self):
        self.doc_amount = 0
        self.unique_token_amount = 0    # Calculate using unique token set or final combined index on disk
        self.total_size = 0     # Perhaps calculate this at the end
