from .financial_calculator import FinancialCalculator

class ProfitabilityAnalyzer:
    def __init__(self, db):
        self.calculator = FinancialCalculator(db)

    def season_report(self, farm_id, season):
        result = self.calculator.summary(farm_id, season)
        result["cost_breakdown"] = self.calculator.cost_breakdown(farm_id, season)
        profit = result["net_operating_profit"]
        result["status"] = ("incomplete" if profit is None else
                            "profitable" if profit > 0 else
                            "break_even" if profit == 0 else "operating_loss")
        return result
