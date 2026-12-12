from financial_engine.optimization_engine import OptimizationEngine

def test_feasible_option_and_saving():
    result = OptimizationEngine().evaluate(30000,[
        {"name":"Lower cost","cost":25000,"water_units":10},
        {"name":"Too much water","cost":20000,"water_units":120}
    ],{"budget":40000,"water_units":100})
    assert result["best_feasible_option"]["name"] == "Lower cost"
    assert result["best_feasible_option"]["estimated_saving"] == 5000
    assert result["alternatives"][1]["feasible"] is False

def test_negative_cost_rejected():
    try:
        OptimizationEngine().evaluate(-1,[])
        assert False
    except ValueError:
        assert True
