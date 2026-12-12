PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS farms (
  farm_id TEXT PRIMARY KEY, farm_name TEXT NOT NULL, land_acres REAL, location TEXT
);
CREATE TABLE IF NOT EXISTS seasons (
  farm_id TEXT NOT NULL,
  season TEXT NOT NULL,
  crop_name TEXT,
  start_date TEXT,
  end_date TEXT,
  PRIMARY KEY (farm_id, season),
  FOREIGN KEY (farm_id) REFERENCES farms(farm_id)
);
CREATE TABLE IF NOT EXISTS transactions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  transaction_date TEXT, description TEXT NOT NULL, category TEXT NOT NULL,
  transaction_type TEXT NOT NULL CHECK(transaction_type IN ('expense','income')),
  quantity REAL, unit TEXT, unit_price REAL, amount REAL NOT NULL CHECK(amount >= 0),
  currency TEXT DEFAULT 'PKR', supplier TEXT, farm_id TEXT NOT NULL, season TEXT NOT NULL,
  verification_status TEXT NOT NULL DEFAULT 'pending', source_document TEXT,
  FOREIGN KEY (farm_id) REFERENCES farms(farm_id)
);
CREATE INDEX IF NOT EXISTS idx_transactions_farm_season
ON transactions(farm_id, season);
CREATE TABLE IF NOT EXISTS sales (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  farm_id TEXT NOT NULL,
  season TEXT NOT NULL,
  sale_date TEXT,
  crop_name TEXT,
  quantity REAL,
  unit TEXT,
  unit_price REAL,
  total_amount REAL NOT NULL CHECK(total_amount >= 0),
  buyer TEXT,
  FOREIGN KEY (farm_id) REFERENCES farms(farm_id)
);
CREATE TABLE IF NOT EXISTS production (
  id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id TEXT NOT NULL, season TEXT NOT NULL,
  crop_name TEXT NOT NULL, quantity REAL NOT NULL, unit TEXT,
  FOREIGN KEY (farm_id) REFERENCES farms(farm_id)
);
CREATE TABLE IF NOT EXISTS operating_constraints (
  farm_id TEXT NOT NULL, season TEXT NOT NULL, budget REAL, land_acres REAL,
  water_units REAL, labour_days REAL, PRIMARY KEY (farm_id, season),
  FOREIGN KEY (farm_id) REFERENCES farms(farm_id)
);