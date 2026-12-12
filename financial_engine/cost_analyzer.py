class CostAnalyzer:
    def __init__(self, db):
        self.db = db

    def compare_category_to_history(self, farm_id, season, category, threshold_percent=25):
        current_rows = self.db.transactions(farm_id, season)
        current = sum(float(t["amount"]) for t in current_rows
                      if t["transaction_type"] == "expense" and t["category"] == category.lower())
        seasons = self.db.query_all(
            "SELECT DISTINCT season FROM transactions WHERE farm_id=? AND season<>? "
            "AND verification_status='verified'", (farm_id, str(season)))
        historical = []
        for item in seasons:
            rows = self.db.transactions(farm_id, item["season"])
            historical.append(sum(float(t["amount"]) for t in rows
                if t["transaction_type"] == "expense" and t["category"] == category.lower()))
        baseline = sum(historical)/len(historical) if historical else None
        change = (current-baseline)/baseline*100 if baseline not in (None, 0) else None
        return {"category": category.lower(), "current_spending": round(current, 2),
                "historical_average": round(baseline, 2) if baseline is not None else None,
                "change_percent": round(change, 2) if change is not None else None,
                "threshold_percent": threshold_percent,
                "flag": bool(change is not None and change > threshold_percent),
                "historical_seasons_compared": len(historical)}
