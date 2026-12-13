
"use client";

import { useEffect, useState } from "react";

const tabs = [
  "Dashboard",
  "Upload Receipts",
  "Manual Entry",
  "Financial Analysis",
  "Possible Losses",
  "Compare Options",
  "Reports",
];

type DashboardData = {
  farm_id: string;
  season: string;
  financial_summary: {
    currency: string;
    total_expenses: number;
    total_revenue: number;
    net_operating_profit: number | null;
    record_count: number;
    missing_data_warnings: string[];
  };
  possible_losses: {
    type: string;
    severity: string;
    explanation: string;
  }[];
  recommendations: string[];
};

export default function Home() {
  const [activeTab, setActiveTab] = useState("Dashboard");
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  const [form, setForm] = useState({
    transaction_date: "",
    description: "",
    category: "fertilizer",
    transaction_type: "expense",
    amount: "",
    supplier: "",
    farm_id: "FARM-001",
    season: "2026",
  });
  const API_URL = process.env.NEXT_PUBLIC_API_URL || "";

  async function loadDashboard() {
    setError("");
    try {
      const response = await fetch(`${API_URL}/api/dashboard`);
      if (!response.ok) throw new Error("Dashboard could not load.");
      setData(await response.json());
    } catch {
      setError("Backend connection failed. Please check the API.");
    }
  }

  useEffect(() => {
    loadDashboard();
  }, []);

  async function saveTransaction(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setMessage("");
    if (!confirmed) {
      setMessage("Please confirm that you checked this entry.");
      return;
    }

    setSaving(true);
    try {
      const response = await fetch(`${API_URL}/api/transactions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...form,
          amount: Number(form.amount),
          confirmed,
        }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Save failed.");

      setMessage("Transaction saved successfully as verified.");
      setForm((old) => ({
        ...old,
        description: "",
        amount: "",
        supplier: "",
      }));
      setConfirmed(false);
      await loadDashboard();
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Save failed.");
    } finally {
      setSaving(false);
    }
  }

  const summary = data?.financial_summary;
  const money = (n: number | null | undefined) =>
    n == null ? "Not available" : `PKR ${n.toLocaleString("en-PK")}`;

  const inputClass =
    "w-full rounded-lg border border-gray-300 bg-white p-3 text-gray-800";

  return (
    <main className="min-h-screen bg-[#f4f8f4] text-gray-800">
      <header className="bg-[#174b32] px-6 py-6 text-white md:px-12">
        <h1 className="text-3xl font-bold">FairFarm AI</h1>
        <p className="text-green-100">Agricultural Financial Intelligence</p>
      </header>

      <nav className="flex flex-wrap gap-2 border-b bg-white px-5 py-4 md:px-12">
        {tabs.map((tab) => (
          <button
            key={tab}
            onClick={() => {
              setActiveTab(tab);
              setMessage("");
            }}
            className={`rounded-lg px-4 py-2 text-sm font-semibold ${
              activeTab === tab
                ? "bg-[#205d3c] text-white"
                : "bg-green-50 text-[#205d3c] hover:bg-green-100"
            }`}
          >
            {tab}
          </button>
        ))}
      </nav>

      <div className="mx-auto max-w-7xl px-5 py-8 md:px-8">
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="font-semibold text-green-700">FARM-001 / 2026</p>
            <h2 className="text-3xl font-bold">{activeTab}</h2>
          </div>
          <button
            onClick={loadDashboard}
            className="rounded-lg bg-[#205d3c] px-5 py-3 text-white"
          >
            Refresh Data
          </button>
        </div>

        {error && (
          <p className="mb-5 rounded-lg bg-red-50 p-4 text-red-700">{error}</p>
        )}

        {activeTab === "Dashboard" && (
          <>
            <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {[
                ["Total Revenue", money(summary?.total_revenue)],
                ["Total Expenses", money(summary?.total_expenses)],
                ["Operating Profit", money(summary?.net_operating_profit)],
                ["Recorded Transactions", summary?.record_count ?? "Loading..."],
              ].map(([label, value]) => (
                <div key={label} className="rounded-xl bg-white p-6 shadow-sm">
                  <p className="text-sm text-gray-500">{label}</p>
                  <p className="mt-3 break-words text-xl font-bold text-green-800">
                    {value}
                  </p>
                </div>
              ))}
            </section>
            <section className="mt-6 rounded-xl bg-white p-6 shadow-sm">
              <h3 className="text-xl font-bold">Farm Overview</h3>
              <p className="mt-2 text-gray-600">
                Monitor expenses, revenue and possible financial risks.
              </p>
              <p className="mt-3">Farm: {data?.farm_id || "Loading..."}</p>
              <p>Season: {data?.season || "Loading..."}</p>
            </section>
          </>
        )}

        {activeTab === "Manual Entry" && (
          <section className="rounded-xl bg-white p-6 shadow-sm">
            <h3 className="mb-2 text-xl font-bold">Add Financial Record</h3>
            <p className="mb-5 text-sm text-gray-500">
              Record a reviewed farm expense or income in PKR.
            </p>
            <form onSubmit={saveTransaction} className="grid gap-4 md:grid-cols-2">
              <label>Type
                <select className={inputClass} value={form.transaction_type}
                  onChange={(e) => setForm({...form, transaction_type: e.target.value})}>
                  <option value="expense">Expense</option>
                  <option value="income">Income</option>
                </select>
              </label>
              <label>Date
                <input required type="date" className={inputClass}
                  value={form.transaction_date}
                  onChange={(e) => setForm({...form, transaction_date: e.target.value})} />
              </label>
              <label>Description
                <input required className={inputClass} placeholder="Description"
                  value={form.description}
                  onChange={(e) => setForm({...form, description: e.target.value})} />
              </label>
              <label>Category
                <input required className={inputClass}
                  value={form.category}
                  onChange={(e) => setForm({...form, category: e.target.value})} />
              </label>
              <label>Amount (PKR)
                <input required type="number" min="0.01" step="0.01"
                  className={inputClass} value={form.amount}
                  onChange={(e) => setForm({...form, amount: e.target.value})} />
              </label>
              <label>Supplier / Buyer
                <input className={inputClass} value={form.supplier}
                  onChange={(e) => setForm({...form, supplier: e.target.value})} />
              </label>
              <label className="flex items-center gap-3 md:col-span-2">
                <input type="checkbox" checked={confirmed}
                  onChange={(e) => setConfirmed(e.target.checked)} />
                I checked this entry, including its date and PKR total.
              </label>
              <button disabled={saving} className="rounded-lg bg-green-800 p-3 font-semibold text-white disabled:opacity-50 md:col-span-2">
                {saving ? "Saving..." : "Save Verified Entry"}
              </button>
              {message && <p className="md:col-span-2">{message}</p>}
            </form>
          </section>
        )}

        {activeTab === "Upload Receipts" && (
          <section className="rounded-xl bg-white p-6 shadow-sm">
            <h3 className="text-xl font-bold">Upload Receipts</h3>
            <p className="mt-2 text-gray-600">
              Receipt upload and OCR processing are not yet connected to this Vercel frontend.
              Use the existing Streamlit app for receipt processing.
            </p>
          </section>
        )}

        {activeTab === "Financial Analysis" && (
          <section className="rounded-xl bg-white p-6 shadow-sm">
            <h3 className="text-xl font-bold">Financial Analysis</h3>
            <p className="mt-3">Total revenue: {money(summary?.total_revenue)}</p>
            <p>Total expenses: {money(summary?.total_expenses)}</p>
            <p>Operating profit: {money(summary?.net_operating_profit)}</p>
            <p>Verified transaction count: {summary?.record_count ?? "Loading..."}</p>
            <p className="mt-3 text-sm text-gray-500">
              Figures are based on the dashboard API data.
            </p>
          </section>
        )}

        {activeTab === "Possible Losses" && (
          <section className="rounded-xl bg-white p-6 shadow-sm">
            <h3 className="text-xl font-bold">Possible Financial Risks</h3>
            {(data?.possible_losses || []).length === 0 && (
              <p className="mt-3 text-gray-500">No risk flags returned, or data is still loading.</p>
            )}
            {data?.possible_losses.map((risk, i) => (
              <div key={i} className="mt-4 rounded-lg border border-amber-200 bg-amber-50 p-4">
                <strong>{risk.type.replaceAll("_", " ")} — {risk.severity}</strong>
                <p className="mt-1">{risk.explanation}</p>
              </div>
            ))}
            <h3 className="mt-6 font-bold">Recommendations</h3>
            {data?.recommendations.map((item, i) => <p key={i} className="mt-2">{item}</p>)}
          </section>
        )}

        {activeTab === "Compare Options" && (
          <section className="rounded-xl bg-white p-6 shadow-sm">
            <h3 className="text-xl font-bold">Compare Options</h3>
            <p className="mt-2 text-gray-600">
              The full supplier and alternative-cost comparison is not yet connected
              to the Vercel API. Use Streamlit for the complete comparison workflow.
            </p>
          </section>
        )}

        {activeTab === "Reports" && (
          <section className="rounded-xl bg-white p-6 shadow-sm">
            <h3 className="text-xl font-bold">Farm Financial Report</h3>
            <p className="mt-3">Farm: {data?.farm_id || "FARM-001"}</p>
            <p>Season: {data?.season || "2026"}</p>
            <p>Revenue: {money(summary?.total_revenue)}</p>
            <p>Expenses: {money(summary?.total_expenses)}</p>
            <p>Operating profit: {money(summary?.net_operating_profit)}</p>
            <button onClick={() => window.print()}
              className="mt-5 rounded-lg bg-green-800 px-5 py-3 text-white">
              Print / Save Report
            </button>
          </section>
        )}

        <footer className="mt-10 text-center text-sm text-gray-500">
          FairFarm AI • Financial estimates use recorded data. Risk warnings are not proof of loss.
        </footer>
      </div>
    </main>
  );
}
