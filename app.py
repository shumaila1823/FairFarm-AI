"""FairFarm AI • Member 3 • Malaika Mushtaq"""
import hashlib
import os
import sqlite3
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
import streamlit as st
from document_ai.document_processor import process_document
from financial_engine.database import Database
from financial_engine.financial_calculator import FinancialCalculator
from financial_engine.loss_detector import LossDetector
from financial_engine.optimization_engine import OptimizationEngine
from financial_engine.recommendation_engine import RecommendationEngine

st.set_page_config(page_title="FairFarm AI", page_icon="🌱", layout="wide")
state = st.session_state
db = Database(os.getenv("FAIRFARM_DB", "data/fairfarm.db"))
calc = FinancialCalculator(db)
recommend = RecommendationEngine()
pages = ["Dashboard", "Upload receipts", "Manual entry", "Financial analysis",
         "Possible losses", "Compare options", "Reports"]


def review(draft, key, source=None):
    def field(label, name):
        return st.text_input(label, str(draft.get(name) or ""), key=key+name).strip()

    def number(label, name):
        value = draft.get(name)
        return st.number_input(label, value=float(value) if value is not None else None,
                               min_value=0.0, key=key+name)

    with st.form(key):
        a, b = st.columns(2)
        with a:
            kind = st.selectbox("Type", ["expense", "income"])
            when = field("Date (YYYY-MM-DD)", "transaction_date")
            desc = field("Description", "description")
            cat = field("Category (e.g. fertilizer or sales)", "category")
            supplier = field("Supplier or buyer (optional)", "supplier")
        with b:
            amount = number("Total (PKR)", "amount")
            qty = number("Quantity (optional)", "quantity")
            unit = field("Unit (optional)", "unit")
            price = number("Price per unit (optional)", "unit_price")
        confirmed = st.checkbox("I checked this entry, including its date and PKR total.")
        if not st.form_submit_button("Save verified entry", type="primary"):
            return
    try:
        when = date.fromisoformat(when).isoformat()
    except ValueError:
        st.error("Enter a valid date such as 2026-12-01.")
        return
    if not (confirmed and desc and cat and amount and round(amount, 2) > 0):
        st.error("Provide a description, category and positive total, then confirm your review.")
        return
    record = dict(transaction_date=when, description=desc, category=cat.lower(),
                  transaction_type=kind, quantity=qty, unit=unit or None, unit_price=price,
                  amount=round(amount, 2), currency="PKR", supplier=supplier or None,
                  farm_id=farm, season=season, verification_status="verified", source_document=source)
    with db.connect() as c:
        c.execute("INSERT OR IGNORE INTO farms(farm_id,farm_name) VALUES (?,?)", (farm, farm))
        c.execute("INSERT OR IGNORE INTO seasons(farm_id,season) VALUES (?,?)", scope)
    saved = db.add_transaction(record)
    state[key+"saved"] = saved
    state.notice = f"Saved entry #{saved}. Open Dashboard to see updated totals."
    st.rerun()


def upload():
    file = st.file_uploader("Choose a receipt or invoice (up to 10 MB)", type=["pdf","png","jpg","jpeg"])
    if not file:
        st.info("Try sample_receipt.pdf or use Manual entry.")
        return
    if file.size > 10_000_000:
        st.error("Choose a smaller file.")
        return
    key = str(scope) + hashlib.sha256(file.getvalue()).hexdigest()
    if state.get("file_key") != key:
        if not st.button("Read receipt", type="primary"):
            return
        try:
            with TemporaryDirectory() as folder, st.spinner("Reading receipt…"):
                p = Path(folder) / ("receipt" + Path(file.name).suffix.lower())
                p.write_bytes(file.getvalue())
                state.result = process_document(p, farm_id=farm, season=season)
                state.file_key = key
        except Exception:
            st.error("Could not read this file. Try a clear image or an unlocked PDF. Check Tesseract and Poppler installation, or enter it manually.")
            return
    result = state.result
    with st.expander("Check extracted text"):
        st.text(result["raw_text"])
    total = result["receipt_summary"]["total_amount"]
    items = result["transactions"]
    if not items:
        st.warning("No items detected. Fill in the receipt manually below.")
        items = [{"data": {}}]
    if total is not None:
        st.write("Detected receipt total", total)
        if abs(sum(float(x["data"].get("amount") or 0) for x in items)-total) > .01:
            st.warning("Draft amounts differ from the receipt total. Check for taxes and repeated lines.")
    st.info("Review and save each valid line separately. Skip duplicate lines and subtotals. Only PKR is supported.")
    remaining = [i for i in range(len(items)) if key+str(i)+"saved" not in state]
    if remaining:
        i = st.selectbox("Draft line", remaining, format_func=lambda n: f"Line {n+1}")
        review(items[i]["data"], key+str(i), Path(file.name).name)
    else:
        st.success("All lines saved in this session.")


def compare(costs):
    category = st.selectbox("Expense category", list(costs))
    current = costs[category]
    st.metric("Recorded category total", f"PKR {current:,.2f}")
    st.caption("Compare the same quantity, quality, timing and expected yield. Include delivery and fees.")
    quote = st.number_input("Alternative total (PKR)", min_value=0., value=None)
    budget = st.number_input("Available budget (PKR)", min_value=0., value=None)
    if quote is None or budget is None or not st.checkbox("The alternative meets my land, water, labour and service needs."):
        return
    result = OptimizationEngine().evaluate(current, [dict(name="New quote", cost=quote,
        assumptions=["Equivalent output and service", "All charges included"])], {"budget": budget})
    option = result["alternatives"][0]
    st.caption(result["note"])
    if not option["feasible"]:
        st.warning("This quote exceeds your budget.")
    elif quote >= current:
        st.info(f"Extra cost of PKR {quote-current:,.2f}. No saving.")
    else:
        st.success(recommend.generate([], result)[0])


def summary(label):
    s = calc.summary(farm, label)
    return {"Season": label, "Revenue": s["total_revenue"] or None,
            "Expenses": s["total_expenses"] or None,
            "Estimated profit": s["net_operating_profit"] if s["total_expenses"] else None}


def show():
    db.initialize()
    if "notice" in state:
        st.success(state.pop("notice"))
    if page == pages[1]:
        return upload()
    if page == pages[2]:
        st.caption("Record each sale only once. Leave unknown optional fields blank.")
        return review({}, str(scope)+"manual"+str(len(db.transactions(*scope))))
    rows = db.transactions(*scope)
    totals = summary(season)
    if not rows and not totals["Revenue"]:
        st.info("Start with Upload receipts or Manual entry. Add both sales and expenses to estimate profit.")
        return
    if any(r["currency"] != "PKR" for r in rows):
        st.error("Review non-PKR records before calculating totals.")
        return
    if totals["Estimated profit"] is None:
        st.warning("Income or costs are missing. Profit is unavailable.")
    costs = {x["category"]: x["amount"] for x in calc.cost_breakdown(*scope)}
    flags = LossDetector(db).detect(*scope)
    table = pd.DataFrame(rows)
    if page == pages[0]:
        for col, (name, value) in zip(st.columns(3), list(totals.items())[1:]):
            col.metric(name, "—" if value is None else f"{value:,.2f}", border=True)
        st.caption("PKR • Estimates use recorded sales and verified entries only. Missing records can change the result.")
        if costs:
            st.subheader("Where the money went")
            st.bar_chart(pd.Series(costs, name="PKR"), color="#18765A", horizontal=True)
        st.subheader("Recent verified entries")
        if rows:
            st.dataframe(table.iloc[::-1].head(10), hide_index=True)
    elif page == pages[3]:
        labels = db.query_all("""SELECT season FROM transactions WHERE farm_id=? AND verification_status='verified'
                               UNION SELECT season FROM sales WHERE farm_id=? ORDER BY season""", (farm, farm))
        history = pd.DataFrame([summary(x["season"]) for x in labels]).set_index("Season")
        st.write("Season comparison in PKR")
        st.dataframe(history)
        if len(history)>1:
            st.bar_chart(history[["Revenue","Expenses"]], stack=False)
        else:
            st.info("Enter records for another season under the same farm to compare.")
        if costs:
            st.table(calc.cost_breakdown(*scope))
        for warning in calc.summary(*scope)["missing_data_warnings"]:
            st.caption(warning)
    elif page == pages[4]:
        st.caption("Warnings need investigation. Category comparisons include all other recorded seasons, even incomplete ones.")
        for flag in flags:
            with st.container(border=True):
                st.subheader(flag["type"].replace("_"," ").capitalize())
                st.write(flag["explanation"])
                st.text(" · ".join(f"{k.replace('_',' ')}: {v}" for k,v in flag.items() if k not in ("type","explanation")))
                st.info(recommend.generate([flag])[0])
    elif page == pages[5]:
        if costs:
            compare(costs)
        else:
            st.info("Add an expense before comparing quotes.")
    else:
        report = [f"FairFarm AI | {farm} | {season} | PKR", "Estimates from recorded data only."]
        report += [f"{k}: {v if v is not None else 'Unavailable'}" for k,v in totals.items()]
        report += ["Expense breakdown"] + [f"{k}: {v}" for k,v in costs.items()]
        report += ["Checks for review"] + [f["explanation"] for f in flags] + recommend.generate(flags)
        st.text("\n".join(report))
        st.download_button("Download season report", "\n".join(report), "season.txt")
        if rows:
            def safe(v):
                return "'"+v if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@")) else v
            st.download_button("Download verified transactions", table.map(safe).to_csv(index=False).encode("utf-8-sig"),
                               "entries.csv", "text/csv")


with st.sidebar:
    st.title("🌱 FairFarm AI")
    farm = st.text_input("Farm ID", "FARM-001").strip()
    season = st.text_input("Season", str(date.today().year)).strip()
    scope = (farm, season)
    page = st.radio("Workspace", pages)
    st.caption("Local demonstration • PKR only")
st.title(page)
st.text(f"{farm}   /   {season}")
if farm and season:
    try:
        show()
    except sqlite3.Error:
        st.error("Database unavailable. Check folder permissions and retry.")
else:
    st.warning("Enter a farm ID and season.")
