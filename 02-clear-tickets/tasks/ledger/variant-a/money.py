"""Household ledger: a CSV file with the header date,category,amount."""
import csv


def parse_amount(text):
    return float(text.replace("$", ""))


def totals(path):
    """Total amount per category."""
    out = {}
    with open(path) as f:
        for row in csv.DictReader(f):
            out[row["category"]] = out.get(row["category"], 0) + parse_amount(row["amount"])
    return out
