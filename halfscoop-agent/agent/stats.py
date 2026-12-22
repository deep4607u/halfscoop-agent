from collections import defaultdict


class Stats:
    """Counters and messages collected during a run, rendered into the daily report."""

    def __init__(self):
        self.c = defaultdict(int)
        self.warnings, self.errors, self.flags = [], [], []

    def inc(self, key, n=1):
        self.c[key] += n

    def warn(self, msg):
        self.warnings.append(msg)

    def err(self, msg):
        self.errors.append(msg)
        print("ERROR:", msg)

    def flag(self, msg):
        self.flags.append(msg)
