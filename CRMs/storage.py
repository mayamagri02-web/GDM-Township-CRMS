"""
GDM Township CRMS - Saving and loading (Week 5: File I/O and Persistence)

Everything is saved in CSV files inside the "data" folder.
CSV files are like spreadsheets - you can open them in Excel to look at them.
"""
import csv
import os


class Storage:
    def __init__(self, folder):
        self.folder = folder
        os.makedirs(folder, exist_ok=True)   # make the folder if it's missing

    def path(self, filename):
        return os.path.join(self.folder, filename)

    def load(self, filename):
        """Read a CSV file and return a list of rows (each row is a dictionary)."""
        if not os.path.exists(self.path(filename)):
            return []
        try:
            with open(self.path(filename), newline="", encoding="utf-8") as f:
                return list(csv.DictReader(f))
        except (OSError, csv.Error) as error:
            print(f"Could not read {filename}: {error}")
            return []

    def save(self, filename, fields, rows):
        """Write a list of dictionaries to a CSV file (replaces the old file)."""
        try:
            with open(self.path(filename), "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fields)
                writer.writeheader()
                writer.writerows(rows)
        except OSError as error:
            print(f"Could not save {filename}: {error}")
