class OptimizationEngine:
    """Compare alternatives against user-supplied budget, land, water and labour limits."""
    def evaluate(self, current_cost, alternatives, constraints=None):
        if float(current_cost) < 0:
            raise ValueError("current_cost cannot be negative")
        constraints = constraints or {}
        results = []
        for option in alternatives:
            cost = float(option.get("cost", -1))
            if cost < 0:
                continue
            reasons = []
            for key in ("land_acres", "water_units", "labour_days"):
                limit, required = constraints.get(key), option.get(key)
                if limit is not None and required is not None and float(required) > float(limit):
                    reasons.append(f"{key}: required {required}, available {limit}")
            budget = constraints.get("budget")
            if budget is not None and cost > float(budget):
                reasons.append(f"cost {cost} exceeds budget {budget}")
            feasible = not reasons
            results.append({"name":option.get("name","Alternative"), "cost":round(cost,2),
                "feasible":feasible, "reasons_not_feasible":reasons,
                "estimated_saving":round(float(current_cost)-cost,2) if feasible else None,
                "saving_percent":round((float(current_cost)-cost)/float(current_cost)*100,2)
                    if feasible and float(current_cost)>0 else None,
                "assumptions":option.get("assumptions",[])})
        feasible = [x for x in results if x["feasible"]]
        best = min(feasible, key=lambda x:x["cost"]) if feasible else None
        return {"current_cost":round(float(current_cost),2), "alternatives":results,
            "best_feasible_option":best,
            "note":"Savings are estimates, not guarantees. Compare equivalent quantity, quality, timing and service."}
