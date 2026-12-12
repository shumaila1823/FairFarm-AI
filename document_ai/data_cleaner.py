"""Normalize extracted transaction data without inventing missing values."""
from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from typing import Any

from .transaction_classifier import classify_transaction


def _number(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        number = Decimal(str(value).replace(",", "").strip())
        return float(number) if number.is_finite() else None
    except (InvalidOperation, ValueError, TypeError):
        return None


def normalize_transaction(data: dict[str, Any]) -> dict[str, Any]:
    description = re.sub(r"\s+", " ", str(data.get("description") or "")).strip()
    category = str(data.get("category") or "").strip().lower()
    if not category or category == "other":
        category = classify_transaction(description)

    return {
        "transaction_date": data.get("transaction_date") or None,
        "description": description or None,
        "category": category,
        "transaction_type": data.get("transaction_type") or "expense",
        "quantity": _number(data.get("quantity")),
        "unit": data.get("unit") or None,
        "unit_price": _number(data.get("unit_price")),
        "amount": _number(data.get("amount")),
        "currency": str(data.get("currency") or "PKR").upper(),
        "supplier": data.get("supplier") or None,
        "farm_id": data.get("farm_id") or None,
        "season": data.get("season") or None,
        "verification_status": data.get("verification_status") or "pending",
        "source_document": data.get("source_document") or None,
    }
