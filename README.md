# FairFarm-AI

FairFarm AI is an intelligent agricultural financial management platform that helps farmers track expenses, analyze income, detect hidden financial losses, and calculate actual farming profitability using Generative AI, OCR, and financial analytics.

## Project modules

- **AI Document Intelligence:** receipt/invoice OCR, field extraction, expense classification, data cleaning, duplicate detection and validation. See [document_ai/README.md](document_ai/README.md).
- **Financial Analytics & Optimization:** profit/revenue calculations, cost analysis, possible loss detection, forecasting and mathematical optimization.
- **Application & Integration:** farmer-facing application, upload/review screens, dashboards, visualizations and module integration.

## Document intelligence development

The `document-intelligence` branch contains the initial document intelligence implementation. It extracts draft transaction data from receipts and invoices. Farmers must review OCR results before records are used for financial decisions.

## Core principle

A high expense is not automatically a financial loss. FairFarm AI should flag possible inefficiencies for investigation and show the assumptions behind any estimated savings. Actual profit calculations also require sales/revenue records; cost optimization may require crop, acreage, yield and resource constraints.
## Financial Analytics Engine (Member 2)

The Financial Analytics Engine processes verified farming transactions to calculate actual profitability and identify potential financial inefficiencies.

### Core Features

1. **Financial Calculator:** Calculates total expenses, revenue, net profit and production-related financial metrics.
2. **Cost Analyzer:** Analyzes farming expenses and cost categories.
3. **Loss Detector:** Identifies potential hidden financial losses and unusual cost patterns.
4. **Forecasting Model:** Supports financial forecasting.
5. **Optimization Engine:** Evaluates feasible resource allocation options and potential savings.
6. **Profitability Analyzer:** Evaluates farm profitability.
7. **Recommendation Engine:** Generates financial recommendations.

### Database

The project uses SQLite for financial data storage.

Main database tables:
- Farms
- Seasons
- Transactions
- Production
- Operating Constraints
- Sales

### Project Structure

```text
financial_engine/
├── database.py
├── financial_calculator.py
├── cost_analyzer.py
├── loss_detector.py
├── forecasting_model.py
├── optimization_engine.py
├── profitability_analyzer.py
├── recommendation_engine.py
└── __init__.py
```

### Testing

Run the project tests:

```bash
python -m pytest -v
```

Latest integration test result: **9 passed**.

### Financial Accuracy

- Pending transactions are excluded from verified financial calculations.
- Financial calculations use recorded transaction data.
- Potential savings are estimates, not guaranteed profits.
- Actual profitability requires reliable income and expense records.
