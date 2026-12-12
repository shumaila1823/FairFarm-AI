"""End-to-end document processing pipeline. Outputs drafts and never persists data."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .data_cleaner import normalize_transaction
from .duplicate_detector import document_fingerprint, find_possible_duplicates
from .llm_processor import interpret_receipt_text
from .ocr_engine import extract_text
from .receipt_extractor import extract_receipt_fields
from .validation import validate_transaction


def _merge_llm_fallback(rule_result: dict[str, Any], llm_result: dict[str, Any] | None) -> dict[str, Any]:
    """Use LLM values only to fill gaps; deterministic extraction always wins."""
    if not llm_result:
        return rule_result
    merged = dict(rule_result)
    for key in ("transaction_date", "supplier", "total_amount"):
        if merged.get(key) in (None, "") and llm_result.get(key) not in (None, ""):
            merged[key] = llm_result[key]
    if not merged.get("items") and llm_result.get("items"):
        merged["items"] = llm_result["items"]
    if merged.get("currency") == "PKR" and llm_result.get("currency"):
        merged["currency"] = llm_result["currency"]
    merged["extraction_notes"] = list(merged.get("extraction_notes", [])) + list(llm_result.get("extraction_notes", []))
    return merged


def process_document(
    file_path: str | Path,
    *,
    farm_id: str | None = None,
    season: str | None = None,
    ocr_language: str = "eng",
    existing_transactions: list[dict[str, Any]] | None = None,
    use_llm: bool = True,
) -> dict[str, Any]:
    """Extract reviewable transaction drafts; never writes to a database."""
    path = Path(file_path)
    ocr = extract_text(path, language=ocr_language)
    receipt = extract_receipt_fields(ocr["text"], source_name=path.name)
    if use_llm and ocr.get("text"):
        receipt = _merge_llm_fallback(receipt, interpret_receipt_text(ocr["text"]))
    existing = existing_transactions or []

    transactions = []
    for item in receipt.get("items", []):
        transaction = normalize_transaction({
            **item,
            "transaction_date": receipt.get("transaction_date"),
            "supplier": receipt.get("supplier"),
            "transaction_type": "expense",
            "currency": receipt.get("currency", "PKR"),
            "farm_id": farm_id,
            "season": season,
            "source_document": path.name,
            "verification_status": "pending",
        })
        transactions.append({
            "data": transaction,
            "validation": validate_transaction(transaction),
            "possible_duplicate_indexes": find_possible_duplicates(transaction, existing),
        })

    total = receipt.get("total_amount")
    if not transactions and total is not None:
        transaction = normalize_transaction({
            "transaction_date": receipt.get("transaction_date"),
            "description": "Receipt total - item details not identified",
            "category": "other",
            "transaction_type": "expense",
            "amount": total,
            "currency": receipt.get("currency", "PKR"),
            "supplier": receipt.get("supplier"),
            "farm_id": farm_id,
            "season": season,
            "source_document": path.name,
            "verification_status": "pending",
        })
        transactions.append({
            "data": transaction,
            "validation": validate_transaction(transaction),
            "possible_duplicate_indexes": find_possible_duplicates(transaction, existing),
        })

    return {
        "source_document": path.name,
        "ocr_method": ocr["method"],
        "page_count": ocr["pages"],
        "raw_text": ocr["text"],
        "document_fingerprint": document_fingerprint(ocr["text"]),
        "receipt_summary": {
            "transaction_date": receipt.get("transaction_date"),
            "supplier": receipt.get("supplier"),
            "total_amount": total,
            "currency": receipt.get("currency", "PKR"),
            "needs_review": True,
            "extraction_notes": receipt.get("extraction_notes", []),
        },
        "transactions": transactions,
        "status": "needs_user_verification",
        "can_save": False,
    }
