from pathlib import Path


class Table:
    def __init__(self, path: Path):
        self.path = path

# Daily tables
class DailyCash(Table):
    unique = False

class DailyCashless(Table):
    unique = False

# Unique tables
class CurrentAccount(Table):
    unique = True

class Salaries(Table):
    unique = True

class FeedStock(Table):
    unique = True

class MedicineStock(Table):
    unique = True