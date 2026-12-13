
"use client";

import { useEffect, useState } from "react";

export default function Home() {
  const [apiStatus, setApiStatus] = useState("Checking connection...");

  async function checkAPI() {
    try {
      const API_URL = process.env.NEXT_PUBLIC_API_URL || "";

const response = await fetch(`${API_URL}/api/health`);

      if (!response.ok) {
        throw new Error("API unavailable");
      }

      const data = await response.json();
      setApiStatus(data.status === "healthy" ? "Connected" : "Unavailable");
    } catch {
      setApiStatus("Disconnected");
    }
  }

  useEffect(() => {
    checkAPI();
  }, []);

  return (
    <main className="min-h-screen bg-green-50 text-gray-900">
      <nav className="flex items-center justify-between bg-green-900 px-8 py-5 text-white">
        <h1 className="text-2xl font-bold">FairFarm AI</h1>
        <span className="text-sm">Smart Farming • Better Decisions</span>
      </nav>

      <section className="mx-auto max-w-5xl px-6 py-24 text-center">
        <p className="mb-4 font-semibold text-green-700">
          AI-Powered Agricultural Financial Intelligence
        </p>

        <h2 className="mb-6 text-5xl font-bold">
          Understand Your Farm&apos;s True Profit
        </h2>

        <p className="mx-auto mb-8 max-w-2xl text-lg text-gray-600">
          Track farming expenses, identify hidden financial losses,
          analyze profitability and make smarter agricultural decisions.
        </p>

        <div className="mb-8">
          <p className="font-semibold">Backend connection: {apiStatus}</p>
          <button
            onClick={checkAPI}
            className="mt-3 rounded-lg bg-green-800 px-6 py-2 text-white"
          >
            Check Connection
          </button>
        </div>
      </section>
    </main>
  );
}
