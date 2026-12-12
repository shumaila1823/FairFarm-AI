import unittest
from unittest.mock import patch

from document_ai.data_cleaner import normalize_transaction
from document_ai.document_processor import _merge_llm_fallback, process_document
from document_ai.duplicate_detector import document_fingerprint, find_possible_duplicates, transaction_fingerprint
from document_ai.receipt_extractor import extract_receipt_fields
from document_ai.transaction_classifier import classify_transaction
from document_ai.validation import validate_transaction


class TestDocumentAI(unittest.TestCase):
    def test_expense_categories(self):
        self.assertEqual(classify_transaction("Urea fertilizer 2 bags"), "fertilizer")
        self.assertEqual(classify_transaction("Tractor rent"), "machinery")
        self.assertEqual(classify_transaction("Mazdoor payment"), "labour")
        self.assertEqual(classify_transaction("کھاد خریداری"), "fertilizer")

    def test_classifier_avoids_partial_word_false_positive(self):
        self.assertEqual(classify_transaction("watermelon seeds"), "seeds")
        self.assertEqual(classify_transaction("watermelon fruit"), "other")

    def test_receipt_total_date_supplier_and_currency(self):
        text = "ABC Agriculture Store\nDate: 12/11/2026\nUrea fertilizer 2 bags 14000\nGrand Total: Rs. 14000"
        result = extract_receipt_fields(text, "receipt.txt")
        self.assertEqual(result["transaction_date"], "2026-11-12")
        self.assertEqual(result["supplier"], "ABC Agriculture Store")
        self.assertEqual(result["total_amount"], 14000.0)
        self.assertEqual(result["currency"], "PKR")
        self.assertEqual(result["items"][0]["category"], "fertilizer")
        self.assertTrue(result["needs_review"])

    def test_no_explicit_total_is_not_guessed(self):
        result = extract_receipt_fields("ABC Store\nUrea fertilizer 2 bags 14000")
        self.assertIsNone(result["total_amount"])
        self.assertEqual(result["items"][0]["amount"], 14000.0)

    def test_unclassified_line_item_is_preserved(self):
        result = extract_receipt_fields("ABC Store\nMiscellaneous farm supply 850")
        self.assertEqual(len(result["items"]), 1)
        self.assertEqual(result["items"][0]["category"], "other")

    def test_date_line_is_not_an_item(self):
        result = extract_receipt_fields("ABC Store\nDate: 12/11/2026\nTotal: 1500")
        self.assertEqual(result["items"], [])

    def test_currency_detection(self):
        self.assertEqual(extract_receipt_fields("Vendor A\nTotal: USD 50")["currency"], "USD")
        self.assertEqual(extract_receipt_fields("Vendor A\nTotal: AED 50")["currency"], "AED")

    def test_normalization_does_not_invent_values(self):
        result = normalize_transaction({"description": "Urea fertilizer", "amount": "1,250"})
        self.assertEqual(result["amount"], 1250.0)
        self.assertIsNone(result["transaction_date"])
        self.assertEqual(result["category"], "fertilizer")
        self.assertIsNone(normalize_transaction({"amount": "NaN"})["amount"])

    def test_validation_flags_missing_amount(self):
        result = validate_transaction({"description": "Fertilizer", "category": "fertilizer"})
        self.assertFalse(result["is_valid"])
        self.assertTrue(result["errors"])

    def test_validation_rejects_invalid_amount_and_date(self):
        result = validate_transaction({"amount": "NaN", "transaction_date": "31/12/2026", "transaction_type": "expense"})
        self.assertFalse(result["is_valid"])
        self.assertGreaterEqual(len(result["errors"]), 2)

    def test_validation_checks_quantity_and_unit_price(self):
        result = validate_transaction({"amount": 100, "quantity": 0, "unit_price": -1, "transaction_type": "expense"})
        self.assertIn("Quantity must be greater than zero.", result["errors"])
        self.assertIn("Unit price cannot be negative.", result["errors"])

    def test_duplicate_detection_normalizes_amount(self):
        tx = {"transaction_date": "2026-12-01", "supplier": "ABC", "amount": 1000, "description": "Urea"}
        same = {"transaction_date": "2026-12-01", "supplier": " abc ", "amount": "1,000.00", "description": "Urea"}
        self.assertEqual(find_possible_duplicates(tx, [same]), [0])

    def test_empty_or_weak_records_not_duplicates(self):
        self.assertEqual(transaction_fingerprint({}), "")
        self.assertEqual(transaction_fingerprint({"transaction_date": "2026-12-01"}), "")
        self.assertEqual(find_possible_duplicates({}, [{}, {}]), [])
        self.assertEqual(document_fingerprint("   "), "")

    def test_llm_only_fills_missing_fields(self):
        base = {"transaction_date": "2026-01-01", "total_amount": None, "items": [], "currency": "PKR"}
        llm = {"transaction_date": "2026-02-02", "total_amount": 500, "items": [{"amount": 500}], "currency": "USD"}
        merged = _merge_llm_fallback(base, llm)
        self.assertEqual(merged["transaction_date"], "2026-01-01")
        self.assertEqual(merged["total_amount"], 500)
        self.assertEqual(merged["currency"], "USD")

    def test_pipeline_marks_drafts_unverified_and_flags_duplicates(self):
        existing = [{"transaction_date": "2026-11-12", "supplier": "ABC Agriculture Store",
                     "amount": 14000, "description": "Urea fertilizer bags"}]
        with patch("document_ai.document_processor.extract_text", return_value={
            "text": "ABC Agriculture Store\nDate: 12/11/2026\nUrea fertilizer 2 bags 14000\nGrand Total: 14000",
            "method": "mock", "pages": 1,
        }), patch("document_ai.document_processor.interpret_receipt_text", return_value=None):
            result = process_document("sample.pdf", existing_transactions=existing)
        self.assertEqual(result["status"], "needs_user_verification")
        self.assertFalse(result["can_save"])
        self.assertEqual(result["transactions"][0]["possible_duplicate_indexes"], [0])

    def test_pipeline_never_saves_empty_ocr(self):
        with patch("document_ai.document_processor.extract_text", return_value={"text": "", "method": "mock", "pages": 1}):
            result = process_document("blank.pdf")
        self.assertEqual(result["transactions"], [])
        self.assertFalse(result["can_save"])


if __name__ == "__main__":
    unittest.main()
