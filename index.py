
import os
from datetime import date

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from financial_engine.database import Database
from financial_engine.financial_calculator import FinancialCalculator
from financial_engine.loss_detector import LossDetector
from financial_engine.recommendation_engine import RecommendationEngine

app = FastAPI(
    title="FairFarm AI API",
    description="Financial intelligence API for FairFarm AI",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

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


@app.get("/")
def home():
    return {
        "message": "Welcome to FairFarm AI API",
        "status": "running"
    }


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "project": "FairFarm AI"
    }


@app.get("/api/dashboard")
def dashboard(
    farm_id: str = "FARM-001",
    season: str = "2026"
):
    try:
        calculator = FinancialCalculator(db)
        summary = calculator.summary(farm_id, season)

        flags = LossDetector(db).detect(farm_id, season)
        recommendations = RecommendationEngine().generate(flags)

        return {
            "farm_id": farm_id,
            "season": season,
            "financial_summary": summary,
            "possible_losses": flags,
            "recommendations": recommendations
        }

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/transactions")
def create_transaction(item: TransactionInput):
    if item.transaction_type not in ("expense", "income"):
        raise HTTPException(
            status_code=400,
            detail="Type must be expense or income."
        )

    if not item.confirmed:
        raise HTTPException(
            status_code=400,
            detail="Please confirm that you reviewed this entry."
        )

    if not item.description.strip() or not item.category.strip():
        raise HTTPException(
            status_code=400,
            detail="Description and category are required."
        )

    if not item.farm_id.strip() or not item.season.strip():
        raise HTTPException(
            status_code=400,
            detail="Farm ID and season are required."
        )

    record = {
        "transaction_date": item.transaction_date.isoformat(),
        "description": item.description.strip(),
        "category": item.category.strip().lower(),
        "transaction_type": item.transaction_type,
        "amount": round(item.amount, 2),
        "quantity": item.quantity,
        "unit": item.unit,
        "unit_price": item.unit_price,
        "currency": "PKR",
        "supplier": item.supplier,
        "farm_id": item.farm_id.strip(),
        "season": item.season.strip(),
        "verification_status": "verified",
        "source_document": None
    }

    try:
        with db.connect() as connection:
            connection.execute(
                "INSERT OR IGNORE INTO farms(farm_id, farm_name) VALUES (?, ?)",
                (record["farm_id"], record["farm_id"])
            )
            connection.execute(
                "INSERT OR IGNORE INTO seasons(farm_id, season) VALUES (?, ?)",
                (record["farm_id"], record["season"])
            )

        saved_id = db.add_transaction(record)

        return {
            "message": "Transaction saved successfully.",
            "transaction_id": saved_id,
            "verification_status": "verified"
        }

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
