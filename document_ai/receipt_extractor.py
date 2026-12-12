"""Conservative extraction of receipt fields into reviewable drafts."""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from .transaction_classifier import classify_transaction

NUMBER_RE = re.compile(
    r"(?<![\w/.-])(?:PKR\s*|Rs\.?\s*|Rupees\s*|USD\s*|\$\s*)?"
    r"([0-9][0-9,]*(?:\.\d{1,2})?)(?![\w/.-])", re.I
)
DATE_RE = re.compile(r"\b(\d{4}[/-]\d{1,2}[/-]\d{1,2}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b")
TOTAL_RE = re.compile(
    r"^\s*(?:grand\s+total|net\s+total|total\s+amount|total|amount\s+due|balance\s+due|payable|کل\s*رقم|ٹوٹل)\b",
    re.I,
)
DATE_LABEL_RE = re.compile(r"^\s*(?:date|dated|invoice\s*date|bill\s*date)\s*[:#-]?", re.I)
SUPPLIER_RE = re.compile(r"^\s*(?:supplier|vendor|seller|shop|store|dealer)\s*[:#-]\s*(.+)$", re.I)
CURRENCY_PATTERNS = (
    (re.compile(r"\b(?:PKR|Rs\.?|rupees)\b|روپے|پاکستانی\s*روپے", re.I), "PKR"),
    (re.compile(r"\bUSD\b|\$", re.I), "USD"),
    (re.compile(r"\bAED\b", re.I), "AED"),
    (re.compile(r"\bSAR\b", re.I), "SAR"),
)


def _parse_date(text: str) -> str | None:
    match = DATE_RE.search(text or "")
    if not match:
        return None
    raw = match.group(1)
    formats = ("%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y", "%d-%m-%y")
    for fmt in formats:
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _money_values(text: str) -> list[float]:
    values: list[float] = []
    for match in NUMBER_RE.finditer(text or ""):
        try:
            value = float(match.group(1).replace(",", ""))
            if value >= 0:
                values.append(value)
        except ValueError:
            continue
    return values


def _currency(text: str) -> str:
    for pattern, code in CURRENCY_PATTERNS:
        if pattern.search(text or ""):
            return code
    return "PKR"


def _supplier(lines: list[str]) -> str | None:
    for line in lines[:10]:
        match = SUPPLIER_RE.match(line)
        if match:
            return match.group(1).strip()[:120] or None
    # A plain first line is only a candidate; avoid treating labels as shop names.
    if lines and not DATE_LABEL_RE.search(lines[0]) and not TOTAL_RE.search(lines[0]):
        candidate = lines[0].strip(" :-|")
        if not re.search(r"\d", candidate) and len(candidate) <= 120:
            return candidate or None
    return None


def extract_receipt_fields(text: str, source_name: str = "") -> dict[str, Any]:
    """Extract likely fields. Never infer a grand total from the largest number."""
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    full_text = "\n".join(lines)
    date = _parse_date(full_text)
    total = None
    for line in lines:
        if TOTAL_RE.search(line):
            values = _money_values(line)
            if values:
                total = values[-1]

    items: list[dict[str, Any]] = []
    for line in lines:
        if TOTAL_RE.search(line) or DATE_LABEL_RE.search(line) or SUPPLIER_RE.match(line):
            continue
        values = _money_values(line)
        if not values:
            continue
        description = NUMBER_RE.sub("", line).strip(" :-|")
        if not description:
            continue
        category = classify_transaction(description)
        # Last monetary value is a candidate line total; never treat an arbitrary
        # number as quantity unless at least two numeric values were detected.
        amount = values[-1]
        quantity = values[0] if len(values) > 1 else None
        items.append({
            "description": description[:160],
            "category": category,
            "quantity": quantity,
            "unit": None,
            "unit_price": values[-2] if len(values) > 2 else None,
            "amount": amount,
            "confidence": "low" if category == "other" or len(values) > 1 else "medium",
            "source_line": line[:240],
        })

    notes = [
        "OCR and extracted fields are estimates; verify every value against the original document.",
        "Dates using day/month/year are interpreted in that order, consistent with common Pakistani formats.",
        "A total is returned only when an explicit total label is detected; otherwise it remains unknown.",
        "Line-item amounts and quantities are heuristic candidates and require farmer confirmation.",
    ]
    if not lines:
        notes.append("No readable text was extracted from this document.")
    if total is None:
        notes.append("No explicit grand total was detected.")
    if date is None and DATE_RE.search(full_text):
        notes.append("A date-like value was found but could not be parsed; enter the date manually.")

    return {
        "source_name": source_name,
        "transaction_date": date,
        "supplier": _supplier(lines),
        "currency": _currency(full_text),
        "total_amount": total,
        "items": items,
        "raw_text": full_text,
        "needs_review": True,
        "extraction_notes": notes,
    }
