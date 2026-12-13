"use client";

import { useEffect, useState } from "react";

const tabs = ["Dashboard", "Upload Receipts", "Manual Entry", "Financial Analysis", "Possible Losses", "Compare Options", "Reports"];
type DashboardData = {
  farm_id: string; season: string;
  financial_summary: { currency: string; total_expenses: number; total_revenue: number; net_operating_profit: number | null; record_count: number; missing_data_warnings: string[] };
  possible_losses: { type: string; severity: string; explanation: string }[];
  recommendations: string[];
};
type ReceiptDraft = { transaction_date: string | null; supplier: string | null; total_amount: number | null; items: {description:string;category:string;amount:number}[]; raw_text:string; source_name:string };
type CompareResult = { current_cost:number; alternatives:{name:string;cost:number;feasible:boolean;estimated_saving:number|null;saving_percent:number|null;reasons_not_feasible:string[];assumptions:string[]}[]; best_feasible_option:{name:string;cost:number;estimated_saving:number|null;saving_percent:number|null}|null; note:string };

export default function Home() {
  const [activeTab, setActiveTab] = useState("Dashboard");
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  const [form, setForm] = useState({transaction_date:"",description:"",category:"fertilizer",transaction_type:"expense",amount:"",supplier:"",farm_id:"FARM-001",season:"2026"});
  const [receiptDraft, setReceiptDraft] = useState<ReceiptDraft | null>(null);
  const [receiptFields, setReceiptFields] = useState({transaction_date:"",description:"",category:"other",amount:"",supplier:""});
  const [ocrBusy, setOcrBusy] = useState(false);
  const [receiptConfirmed, setReceiptConfirmed] = useState(false);
  const [categories, setCategories] = useState<{category:string;amount:number}[]>([]);
  const [compareForm, setCompareForm] = useState({category:"",alternative_name:"",alternative_cost:"",budget:"",land_acres:"",water_units:"",labour_days:"",equivalent_conditions:false});
  const [compareResult, setCompareResult] = useState<CompareResult | null>(null);
  const [compareBusy, setCompareBusy] = useState(false);
  const API_URL = process.env.NEXT_PUBLIC_API_URL || "";
  const inputClass = "w-full rounded-lg border border-gray-300 bg-white p-3 text-gray-800";

  async function loadDashboard() {
    setError("");
    try { const response = await fetch(`${API_URL}/api/dashboard`); if (!response.ok) throw new Error(); setData(await response.json()); }
    catch { setError("Backend connection failed. Please check the API."); }
  }
  async function loadCategories() {
    try {
      const response = await fetch(`${API_URL}/api/cost-breakdown`);
      if (!response.ok) throw new Error("Could not load expense categories.");
      const rows = await response.json(); setCategories(rows);
      if (rows.length) setCompareForm(old => ({...old, category: old.category || rows[0].category}));
    } catch (err) { setMessage(err instanceof Error ? err.message : "Could not load categories."); }
  }
  useEffect(() => { loadDashboard(); }, []);
  useEffect(() => { if (activeTab === "Compare Options") loadCategories(); }, [activeTab]);

  async function saveTransaction(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); setMessage("");
    if (!confirmed) { setMessage("Please confirm that you checked this entry."); return; }
    setSaving(true);
    try {
      const response = await fetch(`${API_URL}/api/transactions`, {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({...form,amount:Number(form.amount),confirmed})});
      const result = await response.json(); if (!response.ok) throw new Error(result.detail || "Save failed.");
      setMessage("Transaction saved successfully as verified.");
      setForm(old => ({...old,description:"",amount:"",supplier:""})); setConfirmed(false); await loadDashboard();
    } catch (err) { setMessage(err instanceof Error ? err.message : "Save failed."); }
    finally { setSaving(false); }
  }

  async function readReceipt(file: File) {
    setMessage(""); setReceiptDraft(null); setReceiptConfirmed(false);
    if (file.size > 10 * 1024 * 1024) { setMessage("Please choose a file smaller than 10 MB."); return; }
    const isPdf = file.type === "application/pdf" || file.name.toLowerCase().endsWith(".pdf");
    const isImage = ["image/jpeg","image/png"].includes(file.type) || /\.(jpe?g|png)$/i.test(file.name);
    if (!isPdf && !isImage) { setMessage("Upload a PDF, JPG or PNG receipt."); return; }
    setOcrBusy(true);
    try {
      const { createWorker } = await import("tesseract.js");
      const worker = await createWorker("eng");
      let text = "";
      try {
        if (isImage) {
          const result = await worker.recognize(file); text = result.data.text;
        } else {
          const pdfjs = await import("pdfjs-dist/legacy/build/pdf.mjs");
          pdfjs.GlobalWorkerOptions.workerSrc = `https://cdnjs.cloudflare.com/ajax/libs/pdf.js/${pdfjs.version}/pdf.worker.min.mjs`;
          const pdf = await pdfjs.getDocument({data: await file.arrayBuffer()}).promise;
          if (pdf.numPages > 5) throw new Error("This PDF has more than 5 pages. Please upload a shorter receipt.");
          for (let pageNo = 1; pageNo <= pdf.numPages; pageNo++) {
            const page = await pdf.getPage(pageNo);
            const viewport = page.getViewport({scale:1.5});
            const canvas = document.createElement("canvas");
            canvas.width = Math.ceil(viewport.width); canvas.height = Math.ceil(viewport.height);
            const context = canvas.getContext("2d");
            if (!context) throw new Error("Could not prepare PDF page for reading.");
            await page.render({canvas, canvasContext:context, viewport}).promise;
            const result = await worker.recognize(canvas); text += result.data.text + "\n";
          }
        }
      } finally { await worker.terminate(); }
      if (!text.trim()) throw new Error("No readable text found. Try a clearer image or PDF.");
      const response = await fetch(`${API_URL}/api/receipts/parse`, {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({text,source_name:file.name})});
      const parsed = await response.json(); if (!response.ok) throw new Error(parsed.detail || "Receipt parsing failed.");
      setReceiptDraft(parsed);
      const firstItem = parsed.items?.[0];
      setReceiptFields({
        transaction_date: parsed.transaction_date || new Date().toISOString().slice(0,10),
        description: firstItem?.description || parsed.supplier || "Farm purchase",
        category: firstItem?.category || "other",
        amount: parsed.total_amount == null ? "" : String(parsed.total_amount),
        supplier: parsed.supplier || ""
      });
      setMessage("Receipt read. Check every field below against the original before saving.");
    } catch (err) { setMessage(err instanceof Error ? err.message : "Receipt could not be processed."); }
    finally { setOcrBusy(false); }
  }

  async function saveReceipt(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); setMessage("");
    if (!receiptConfirmed) { setMessage("Confirm that you checked the receipt values."); return; }
    setSaving(true);
    try {
      const response = await fetch(`${API_URL}/api/receipts/confirm`, {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({...receiptFields,amount:Number(receiptFields.amount),farm_id:"FARM-001",season:"2026",source_document:receiptDraft?.source_name || "uploaded receipt",confirmed:receiptConfirmed})});
      const result = await response.json(); if (!response.ok) throw new Error(result.detail || "Receipt save failed.");
      setMessage("Reviewed receipt saved as a verified expense."); setReceiptDraft(null); setReceiptConfirmed(false); await loadDashboard();
    } catch (err) { setMessage(err instanceof Error ? err.message : "Receipt save failed."); }
    finally { setSaving(false); }
  }

  async function runComparison(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); setMessage(""); setCompareResult(null);
    if (!compareForm.equivalent_conditions) { setMessage("Confirm equivalent quantity, quality, timing and service first."); return; }
    setCompareBusy(true);
    try {
      const numberOrNull = (v:string) => v.trim() === "" ? null : Number(v);
      const payload = {
        ...compareForm, alternative_cost:Number(compareForm.alternative_cost),
        budget:numberOrNull(compareForm.budget), land_acres:numberOrNull(compareForm.land_acres),
        water_units:numberOrNull(compareForm.water_units), labour_days:numberOrNull(compareForm.labour_days),
        equivalent_conditions:true, farm_id:"FARM-001", season:"2026"
      };
      const response = await fetch(`${API_URL}/api/compare`, {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
      const result = await response.json(); if (!response.ok) throw new Error(result.detail || "Comparison failed.");
      setCompareResult(result);
    } catch (err) { setMessage(err instanceof Error ? err.message : "Comparison failed."); }
    finally { setCompareBusy(false); }
  }

  const summary = data?.financial_summary;
  const money = (n:number|null|undefined) => n == null ? "Not available" : `PKR ${n.toLocaleString("en-PK")}`;

  return (
    <main className="min-h-screen bg-[#f4f8f4] text-gray-800">
      <header className="bg-[#174b32] px-6 py-6 text-white md:px-12"><h1 className="text-3xl font-bold">FairFarm AI</h1><p className="text-green-100">Agricultural Financial Intelligence</p></header>
      <nav className="flex flex-wrap gap-2 border-b bg-white px-5 py-4 md:px-12">
        {tabs.map(tab => <button key={tab} onClick={()=>{setActiveTab(tab);setMessage("");}} className={`rounded-lg px-4 py-2 text-sm font-semibold ${activeTab===tab?"bg-[#205d3c] text-white":"bg-green-50 text-[#205d3c] hover:bg-green-100"}`}>{tab}</button>)}
      </nav>
      <div className="mx-auto max-w-7xl px-5 py-8 md:px-8">
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3"><div><p className="font-semibold text-green-700">FARM-001 / 2026</p><h2 className="text-3xl font-bold">{activeTab}</h2></div><button onClick={loadDashboard} className="rounded-lg bg-[#205d3c] px-5 py-3 text-white">Refresh Data</button></div>
        {error && <p className="mb-5 rounded-lg bg-red-50 p-4 text-red-700">{error}</p>}
        {message && <p className="mb-5 rounded-lg bg-green-50 p-4 text-green-800">{message}</p>}

        {activeTab==="Dashboard" && <><section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">{[["Total Revenue",money(summary?.total_revenue)],["Total Expenses",money(summary?.total_expenses)],["Operating Profit",money(summary?.net_operating_profit)],["Recorded Transactions",summary?.record_count??"Loading..."]].map(([label,value])=><div key={label} className="rounded-xl bg-white p-6 shadow-sm"><p className="text-sm text-gray-500">{label}</p><p className="mt-3 break-words text-xl font-bold text-green-800">{value}</p></div>)}</section><section className="mt-6 rounded-xl bg-white p-6 shadow-sm"><h3 className="text-xl font-bold">Farm Overview</h3><p className="mt-2 text-gray-600">Monitor expenses, revenue and possible financial risks.</p><p className="mt-3">Farm: {data?.farm_id||"Loading..."}</p><p>Season: {data?.season||"Loading..."}</p></section></>}

        {activeTab==="Upload Receipts" && <section className="rounded-xl bg-white p-6 shadow-sm">
          <h3 className="text-xl font-bold">Upload Receipt (PDF, JPG or PNG)</h3><p className="mt-2 text-sm text-gray-600">OCR runs in your browser. Maximum 10 MB and 5 PDF pages. English text recognition is used; check all extracted values manually.</p>
          <input className="mt-5 block w-full rounded-lg border border-gray-300 bg-white p-3" type="file" accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png" disabled={ocrBusy} onChange={e=>{const file=e.target.files?.[0];if(file)readReceipt(file);e.currentTarget.value="";}} />
          {ocrBusy && <p className="mt-4 font-semibold text-green-800">Reading receipt… this may take a minute.</p>}
          {receiptDraft && <form onSubmit={saveReceipt} className="mt-6 grid gap-4 md:grid-cols-2">
            <div className="md:col-span-2 rounded-lg bg-amber-50 p-4 text-sm text-amber-900">Draft extracted from {receiptDraft.source_name}. OCR can make mistakes. Compare every value with the original receipt before confirming.</div>
            <label>Date<input required type="date" className={inputClass} value={receiptFields.transaction_date} onChange={e=>setReceiptFields({...receiptFields,transaction_date:e.target.value})}/></label>
            <label>Supplier<input className={inputClass} value={receiptFields.supplier} onChange={e=>setReceiptFields({...receiptFields,supplier:e.target.value})}/></label>
            <label>Description<input required className={inputClass} value={receiptFields.description} onChange={e=>setReceiptFields({...receiptFields,description:e.target.value})}/></label>
            <label>Category<input required className={inputClass} value={receiptFields.category} onChange={e=>setReceiptFields({...receiptFields,category:e.target.value})}/></label>
            <label>Total amount (PKR)<input required type="number" min="0.01" step="0.01" className={inputClass} value={receiptFields.amount} onChange={e=>setReceiptFields({...receiptFields,amount:e.target.value})}/></label>
            <details className="md:col-span-2"><summary className="cursor-pointer font-semibold">View OCR text</summary><pre className="mt-2 max-h-56 overflow-auto whitespace-pre-wrap rounded-lg bg-gray-50 p-3 text-xs">{receiptDraft.raw_text}</pre></details>
            <label className="flex items-center gap-3 md:col-span-2"><input type="checkbox" checked={receiptConfirmed} onChange={e=>setReceiptConfirmed(e.target.checked)}/> I checked the date, supplier, description and total against the original receipt.</label>
            <button disabled={saving} className="rounded-lg bg-green-800 p-3 font-semibold text-white disabled:opacity-50 md:col-span-2">{saving?"Saving...":"Confirm and Save Receipt"}</button>
          </form>}
        </section>}

        {activeTab==="Manual Entry" && <section className="rounded-xl bg-white p-6 shadow-sm"><h3 className="mb-2 text-xl font-bold">Add Financial Record</h3><p className="mb-5 text-sm text-gray-500">Record a reviewed farm expense or income in PKR.</p><form onSubmit={saveTransaction} className="grid gap-4 md:grid-cols-2">
          <label>Type<select className={inputClass} value={form.transaction_type} onChange={e=>setForm({...form,transaction_type:e.target.value})}><option value="expense">Expense</option><option value="income">Income</option></select></label>
          <label>Date<input required type="date" className={inputClass} value={form.transaction_date} onChange={e=>setForm({...form,transaction_date:e.target.value})}/></label>
          <label>Description<input required className={inputClass} placeholder="Description" value={form.description} onChange={e=>setForm({...form,description:e.target.value})}/></label>
          <label>Category<input required className={inputClass} value={form.category} onChange={e=>setForm({...form,category:e.target.value})}/></label>
          <label>Amount (PKR)<input required type="number" min="0.01" step="0.01" className={inputClass} value={form.amount} onChange={e=>setForm({...form,amount:e.target.value})}/></label>
          <label>Supplier / Buyer<input className={inputClass} value={form.supplier} onChange={e=>setForm({...form,supplier:e.target.value})}/></label>
          <label className="flex items-center gap-3 md:col-span-2"><input type="checkbox" checked={confirmed} onChange={e=>setConfirmed(e.target.checked)}/> I checked this entry, including its date and PKR total.</label>
          <button disabled={saving} className="rounded-lg bg-green-800 p-3 font-semibold text-white disabled:opacity-50 md:col-span-2">{saving?"Saving...":"Save Verified Entry"}</button>
        </form></section>}

        {activeTab==="Financial Analysis" && <section className="rounded-xl bg-white p-6 shadow-sm"><h3 className="text-xl font-bold">Financial Analysis</h3><p className="mt-3">Total revenue: {money(summary?.total_revenue)}</p><p>Total expenses: {money(summary?.total_expenses)}</p><p>Operating profit: {money(summary?.net_operating_profit)}</p><p>Verified transaction count: {summary?.record_count??"Loading..."}</p><p className="mt-3 text-sm text-gray-500">Figures are based on verified dashboard records.</p></section>}

        {activeTab==="Possible Losses" && <section className="rounded-xl bg-white p-6 shadow-sm"><h3 className="text-xl font-bold">Possible Financial Risks</h3>{(data?.possible_losses||[]).length===0&&<p className="mt-3 text-gray-500">No risk flags returned, or data is still loading.</p>}{data?.possible_losses.map((risk,i)=><div key={i} className="mt-4 rounded-lg border border-amber-200 bg-amber-50 p-4"><strong>{risk.type.replaceAll("_"," ")} — {risk.severity}</strong><p className="mt-1">{risk.explanation}</p></div>)}<h3 className="mt-6 font-bold">Recommendations</h3>{data?.recommendations.map((item,i)=><p key={i} className="mt-2">{item}</p>)}</section>}

        {activeTab==="Compare Options" && <section className="rounded-xl bg-white p-6 shadow-sm"><h3 className="text-xl font-bold">Compare Supplier / Cost Options</h3><p className="mt-2 text-sm text-gray-600">The current cost is taken from verified expenses in FARM-001 / 2026. Enter the alternative quote and optional limits.</p>
          {categories.length===0?<p className="mt-4 text-amber-800">No verified expense categories found. Save a verified expense first, then return here.</p>:<form onSubmit={runComparison} className="mt-5 grid gap-4 md:grid-cols-2">
            <label>Expense category<select required className={inputClass} value={compareForm.category} onChange={e=>setCompareForm({...compareForm,category:e.target.value})}>{categories.map(c=><option key={c.category} value={c.category}>{c.category} — {money(c.amount)}</option>)}</select></label>
            <label>Alternative supplier / option<input required className={inputClass} value={compareForm.alternative_name} onChange={e=>setCompareForm({...compareForm,alternative_name:e.target.value})} placeholder="Supplier or quote name"/></label>
            <label>Alternative total (PKR)<input required type="number" min="0" step="0.01" className={inputClass} value={compareForm.alternative_cost} onChange={e=>setCompareForm({...compareForm,alternative_cost:e.target.value})}/></label>
            <label>Budget limit (PKR, optional)<input type="number" min="0" step="0.01" className={inputClass} value={compareForm.budget} onChange={e=>setCompareForm({...compareForm,budget:e.target.value})}/></label>
            <label>Available land (acres, optional)<input type="number" min="0" step="0.01" className={inputClass} value={compareForm.land_acres} onChange={e=>setCompareForm({...compareForm,land_acres:e.target.value})}/></label>
            <label>Available water units (optional)<input type="number" min="0" step="0.01" className={inputClass} value={compareForm.water_units} onChange={e=>setCompareForm({...compareForm,water_units:e.target.value})}/></label>
            <label>Available labour days (optional)<input type="number" min="0" step="0.01" className={inputClass} value={compareForm.labour_days} onChange={e=>setCompareForm({...compareForm,labour_days:e.target.value})}/></label>
            <label className="flex items-center gap-3 md:col-span-2"><input type="checkbox" checked={compareForm.equivalent_conditions} onChange={e=>setCompareForm({...compareForm,equivalent_conditions:e.target.checked})}/> Alternative matches the same quantity, quality, timing and service.</label>
            <button disabled={compareBusy} className="rounded-lg bg-green-800 p-3 font-semibold text-white disabled:opacity-50 md:col-span-2">{compareBusy?"Comparing...":"Compare Costs"}</button>
          </form>}
          {compareResult&&<div className="mt-6 rounded-xl border border-green-200 bg-green-50 p-5"><h4 className="text-lg font-bold">Comparison result</h4><p className="mt-2">Recorded category total: <strong>{money(compareResult.current_cost)}</strong></p>{compareResult.alternatives.map((option,i)=><div key={i} className="mt-3 rounded-lg bg-white p-4"><p className="font-semibold">{option.name}</p><p>Alternative total: {money(option.cost)}</p><p>Status: {option.feasible?"Meets supplied limits":"Does not meet supplied limits"}</p>{option.estimated_saving!==null&&<p>Estimated saving: <strong>{money(option.estimated_saving)}</strong>{option.saving_percent!==null? ` (${option.saving_percent}%)`:""}</p>}{option.reasons_not_feasible.map((reason,j)=><p key={j} className="text-sm text-red-700">{reason}</p>)}</div>)}<p className="mt-3 text-sm text-gray-600">{compareResult.note}</p></div>}
        </section>}

        {activeTab==="Reports" && <section className="rounded-xl bg-white p-6 shadow-sm"><h3 className="text-xl font-bold">Farm Financial Report</h3><p className="mt-3">Farm: {data?.farm_id||"FARM-001"}</p><p>Season: {data?.season||"2026"}</p><p>Revenue: {money(summary?.total_revenue)}</p><p>Expenses: {money(summary?.total_expenses)}</p><p>Operating profit: {money(summary?.net_operating_profit)}</p><button onClick={()=>window.print()} className="mt-5 rounded-lg bg-green-800 px-5 py-3 text-white">Print / Save Report</button></section>}
        <footer className="mt-10 text-center text-sm text-gray-500">FairFarm AI • Financial estimates use recorded data. Risk warnings are not proof of loss.</footer>
      </div>
    </main>
  );
}

