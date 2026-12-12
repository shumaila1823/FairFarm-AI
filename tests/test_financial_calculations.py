from financial_engine.database import Database
from financial_engine.financial_calculator import FinancialCalculator

def setup_db(tmp_path):
    db = Database(str(tmp_path/"test.db"))
    db.initialize()
    db.add_farm("F1","Test Farm",5)
    db.add_season("F1","2026","Wheat")
    return db

def test_financial_summary(tmp_path):
    db = setup_db(tmp_path)
    base = {"transaction_date":"2026-01-01","description":"Seed","category":"seeds",
        "transaction_type":"expense","quantity":2,"unit":"bags","unit_price":100,
        "amount":200,"farm_id":"F1","season":"2026","verification_status":"verified"}
    db.add_transaction(base)
    db.add_transaction(dict(base,description="Sale",category="crop_sales",
        transaction_type="income",amount=1000,unit_price=500))
    db.add_production("F1","2026","Wheat",10,"kg")
    result = FinancialCalculator(db).summary("F1","2026")
    assert result["total_expenses"] == 200
    assert result["total_revenue"] == 1000
    assert result["net_operating_profit"] == 800
    assert result["cost_per_acre"] == 40
    assert result["cost_per_output_unit"] == 20

def test_pending_records_excluded(tmp_path):
    db = setup_db(tmp_path)
    db.add_transaction({"transaction_date":"2026-01-01","description":"Pending",
        "category":"fertilizer","transaction_type":"expense","amount":500,
        "farm_id":"F1","season":"2026","verification_status":"pending"})
    assert FinancialCalculator(db).summary("F1","2026")["total_expenses"] == 0
