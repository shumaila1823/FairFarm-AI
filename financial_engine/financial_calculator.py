from collections import defaultdict

class FinancialCalculator:
    def __init__(self, db):
        self.db = db

    def summary(self, farm_id, season, include_unverified=False):
        tx = self.db.transactions(farm_id, season, include_unverified)
        expenses = sum(float(t["amount"]) for t in tx if t["transaction_type"] == "expense")
        income = sum(float(t["amount"]) for t in tx if t["transaction_type"] == "income")
        sales = self.db.query_all(
            "SELECT total_amount FROM sales WHERE farm_id=? AND season=?", (farm_id, str(season)))
        sales_revenue = sum(float(s["total_amount"]) for s in sales)
        revenue = income + sales_revenue
        farm = self.db.query_one("SELECT * FROM farms WHERE farm_id=?", (farm_id,))
        production = self.db.query_all(
            "SELECT quantity,unit FROM production WHERE farm_id=? AND season=?", (farm_id, str(season)))
        output = sum(float(p["quantity"]) for p in production)
        land = farm.get("land_acres") if farm else None
        warnings = []
        if revenue == 0:
            warnings.append("No income or sales recorded; actual profit cannot be established.")
        if not land or land <= 0:
            warnings.append("Land area missing; cost per acre unavailable.")
        if output <= 0:
            warnings.append("Production quantity missing; cost per output unit unavailable.")
        return {
            "farm_id": farm_id, "season": str(season), "currency": tx[0]["currency"] if tx else "PKR",
            "total_expenses": round(expenses, 2), "total_income_transactions": round(income, 2),
            "sales_revenue": round(sales_revenue, 2), "total_revenue": round(revenue, 2),
            "gross_margin": round(revenue-expenses, 2) if revenue > 0 else None,
            "net_operating_profit": round(revenue-expenses, 2) if revenue > 0 else None,
            "cost_per_acre": round(expenses/land, 2) if land and land > 0 else None,
            "cost_per_output_unit": round(expenses/output, 2) if output > 0 else None,
            "production_quantity": output, "record_count": len(tx),
            "missing_data_warnings": warnings
        }

    def cost_breakdown(self, farm_id, season):
        totals = defaultdict(float)
        for t in self.db.transactions(farm_id, season):
            if t["transaction_type"] == "expense":
                totals[t["category"]] += float(t["amount"])
        return [{"category": k, "amount": round(v, 2)}
                for k, v in sorted(totals.items(), key=lambda x: x[1], reverse=True)]
