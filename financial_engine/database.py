import sqlite3
from pathlib import Path

SCHEMA = Path(__file__).resolve().parent.parent / "database" / "schema.sql"

class Database:
    """SQLite data layer for FairFarm AI."""
    def __init__(self, db_path="data/fairfarm.db"):
        self.db_path = str(db_path)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

    def connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def initialize(self):
        with self.connect() as conn:
            conn.executescript(SCHEMA.read_text(encoding="utf-8"))

    def add_farm(self, farm_id, farm_name, land_acres=None, location=None):
        with self.connect() as c:
            c.execute("INSERT OR REPLACE INTO farms VALUES (?,?,?,?)",
                      (farm_id, farm_name, land_acres, location))

    def add_season(self, farm_id, season, crop_name=None, start_date=None, end_date=None):
        with self.connect() as c:
            c.execute("""INSERT OR REPLACE INTO seasons
                VALUES (?,?,?,?,?)""", (farm_id, str(season), crop_name, start_date, end_date))

    def add_transaction(self, record):
        required = ["transaction_date", "description", "category", "transaction_type",
                    "amount", "farm_id", "season"]
        missing = [k for k in required if record.get(k) in (None, "")]
        if missing:
            raise ValueError("Missing required fields: " + ", ".join(missing))
        if record["transaction_type"] not in ("expense", "income"):
            raise ValueError("transaction_type must be expense or income")
        amount = float(record["amount"])
        if amount < 0:
            raise ValueError("amount cannot be negative")
        with self.connect() as c:
            cur = c.execute("""INSERT INTO transactions
                (transaction_date,description,category,transaction_type,quantity,unit,
                 unit_price,amount,currency,supplier,farm_id,season,verification_status,source_document)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (record["transaction_date"], record["description"], record["category"].lower(),
                 record["transaction_type"], record.get("quantity"), record.get("unit"),
                 record.get("unit_price"), amount, record.get("currency", "PKR"),
                 record.get("supplier"), record["farm_id"], str(record["season"]),
                 record.get("verification_status", "pending"), record.get("source_document")))
            return cur.lastrowid

    def add_sale(self, farm_id, season, sale_date, crop_name, quantity, unit, unit_price):
        with self.connect() as c:
            cur = c.execute("""INSERT INTO sales
                (farm_id,season,sale_date,crop_name,quantity,unit,unit_price,total_amount)
                VALUES (?,?,?,?,?,?,?,?)""",
                (farm_id, str(season), sale_date, crop_name, quantity, unit, unit_price,
                 float(quantity) * float(unit_price)))
            return cur.lastrowid

    def add_production(self, farm_id, season, crop_name, quantity, unit):
        with self.connect() as c:
            cur = c.execute("""INSERT INTO production
                (farm_id,season,crop_name,quantity,unit) VALUES (?,?,?,?,?)""",
                (farm_id, str(season), crop_name, quantity, unit))
            return cur.lastrowid

    def add_constraints(self, farm_id, season, budget=None, land_acres=None,
                        water_units=None, labour_days=None):
        with self.connect() as c:
            c.execute("""INSERT OR REPLACE INTO operating_constraints
                VALUES (?,?,?,?,?,?)""",
                (farm_id, str(season), budget, land_acres, water_units, labour_days))

    def transactions(self, farm_id, season, include_unverified=False):
        sql = "SELECT * FROM transactions WHERE farm_id=? AND season=?"
        args = [farm_id, str(season)]
        if not include_unverified:
            sql += " AND verification_status='verified'"
        sql += " ORDER BY transaction_date,id"
        with self.connect() as c:
            return [dict(x) for x in c.execute(sql, args).fetchall()]

    def query_all(self, sql, params=()):
        with self.connect() as c:
            return [dict(x) for x in c.execute(sql, params).fetchall()]

    def query_one(self, sql, params=()):
        with self.connect() as c:
            row = c.execute(sql, params).fetchone()
            return dict(row) if row else None
