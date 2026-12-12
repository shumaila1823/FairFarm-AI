# FairFarm AI — Document Intelligence

This package turns uploaded farm receipts and invoices into structured **draft transactions**. It performs OCR/text extraction, field extraction, expense classification, normalization, validation, and duplicate suggestions.

## Capabilities

- Image OCR for PNG, JPG/JPEG, TIFF, BMP, and WEBP using Tesseract.
- Text extraction from digital PDFs and OCR of scanned PDF pages (including mixed PDFs).
- English and any installed Tesseract language packs, including Urdu when `urd.traineddata` is installed.
- Conservative extraction of dates, tentative supplier names, currencies, explicitly labelled totals, and line items.
- Rule-based farm expense classification, with unknown items retained as `other`.
- Normalization and validation of amounts, dates, quantities, transaction types, and currency codes.
- Exact duplicate suggestions for review; nothing is automatically deleted or merged.
- Optional LLM-assisted fallback for fields not found by deterministic extraction. It requires `OPENAI_API_KEY`; the LLM only fills gaps and all output remains unverified.

## Setup (Windows PowerShell)

Install Python dependencies:

```powershell
python -m pip install -r requirements.txt
```

Install the Tesseract OCR application separately and ensure `tesseract.exe` is on PATH. For scanned PDFs, install Poppler and add its `bin` directory to PATH. Install the Urdu trained data file if you intend to process Urdu receipts.

## Usage

Run from the repository root:

```python
from document_ai import process_document

result = process_document(
    "data/receipt.jpg",
    farm_id="FARM-001",
    season="2026-Kharif",
    ocr_language="eng+urd",
)
print(result["receipt_summary"])
for draft in result["transactions"]:
    print(draft["data"])
    print(draft["validation"])
    print(draft["possible_duplicate_indexes"])
```

Pass existing verified transactions to identify exact duplicate candidates:

```python
result = process_document(
    "data/receipt.pdf",
    existing_transactions=verified_transactions,
)
```

Set `use_llm=False` to disable the optional LLM fallback. The core pipeline works without an API key.

## Output contract

Each transaction draft includes normalized `data`, a `validation` result, and indexes of possible duplicate records. The top-level result includes OCR method, page count, raw extracted text, document fingerprint, receipt summary, and status.

The pipeline always returns `status="needs_user_verification"` and `can_save=False`. It does not connect to or write to a database. The application must display the original document alongside extracted fields and require the farmer to correct and confirm the draft before persistence.

## Data-quality and financial safeguards

- OCR output is not verified financial data.
- A grand total is only extracted when an explicit total label is present; the largest number is never assumed to be the total.
- A high expense is not automatically a loss or waste.
- Unclassified line items are preserved for correction, not silently discarded.
- Duplicate matches are suggestions only.
- Actual profit requires sales/revenue records in addition to expenses.

## Testing

```powershell
python -m unittest discover -s tests -v
```

The automated tests mock OCR and the optional LLM. They validate extraction logic and pipeline behavior, but do not replace a real-device test with installed Tesseract, language packs, and Poppler.
