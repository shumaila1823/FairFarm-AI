import os
from datetime import date
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from financial_engine.database import Database
from financial_engine.financial_calculator import FinancialCalculator
from financial_engine.loss_detector import LossDetector
from financial_engine.recommendation_engine import RecommendationEngine
from financial_engine.optimization_engine import OptimizationEngine
from document_ai.receipt_extractor import extract_receipt_fields

app = FastAPI(title="FairFarm AI API", description="Financial intelligence API for FairFarm AI", version="1.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False, allow_methods=["*"], allow_headers=["*"])
db = Database(os.getenv("FAIRFARM_DB", "data/fairfarm.db"))
db.initialize()


class TransactionInput(BaseModel):
    transaction_date: date
    description: str = Field(min_length=1)
    category: str = Field(min_length=1)
    transaction_type: str
    amount: float = Field(gt=0)
    farm_id: str = "FARM-001"
    season: str = "2026"
    quantity: float | None = None
    unit: str | None = None
    unit_price: float | None = None
    supplier: str | None = None
    confirmed: bool = False


class ReceiptTextInput(BaseModel):
    text: str = Field(min_length=1, max_length=100000)
    source_name: str = "receipt"
    

class ReceiptConfirmInput(BaseModel):
    transaction_date: date
    description: str = Field(min_length=1)
    category: str = Field(min_length=1)
    amount: float = Field(gt=0)
    supplier: str | None = None
    source_document: str | None = None
    farm_id: str = "FARM-001"
    season: str = "2026"
    confirmed: bool = False


class CompareInput(BaseModel):
    category: str = Field(min_length=1)
    alternative_name: str = Field(min_length=1)
    alternative_cost: float = Field(ge=0)
    budget: float | None = Field(default=None, ge=0)
    land_acres: float | None = Field(default=None, ge=0)
    water_units: float | None = Field(default=None, ge=0)
    labour_days: float | None = Field(default=None, ge=0)
    alternative_land_acres: float | None = Field(default=None, ge=0)
    alternative_water_units: float | None = Field(default=None, ge=0)
    alternative_labour_days: float | None = Field(default=None, ge=0)
    equivalent_conditions: bool = False
    farm_id: str = "FARM-001"
    season: str = "2026"


def save_verified_transaction(record):
    with db.connect() as connection:
        connection.execute("INSERT OR IGNORE INTO farms(farm_id, farm_name) VALUES (?, ?)", (record["farm_id"], record["farm_id"]))
        connection.execute("INSERT OR IGNORE INTO seasons(farm_id, season) VALUES (?, ?)", (record["farm_id"], str(record["season"])))
    return db.add_transaction(record)


@app.get("/")
def home():
    return {"message": "Welcome to FairFarm AI API", "status": "running"}


@app.get("/api/health")
def health():
    return {"status": "healthy", "project": "FairFarm AI"}


@app.get("/api/dashboard")
def dashboard(farm_id: str = "FARM-001", season: str = "2026"):
    try:
        calculator = FinancialCalculator(db)
        summary = calculator.summary(farm_id, season)
        flags = LossDetector(db).detect(farm_id, season)
        recommendations = RecommendationEngine().generate(flags)
        return {"farm_id": farm_id, "season": season, "financial_summary": summary,
                "possible_losses": flags, "recommendations": recommendations}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/cost-breakdown")
def cost_breakdown(farm_id: str = "FARM-001", season: str = "2026"):
    try:
        return FinancialCalculator(db).cost_breakdown(farm_id, season)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/receipts/parse")
def parse_receipt(item: ReceiptTextInput):
    try:
        return extract_receipt_fields(item.text, item.source_name)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not read receipt text: {exc}")


@app.post("/api/receipts/confirm")
def confirm_receipt(item: ReceiptConfirmInput):
    if not item.confirmed:
        raise HTTPException(status_code=400, detail="Review the receipt and confirm before saving.")
    record = {
        "transaction_date": item.transaction_date.isoformat(),
        "description": item.description.strip(),
        "category": item.category.strip().lower(),
        "transaction_type": "expense",
        "amount": round(item.amount, 2),
        "currency": "PKR",
        "supplier": item.supplier,
        "farm_id": item.farm_id.strip(),
        "season": str(item.season).strip(),
        "verification_status": "verified",
        "source_document": item.source_document,
    }
    try:
        saved_id = save_verified_transaction(record)
        return {"message": "Reviewed receipt saved successfully.", "transaction_id": saved_id, "verification_status": "verified"}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/transactions")
def create_transaction(item: TransactionInput):
    if item.transaction_type not in ("expense", "income"):
        raise HTTPException(status_code=400, detail="Type must be expense or income.")
    if not item.confirmed:
        raise HTTPException(status_code=400, detail="Please confirm that you reviewed this entry.")
    if not item.description.strip() or not item.category.strip():
        raise HTTPException(status_code=400, detail="Description and category are required.")
    if not item.farm_id.strip() or not item.season.strip():
        raise HTTPException(status_code=400, detail="Farm ID and season are required.")
    record = {
        "transaction_date": item.transaction_date.isoformat(), "description": item.description.strip(),
        "category": item.category.strip().lower(), "transaction_type": item.transaction_type,
        "amount": round(item.amount, 2), "quantity": item.quantity, "unit": item.unit,
        "unit_price": item.unit_price, "currency": "PKR", "supplier": item.supplier,
        "farm_id": item.farm_id.strip(), "season": item.season.strip(),
        "verification_status": "verified", "source_document": None,
    }
    try:
        saved_id = save_verified_transaction(record)
        return {"message": "Transaction saved successfully.", "transaction_id": saved_id, "verification_status": "verified"}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/compare")
def compare_options(item: CompareInput):
    if not item.equivalent_conditions:
        raise HTTPException(status_code=400, detail="Confirm that quantity, quality, timing and service are equivalent.")
    try:
        breakdown = FinancialCalculator(db).cost_breakdown(item.farm_id, item.season)
        match = next((row for row in breakdown if row["category"].lower() == item.category.strip().lower()), None)
        if not match or float(match["amount"]) <= 0:
            raise HTTPException(status_code=400, detail="No verified expense exists for this category and season. Add a verified expense first.")
        constraints = {k: v for k, v in {
            "budget": item.budget, "land_acres": item.land_acres,
            "water_units": item.water_units, "labour_days": item.labour_days
        }.items() if v is not None}
        alternative = {
            "name": item.alternative_name, "cost": item.alternative_cost,
            "land_acres": item.alternative_land_acres,
            "water_units": item.alternative_water_units,
            "labour_days": item.alternative_labour_days,
            "assumptions": ["Based on the supplied alternative quote and operating limits."]
        }
        result = OptimizationEngine().evaluate(match["amount"], [alternative], constraints)
        result["category"] = match["category"]
        return result
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
