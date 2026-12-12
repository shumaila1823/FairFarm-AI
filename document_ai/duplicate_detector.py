"""Flag likely duplicate receipts/transactions; never delete automatically."""
from __future__ import annotations

import hashlib
import re
from decimal import Decimal, InvalidOperation
from typing import Any


def _normalized(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip().lower())


def document_fingerprint(raw_text: str) -> str:
    normalized = _normalized(raw_text)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest() if normalized else ""


def transaction_fingerprint(transaction: dict[str, Any]) -> str:
    tx_date = _normalized(transaction.get("transaction_date"))
    supplier = _normalized(transaction.get("supplier"))
    description = _normalized(transaction.get("description"))
    raw_amount = transaction.get("amount")
    try:
        amount = str(Decimal(str(raw_amount).replace(",", "")).quantize(Decimal("0.01"))) if raw_amount not in (None, "") else ""
    except (InvalidOperation, ValueError):
        amount = _normalized(raw_amount)
    # Require an amount and at least one other identifier to avoid false matches.
    if not amount or not any((tx_date, supplier, description)):
        return ""
    parts = [tx_date, supplier, amount, description]
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()


def find_possible_duplicates(transaction: dict[str, Any], existing: list[dict[str, Any]]) -> list[int]:
    """Return indexes of exact normalized matches; callers must ask before merging."""
    key = transaction_fingerprint(transaction)
    if not key:
        return []
    return [i for i, item in enumerate(existing) if transaction_fingerprint(item) == key]
