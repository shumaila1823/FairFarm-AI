from pathlib import Path
from streamlit.testing.v1 import AppTest
from financial_engine.database import Database


def test_farmer_workflow(tmp_path, monkeypatch):
    path = tmp_path / "demo.db"
    monkeypatch.setenv("FAIRFARM_DB", str(path))
    app = AppTest.from_file("app.py", default_timeout=15).run()

    def visit(name):
        app.radio[0].set_value(name).run()
        assert not app.exception

    visit("Upload receipts")
    app.file_uploader[0].upload("sample.pdf", Path("sample_receipt.pdf").read_bytes(), "application/pdf").run()
    app.button[0].click().run()
    assert app.number_input[0].value == 14000
    app.button[-1].click().run()
    assert app.error and not Database(path).query_all("SELECT * FROM transactions")
    app.number_input[1].set_value(2.)
    app.number_input[2].set_value(7000.)
    app.checkbox[0].check()
    app.button[0].click().run()
    assert Database(path).query_one("SELECT unit_price FROM transactions")["unit_price"] == 7000
    visit("Dashboard")
    assert app.metric[2].value == "—"
    visit("Manual entry")
    app.selectbox[0].set_value("income")
    for field, value in zip(app.text_input, ["2026-12-01", "Mango sale", "sales"]):
        field.set_value(value)
    app.number_input[0].set_value(20000.)
    app.checkbox[0].check()
    app.button[0].click().run()
    visit("Dashboard")
    assert app.metric[2].value == "6,000.00"
    visit("Financial analysis")
    visit("Possible losses")
    visit("Compare options")
    app.number_input[0].set_value(12000.)
    app.number_input[1].set_value(13000.).run()
    app.checkbox[0].check().run()
    assert "2,000" in app.success[0].value
    visit("Reports")
    assert len(app.get("download_button")) == 2
