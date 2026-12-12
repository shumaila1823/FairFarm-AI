from collections import defaultdict
from .cost_analyzer import CostAnalyzer

class LossDetector:
    """Transparent rules. A warning is an investigation lead, not proof of waste."""
    def __init__(self, db):
        self.db = db
        self.cost_analyzer = CostAnalyzer(db)

    def detect(self, farm_id, season, price_threshold_percent=30, spike_threshold_percent=25):
        tx = self.db.transactions(farm_id, season)
        flags, seen = [], {}
        for t in tx:
            if t["transaction_type"] != "expense":
                continue
            key = (t["transaction_date"], (t["supplier"] or "").strip().lower(),
                   round(float(t["amount"]), 2), (t["description"] or "").strip().lower())
            if key in seen:
                flags.append({"type":"possible_duplicate", "severity":"high",
                    "transaction_id":t["id"], "related_transaction_id":seen[key],
                    "explanation":"Same date, supplier, description and amount recur; verify whether this is a duplicate."})
            else:
                seen[key] = t["id"]
            if float(t["amount"]) == 0:
                flags.append({"type":"zero_amount", "severity":"medium",
                    "transaction_id":t["id"], "explanation":"Expense amount is zero; check the source record."})
            if t["quantity"] is not None and t["unit_price"] is not None:
                expected = float(t["quantity"]) * float(t["unit_price"])
                if expected and abs(expected-float(t["amount"]))/expected > .05:
                    flags.append({"type":"amount_mismatch", "severity":"medium",
                        "transaction_id":t["id"], "explanation":"Quantity × unit price differs from amount by more than 5%."})

        groups = defaultdict(list)
        for t in tx:
            if t["transaction_type"] == "expense" and t["unit_price"] is not None:
                groups[(t["category"], t["unit"])].append(t)
        for (category, unit), rows in groups.items():
            prices = sorted(float(r["unit_price"]) for r in rows)
            if len(prices) < 3:
                continue
            n = len(prices)
            median = prices[n//2] if n % 2 else (prices[n//2-1]+prices[n//2])/2
            for t in rows:
                price = float(t["unit_price"])
                if median and (price-median)/median*100 > price_threshold_percent:
                    flags.append({"type":"unusually_high_unit_price", "severity":"medium",
                        "transaction_id":t["id"], "category":category, "unit":unit,
                        "unit_price":price, "comparison_median":round(median,2),
                        "explanation":"Unit price is above the within-record median. Compare quality, quantity and supplier terms."})

        categories = {t["category"] for t in tx if t["transaction_type"] == "expense"}
        for category in categories:
            result = self.cost_analyzer.compare_category_to_history(
                farm_id, season, category, spike_threshold_percent)
            if result["flag"]:
                flags.append({"type":"category_spike", "severity":"medium", **result,
                    "explanation":"Spending exceeds this farm's historical average; check acreage, input use and prices."})
        return flags or [{"type":"no_rule_triggered", "severity":"info",
            "explanation":"No configured rule was triggered. This does not prove that every cost is optimal."}]
