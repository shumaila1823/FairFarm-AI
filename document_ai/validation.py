"""Validation and review flags for extracted transactions."""
from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any


def _decimal(value: Any) -> Decimal | None:
    try:
        number = Decimal(str(value).replace(",", ""))
        return number if number.is_finite() else None
    except (InvalidOperation, ValueError, TypeError):
        return None


def validate_transaction(transaction: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    amount = transaction.get("amount")
    numeric_amount = _decimal(amount) if amount not in (None, "") else None
    if amount in (None, ""):
        errors.append("Amount is missing; enter it from the original receipt.")
    elif numeric_amount is None:
        errors.append("Amount must be a finite numeric value.")
    elif numeric_amount < 0:
        errors.append("Amount cannot be negative.")

    tx_date = transaction.get("transaction_date")
    if tx_date:
        try:
            parsed_date = date.fromisoformat(str(tx_date))
            if parsed_date > date.today():
                warnings.append("Transaction date is in the future; verify it.")
        except ValueError:
            errors.append("Date must use the YYYY-MM-DD format.")
    else:
        warnings.append("Transaction date was not detected.")

    if not transaction.get("description"):
        warnings.append("Description or item name is missing.")
    if not transaction.get("category") or transaction.get("category") == "other":
        warnings.append("Expense category is unknown; choose a category.")
    if not transaction.get("supplier"):
        warnings.append("Supplier was not identified.")

    transaction_type = transaction.get("transaction_type", "expense")
    if transaction_type not in {"expense", "income"}:
        errors.append("Transaction type must be 'expense' or 'income'.")

    for field, label in (("quantity", "Quantity"), ("unit_price", "Unit price")):
        value = transaction.get(field)
        if value not in (None, ""):
            numeric = _decimal(value)
            if numeric is None:
                errors.append(f"{label} must be a finite numeric value.")
            elif field == "quantity" and numeric <= 0:
                errors.append("Quantity must be greater than zero.")
            elif field == "unit_price" and numeric < 0:
                errors.append("Unit price cannot be negative.")

    currency = transaction.get("currency")
    if currency and (not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency.strip().upper())):
        warnings.append("Currency should be a three-letter code such as PKR.")

    return {
        "is_valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "verification_status": "needs_correction" if errors else "pending_review",
    }
