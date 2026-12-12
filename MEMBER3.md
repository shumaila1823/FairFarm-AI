# FairFarm AI • Application and integration
Malaika Mushtaq | Member 3

Copy these contribution files into the root of the FairFarm-AI repository, alongside document_ai, financial_engine and database. The requirements file includes the team's existing dependencies. Use Python 3.12 in a virtual environment. From the repository root run

    python -m pip install -r requirements.txt
    python -m pytest -q
    python -m streamlit run app.py

For photos and scanned PDFs install Tesseract OCR with English support and Poppler on your system PATH. The text PDF demo works without these tools.

## Class demonstration

1. Choose a fresh farm ID and season 2026. Upload sample_receipt.pdf and click Read receipt.
2. Check the text. Correct the supplier to Demo Agriculture Store, quantity to 2, unit to bags and price per unit to 7000. Check the date 2026-11-12 and total PKR 14,000. Confirm and save once.
3. Dashboard shows expenses and leaves profit blank. Under Manual entry choose income, enter 2026-12-01, Mango sale, sales and 20000. Confirm and save. Estimated profit is now PKR 6,000.
4. For season 2025 add a fertilizer expense of 10000 dated 2025-11-12. Return to 2026. Financial analysis compares seasons. Possible losses flags the 40% increase. Check differences in quantities and acreage before drawing conclusions.
5. Compare options with a quote of 12000 and budget of 13000. Confirm equivalent service only if feasible. Potential saving is PKR 2,000. Download the report and CSV under Reports.

## Limits

Local single-user demo. Farm IDs filter data and provide no login protection. Keep real records private. SQLite uses data/fairfarm.db or the FAIRFARM_DB environment variable. Hosted demos need access controls and durable storage before use with real records. Use PKR throughout. Reopening a file in a new session can create duplicates. Verify each line separately and skip repeated totals. Enter each sale only once across the sales table and manual income. The CSV covers verified transactions only. The summary also includes the team's separate sales table.
