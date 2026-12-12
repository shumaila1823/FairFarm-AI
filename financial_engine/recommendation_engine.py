class RecommendationEngine:
    def generate(self, flags, scenario_result=None):
        messages = []
        for flag in flags:
            kind = flag.get("type")
            if kind == "possible_duplicate":
                messages.append("Review the repeated transaction pair before counting both as separate expenses.")
            elif kind == "unusually_high_unit_price":
                messages.append("Get a comparable quotation and verify product quality, quantity and supplier terms.")
            elif kind == "category_spike":
                messages.append("Review this category's spending against acreage, input quantities and prior seasons.")
            elif kind == "amount_mismatch":
                messages.append("Check the receipt total, quantity and unit price; correct the record if needed.")
        best = (scenario_result or {}).get("best_feasible_option")
        if best and best.get("estimated_saving", 0) > 0:
            messages.append(f"'{best['name']}' may save PKR {best['estimated_saving']:,.2f}, subject to its assumptions.")
        return messages or ["Continue recording verified sales and expenses; no action is inferred from current data."]
