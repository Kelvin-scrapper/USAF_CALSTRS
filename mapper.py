"""
USAF_CALSTRS mapper — CalSTRS Investment Portfolio

Raw scraper output per record:
  {"date": "YYYY-MM", "rows": {
      "EQUITIES":                 {"level": float, "actual": float, "target": float},
      "BONDS":                    {...},
      "REALESTATE":               {...},
      "PRIVATEEQUITY":            {...},
      "MORTGAGES":                {...},
      "INFLATIONSENSITIVEASSETS": {...},
      "CASH":                     {...},
      "INNOVATIVESTRATEGIES":     {...},
      "STRATEGICINVESTMENTS":     {...},
      "TOTAL":                    {...},
  }}

Output: 30 value columns (> 20 → loaded from headers.json).
Column groups (same 10 asset classes in order each time):
  cols  1-10: LEVEL ($ millions)
  cols 11-20: ACTUAL ALLOCATION (%)
  cols 21-30: TARGET ALLOCATION (%)

Asset class order: EQUITIES, BONDS, REALESTATE, PRIVATEEQUITY, MORTGAGES,
  INFLATIONSENSITIVEASSETS, CASH, INNOVATIVESTRATEGIES, STRATEGICINVESTMENTS, TOTAL
"""

import json
import os

import pandas as pd

with open(os.path.join(os.path.dirname(__file__), "headers.json")) as _f:
    COLUMN_HEADERS = json.load(_f)

# (internal_key, metric, output_col_index)  — 1-based, matching COLUMN_HEADERS
_COL_MAP = [
    ("EQUITIES",                 "level",  1),
    ("BONDS",                    "level",  2),
    ("REALESTATE",               "level",  3),
    ("PRIVATEEQUITY",            "level",  4),
    ("MORTGAGES",                "level",  5),
    ("INFLATIONSENSITIVEASSETS", "level",  6),
    ("CASH",                     "level",  7),
    ("INNOVATIVESTRATEGIES",     "level",  8),
    ("STRATEGICINVESTMENTS",     "level",  9),
    ("TOTAL",                    "level", 10),
    ("EQUITIES",                 "actual", 11),
    ("BONDS",                    "actual", 12),
    ("REALESTATE",               "actual", 13),
    ("PRIVATEEQUITY",            "actual", 14),
    ("MORTGAGES",                "actual", 15),
    ("INFLATIONSENSITIVEASSETS", "actual", 16),
    ("CASH",                     "actual", 17),
    ("INNOVATIVESTRATEGIES",     "actual", 18),
    ("STRATEGICINVESTMENTS",     "actual", 19),
    ("TOTAL",                    "actual", 20),
    ("EQUITIES",                 "target", 21),
    ("BONDS",                    "target", 22),
    ("REALESTATE",               "target", 23),
    ("PRIVATEEQUITY",            "target", 24),
    ("MORTGAGES",                "target", 25),
    ("INFLATIONSENSITIVEASSETS", "target", 26),
    ("CASH",                     "target", 27),
    ("INNOVATIVESTRATEGIES",     "target", 28),
    ("STRATEGICINVESTMENTS",     "target", 29),
    ("TOTAL",                    "target", 30),
]


def _record_to_row(record: dict) -> list:
    """Convert one scraped record to a 31-element output row [date, v1, ..., v30]."""
    row = [record["date"]] + [None] * 30
    for key, metric, col_idx in _COL_MAP:
        entry = record.get("rows", {}).get(key, {})
        row[col_idx] = entry.get(metric)
    return row


def map_to_output(scraped: dict, existing_path: str = None) -> pd.DataFrame:
    """
    Merge new scraped records into existing history.

    existing_path: path to existing DATA xlsx (rows 0/1 = headers, row 2+ = data).
    Returns DataFrame with 2 header rows followed by merged, date-sorted data rows.
    """
    existing_rows = {}

    if existing_path and os.path.exists(existing_path):
        ex = pd.read_excel(existing_path, header=None)
        for _, r in ex.iloc[2:].iterrows():
            date_val = str(r.iloc[0]) if pd.notna(r.iloc[0]) else None
            if date_val:
                existing_rows[date_val] = list(r)
        print(f"[mapper] Loaded {len(existing_rows)} existing rows from {existing_path}")

    for record in scraped.get("records", []):
        row = _record_to_row(record)
        existing_rows[record["date"]] = row
        print(f"[mapper] Mapped {record['date']}")

    sorted_rows = [existing_rows[d] for d in sorted(existing_rows)]
    all_rows = (
        [COLUMN_HEADERS["codes"], COLUMN_HEADERS["descriptions"]]
        + sorted_rows
    )
    return pd.DataFrame(all_rows)


def build_metadata_rows() -> list:
    codes = COLUMN_HEADERS["codes"][1:]
    descs = COLUMN_HEADERS["descriptions"][1:]
    rows = []
    for code, desc in zip(codes, descs):
        unit = "$ Millions" if ".LEVEL." in code else "%"
        rows.append({
            "CODE":              code,
            "DESCRIPTION":       desc,
            "FREQUENCY":         "Monthly",
            "UNIT":              unit,
            "SOURCE_NAME":       "California State Teachers' Retirement System",
            "SOURCE_URL":        "https://www.calstrs.com/investment-portfolio",
            "DATASET":           "USAF_CALSTRS",
            "NEXT_RELEASE_DATE": "",
        })
    return rows
