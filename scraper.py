"""
USAF_CALSTRS scraper — California State Teachers' Retirement System

Source: https://www.calstrs.com/investment-portfolio
Plain HTML table — no browser required.

Table columns: Asset | Net asset value (in millions) | Actual | Current target | Difference | Range
Period is in the page text: "as of {Month} {DD}, {YYYY}"

Label changes across history:
  "Innovative Strategies" / "Collaborative Strategies" → both map to INNOVATIVESTRATEGIES
  "Cash / Liquidity" / "Cash/Liquidity" → both map to CASH

Returns:
  {"records": [{"date": "YYYY-MM", "rows": {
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
  }}]}

Usage:
  cd USAF_CALSTRS
  python -c "import scraper; print(scraper.fetch_data())"
"""

import os
import re
import sys

import requests
from bs4 import BeautifulSoup

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PAGE_URL  = "https://www.calstrs.com/investment-portfolio"
_BASE_URL = "https://www.calstrs.com"

_MONTH_NUM = {
    "january": "01", "february": "02", "march": "03", "april": "04",
    "may": "05", "june": "06", "july": "07", "august": "08",
    "september": "09", "october": "10", "november": "11", "december": "12",
}

# Label keywords → internal key (more-specific first, asterisks stripped before matching)
_ROW_LABEL_MAP = [
    ("public equity",             "EQUITIES"),
    ("fixed income",              "BONDS"),
    ("real estate",               "REALESTATE"),
    ("private equity",            "PRIVATEEQUITY"),
    ("rms",                       "MORTGAGES"),
    ("inflation sensitive",       "INFLATIONSENSITIVEASSETS"),
    ("cash",                      "CASH"),               # matches "cash / liquidity" and "cash/liquidity"
    ("innovative strategies",     "INNOVATIVESTRATEGIES"),
    ("collaborative strategies",  "INNOVATIVESTRATEGIES"),  # renamed label
    ("strategic overlay",         "STRATEGICINVESTMENTS"),
    ("total",                     "TOTAL"),              # matches "total investment assets"
]


def _row_key(label: str) -> str | None:
    """Map a table row label to an internal key.
    Handles literal '<br>' from HTML-encoded &lt;br&gt; and strips asterisks."""
    clean = re.sub(r"<br\s*/?>", " ", label, flags=re.IGNORECASE)  # literal <br> → space
    clean = re.sub(r"\*", "", clean).strip().lower()
    clean = re.sub(r"\s+", " ", clean)  # collapse multiple spaces
    for keyword, key in _ROW_LABEL_MAP:
        if keyword in clean:
            return key
    return None


def _parse_num(s: str) -> float | None:
    """Strip %, commas, whitespace and convert to float."""
    s = re.sub(r"[%,\s]", "", s)
    try:
        return float(s)
    except ValueError:
        return None


def _parse_period(soup) -> str | None:
    """Find 'as of {Month} {DD}, {YYYY}' anywhere in the page text."""
    text = soup.get_text(" ")
    m = re.search(r"as of\s+(\w+)\s+\d+,\s*(\d{4})", text, re.IGNORECASE)
    if m:
        month_name = m.group(1).lower()
        year = m.group(2)
        month_num = _MONTH_NUM.get(month_name)
        if month_num:
            return f"{year}-{month_num}"
    return None


def _parse_table(soup) -> dict:
    """Parse the Investment Portfolio HTML table. Returns {internal_key: {level, actual, target}}."""
    rows = {}
    table = soup.find("table")
    if not table:
        return rows

    for tr in table.find_all("tr"):
        # Use separator=" " so <br> tags become spaces (e.g. "Collaborative<br>Strategies" → "Collaborative Strategies")
        cells = [td.get_text(separator=" ", strip=True) for td in tr.find_all(["td", "th"])]
        if len(cells) < 4:
            continue
        key = _row_key(cells[0])
        if not key:
            continue
        level  = _parse_num(cells[1])
        actual = _parse_num(cells[2])
        target = _parse_num(cells[3])
        rows[key] = {"level": level, "actual": actual, "target": target}
        print(f"[scraper]   {key}: level={level}, actual={actual}, target={target}")

    return rows


def fetch_data(downloads_dir: str = "downloads") -> dict:
    """Fetch the current Investment Portfolio page and extract the table."""
    os.makedirs(downloads_dir, exist_ok=True)
    hdrs = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        )
    }

    r = requests.get(PAGE_URL, headers=hdrs, timeout=30)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    period = _parse_period(soup)
    if not period:
        raise RuntimeError("Could not find 'as of' date on CalSTRS investment portfolio page")
    print(f"[scraper] Period extracted: {period}")

    rows = _parse_table(soup)
    if not rows:
        raise RuntimeError("No table rows parsed from CalSTRS investment portfolio page")

    return {"records": [{"date": period, "rows": rows}]}
