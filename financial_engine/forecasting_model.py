from collections import defaultdict

class CostForecaster:
    """Three-month moving-average baseline; requires at least three monthly observations."""
    def forecast_monthly_expense(self, transactions, category, periods=1):
        monthly = defaultdict(float)
        for t in transactions:
            if t["transaction_type"] == "expense" and t["category"] == category.lower():
                monthly[str(t["transaction_date"])[:7]] += float(t["amount"])
        values = [monthly[k] for k in sorted(monthly)]
        if len(values) < 3:
            return {"category":category, "forecast":None,
                    "message":"At least 3 months of records are required."}
        avg = sum(values[-3:])/3
        return {"category":category, "method":"3-month moving average",
            "observations":len(values), "forecast_per_month":round(avg,2),
            "periods":periods, "forecast_total":round(avg*periods,2),
            "warning":"Baseline estimate; seasonal changes are not modelled."}
