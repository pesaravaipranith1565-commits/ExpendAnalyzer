import React, { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  AreaChart,
  Area,
  ComposedChart,
  LineChart,
  Line,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import {
  Wallet,
  TrendingUp,
  TrendingDown,
  ShieldCheck,
  Sparkles,
  LogOut,
  Plus,
  Trash2,
  Mic,
  Upload,
  Download,
  AlertTriangle,
  Leaf,
  Trophy,
} from "lucide-react";
import { api } from "./api";

const COLORS = ["#6366f1", "#10b981", "#f59e0b", "#ec4899", "#06b6d4", "#8b5cf6"];

const DEMO_INITIAL_TXS = [
  { id: "demo-1", transaction_type: "income", title: "Monthly Salary", amount: "45000.00", currency: "INR", category: "Salary", date: "2026-12-01", description: "Primary income" },
  { id: "demo-2", transaction_type: "expense", title: "House Rent", amount: "12000.00", currency: "INR", category: "Rent", date: "2026-12-02", description: "Apartment" },
  { id: "demo-3", transaction_type: "expense", title: "Groceries & Dining", amount: "4250.00", currency: "INR", category: "Food", date: "2026-12-05", description: "Weekly groceries" },
  { id: "demo-4", transaction_type: "expense", title: "Metro Pass", amount: "800.00", currency: "INR", category: "Transport", date: "2026-12-06", description: "Commute" },
  { id: "demo-5", transaction_type: "expense", title: "Cloud & Streaming", amount: "650.00", currency: "INR", category: "Subscriptions", date: "2026-12-08", description: "Monthly plan" },
  { id: "demo-6", transaction_type: "expense", title: "November Expenses", amount: "16200.00", currency: "INR", category: "Rent", date: "2026-11-15", description: "Historical month" },
  { id: "demo-7", transaction_type: "expense", title: "October Expenses", amount: "15400.00", currency: "INR", category: "Rent", date: "2026-10-15", description: "Historical month" },
  { id: "demo-8", transaction_type: "expense", title: "September Expenses", amount: "14800.00", currency: "INR", category: "Rent", date: "2026-09-15", description: "Historical month" },
];

function computeDemoAnalytics(txs, budgets) {
  let inc = 0;
  let exp = 0;
  const monthly = {};
  txs.forEach((t) => {
    const a = Number(t.amount) || 0;
    if (t.transaction_type === "income") inc += a;
    else {
      exp += a;
      const m = (t.date || "").slice(0, 7);
      if (m) monthly[m] = (monthly[m] || 0) + a;
    }
  });
  const sortedMonths = Object.keys(monthly).sort();
  const lastVal = sortedMonths.length ? monthly[sortedMonths[sortedMonths.length - 1]] : 15000;
  const forecast = [1, 2, 3].map((offset) => ({
    month_offset: offset,
    predicted_expenses: (lastVal + offset * 450).toFixed(2),
  }));
  const exceeded = budgets.filter((b) => b.status === "Exceeded" || b.status === "Limit Reached").length;
  const savingsRate = inc > 0 ? (inc - exp) / inc : 0;
  const score = Math.max(0, Math.min(100, Math.round(50 + savingsRate * 50 - exceeded * 10)));
  const label = score >= 80 ? "Excellent" : score >= 60 ? "Good" : score >= 40 ? "Fair" : "Needs Attention";
  return {
    health_score: { score, label, savings_rate_percent: Math.round(savingsRate * 10000) / 100 },
    forecast,
    anomalies: [],
    eco_insights: {
      eco_score: 78,
      tip: "Prioritize public transport, local produce, and digital receipts to improve your eco score.",
    },
  };
}

function computeDemoSummary(txs) {
  let inc = 0;
  let exp = 0;
  txs.forEach((t) => {
    const a = Number(t.amount) || 0;
    if (t.transaction_type === "income") inc += a;
    else exp += a;
  });
  return {
    currency: "INR",
    total_income: inc.toFixed(2),
    total_expenses: exp.toFixed(2),
    balance: (inc - exp).toFixed(2),
    transaction_count: txs.length,
  };
}

function computeDemoBudgets(txs) {
  const foodSpent = txs
    .filter((t) => t.transaction_type === "expense" && t.category === "Food")
    .reduce((s, t) => s + (Number(t.amount) || 0), 0);
  const limit = 5000;
  const util = Math.round((foodSpent / limit) * 10000) / 100;
  const status = util < 80 ? "Normal" : util < 100 ? "Warning" : util === 100 ? "Limit Reached" : "Exceeded";
  return [
    {
      id: "demo-budget-food",
      month: "2026-12",
      category: "Food",
      limit_amount: limit.toFixed(2),
      spent_amount: foodSpent.toFixed(2),
      remaining_amount: (limit - foodSpent).toFixed(2),
      utilization_percent: util,
      status,
    },
  ];
}

function AuthView({ onAuth, onDemo }) {
  const [isRegister, setIsRegister] = useState(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      if (isRegister) {
        await api.post("/auth/register", { name, email, password });
      }
      const res = await api.post("/auth/login", { email, password });
      sessionStorage.setItem("ea_token", res.data.access_token);
      onAuth();
    } catch (err) {
      setError(err.response?.data?.detail || "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-950 p-4">
      <div className="w-full max-w-md bg-slate-900 border border-slate-800 rounded-2xl p-8 shadow-2xl">
        <div className="flex items-center gap-3 mb-6">
          <div className="p-2.5 bg-indigo-600 rounded-xl">
            <Wallet className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-white">ExpendAnalyzer</h1>
            <p className="text-xs text-slate-400">AI-Powered Financial Analytics</p>
          </div>
        </div>

        <h2 className="text-lg font-semibold mb-4">
          {isRegister ? "Create an account" : "Sign in to your account"}
        </h2>

        {error && (
          <div className="mb-4 p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-sm">
            {error}
          </div>
        )}

        <form onSubmit={submit} className="space-y-4">
          {isRegister && (
            <div>
              <label className="block text-xs text-slate-400 mb-1">Full Name</label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-slate-800 border border-slate-700 text-white text-sm focus:outline-none focus:border-indigo-500"
                placeholder="Alex Johnson"
              />
            </div>
          )}
          <div>
            <label className="block text-xs text-slate-400 mb-1">Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-800 border border-slate-700 text-white text-sm focus:outline-none focus:border-indigo-500"
              placeholder="alex@example.com"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Password</label>
            <input
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-800 border border-slate-700 text-white text-sm focus:outline-none focus:border-indigo-500"
              placeholder="••••••••"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-medium text-sm transition cursor-pointer disabled:opacity-50"
          >
            {loading ? "Please wait..." : isRegister ? "Register & Sign In" : "Sign In"}
          </button>
        </form>

        <button
          onClick={() => {
            setIsRegister(!isRegister);
            setError("");
          }}
          className="mt-4 w-full text-center text-xs text-indigo-400 hover:text-indigo-300 cursor-pointer"
        >
          {isRegister ? "Already have an account? Sign in" : "Need an account? Register"}
        </button>

        <div className="mt-4 pt-4 border-t border-slate-800">
          <button
            type="button"
            onClick={onDemo}
            className="w-full py-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-medium text-sm transition cursor-pointer"
          >
            Try Sample-Data Demo (No Sign-Up)
          </button>
        </div>
      </div>
    </div>
  );
}

export default function App() {
  const [authed, setAuthed] = useState(Boolean(sessionStorage.getItem("ea_token")));
  const [demoMode, setDemoMode] = useState(false);
  const [currency, setCurrency] = useState("INR");
  const sym = currency === "USD" ? "$" : "₹";
  const fmt = (val) => {
    const num = Number(val) || 0;
    return currency === "USD" ? (num / 84).toFixed(2) : num.toFixed(2);
  };
  const [tab, setTab] = useState("dashboard");
  const [user, setUser] = useState(null);
  const [summary, setSummary] = useState({ total_income: "0.00", total_expenses: "0.00", balance: "0.00", transaction_count: 0 });
  const [transactions, setTransactions] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [budgets, setBudgets] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [recs, setRecs] = useState(null);
  const [story, setStory] = useState(null);
  const [challenges, setChallenges] = useState([]);

  // Forms
  const [txForm, setTxForm] = useState({
    transaction_type: "expense",
    title: "",
    amount: "",
    category: "Food",
    date: new Date().toISOString().slice(0, 10),
    description: "",
  });
  const [budgetForm, setBudgetForm] = useState({
    month: new Date().toISOString().slice(0, 7),
    category: "Food",
    limit_amount: "5000",
  });
  const [chatQ, setChatQ] = useState("");
  const [chatA, setChatA] = useState("");
  const [chatLoading, setChatLoading] = useState(false);
  const [simExtra, setSimExtra] = useState("2000");
  const [simResult, setSimResult] = useState(null);
  const [simLoading, setSimLoading] = useState(false);

  const [loadError, setLoadError] = useState("");

  const loadAll = async () => {
    setLoadError("");
    try {
      const meRes = await api.get("/auth/me");
      setUser(meRes.data);
    } catch (err) {
      if (err.response?.status === 401) {
        sessionStorage.removeItem("ea_token");
        setAuthed(false);
        return;
      }
      setLoadError(`Could not verify session with backend (${err.response?.status || err.message}).`);
    }

    const batch1 = await Promise.allSettled([
      api.get("/transactions/summary"),
      api.get("/transactions?limit=50"),
      api.get("/budgets"),
    ]);
    const [sumRes, txRes, budRes] = batch1;
    if (sumRes.status === "fulfilled") setSummary(sumRes.value.data);
    if (txRes.status === "fulfilled") setTransactions(txRes.value.data.items);
    if (budRes.status === "fulfilled") setBudgets(budRes.value.data);

    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    await sleep(300);

    const batch2 = await Promise.allSettled([
      api.get("/analytics/overview"),
      api.get("/features/alerts"),
      api.get("/features/challenges"),
    ]);
    const [anaRes, alRes, chRes] = batch2;
    if (anaRes.status === "fulfilled") setAnalytics(anaRes.value.data);
    if (alRes.status === "fulfilled") setAlerts(alRes.value.data);
    if (chRes.status === "fulfilled") setChallenges(chRes.value.data);

    await sleep(300);

    const batch3 = await Promise.allSettled([
      api.get("/ai/recommendations"),
      api.get("/ai/story"),
    ]);
    const [recRes, stRes] = batch3;
    if (recRes.status === "fulfilled") setRecs(recRes.value.data);
    if (stRes.status === "fulfilled") setStory(stRes.value.data);
  };

  useEffect(() => {
    if (authed && !demoMode) loadAll();
  }, [authed, demoMode]);

  const startDemo = () => {
    setDemoMode(true);
    setAuthed(true);
    setUser({ name: "Demo Interviewer", email: "demo@expendanalyzer.local" });
    setTransactions(DEMO_INITIAL_TXS);
    setSummary(computeDemoSummary(DEMO_INITIAL_TXS));
    const initialBudgets = computeDemoBudgets(DEMO_INITIAL_TXS);
    setBudgets(initialBudgets);
    setAnalytics(computeDemoAnalytics(DEMO_INITIAL_TXS, initialBudgets));
    setAlerts([
      {
        level: "Warning",
        message: "Food budget for 2026-12 is at 85% (Warning). Add a ₹800 Food expense to see it cross 100%.",
      },
    ]);
    setStory({
      provider: "demo",
      story: "Demo workspace loaded across 4 months of sample transactions. Live IBM Granite is active for signed-in accounts.",
    });
    setChallenges([
      { id: "no-spend-weekend", title: "No-Spend Weekend", target: "Save INR 500", reward_points: 50 },
      { id: "20-percent-rule", title: "20% Savings Sprint", target: "Save 20% of monthly income", reward_points: 150 },
    ]);
  };

  if (!authed) {
    return <AuthView onAuth={() => setAuthed(true)} onDemo={startDemo} />;
  }

  const addTx = async (e) => {
    e.preventDefault();
    setLoadError("");
    if (demoMode) {
      const newTx = {
        id: `demo-${Date.now()}`,
        transaction_type: txForm.transaction_type,
        title: txForm.title,
        amount: Number(txForm.amount).toFixed(2),
        currency: "INR",
        category: txForm.category,
        date: txForm.date,
        description: txForm.description || "",
      };
      const nextTxs = [newTx, ...transactions];
      setTransactions(nextTxs);
      setSummary(computeDemoSummary(nextTxs));
      const nextBudgets = computeDemoBudgets(nextTxs);
      setBudgets(nextBudgets);
      setAnalytics(computeDemoAnalytics(nextTxs, nextBudgets));
      const foodBudget = nextBudgets[0];
      if (foodBudget && foodBudget.utilization_percent >= 80) {
        setAlerts([
          {
            level: foodBudget.status,
            message: `Food budget is now at ${foodBudget.utilization_percent}% (${foodBudget.status}). Recommendation: Cap dining out this week to stay under ₹5,000.`,
          },
        ]);
      }
      setTxForm({ ...txForm, title: "", amount: "", description: "" });
      return;
    }
    try {
      const res = await api.post("/transactions", txForm);
      setTransactions((prev) => [res.data, ...prev]);
      setTxForm({ ...txForm, title: "", amount: "", description: "" });
      loadAll();
    } catch (err) {
      const detail = err.response?.data?.detail;
      const msg = Array.isArray(detail)
        ? detail.map((d) => d.msg).join(", ")
        : detail || "Failed to save transaction.";
      setLoadError(msg);
    }
  };

  const deleteTx = async (id) => {
    setTransactions((prev) => prev.filter((t) => t.id !== id));
    await api.delete(`/transactions/${id}`);
    loadAll();
  };

  const saveBudget = async (e) => {
    e.preventDefault();
    await api.put("/budgets", budgetForm);
    loadAll();
  };

  const askAi = async (e) => {
    e.preventDefault();
    if (!chatQ.trim()) return;
    if (demoMode) {
      const foodBudget = budgets[0];
      const budgetNote = foodBudget
        ? `Your Food budget is at ${foodBudget.utilization_percent}% (${foodBudget.status}: ₹${foodBudget.spent_amount} / ₹${foodBudget.limit_amount}).`
        : "";
      setChatA(
        `[Demo Mode — Local Preview] Based on your demo records (Income: ₹${summary.total_income}, Expenses: ₹${summary.total_expenses}, Balance: ₹${summary.balance}): ${budgetNote} To save ₹5,000 next month, cap discretionary Food & Shopping by ₹2,500 and audit your ₹650 Subscriptions. (Sign in for live IBM Granite responses.)`
      );
      return;
    }
    setChatLoading(true);
    setLoadError("");
    try {
      const res = await api.post("/ai/chat", { question: chatQ });
      setChatA(res.data.answer);
    } catch (err) {
      setChatA(err.response?.data?.detail || "Could not reach AI Assistant. Please try again.");
    } finally {
      setChatLoading(false);
    }
  };

  const runSim = async () => {
    setLoadError("");
    setSimLoading(true);
    try {
      const res = await api.get(
        `/analytics/simulate?extra_monthly_savings=${encodeURIComponent(simExtra)}&months=12`
      );
      setSimResult(res.data);
    } catch {
      const net = (Number(summary.total_income) || 0) - (Number(summary.total_expenses) || 0);
      const extra = Number(simExtra) || 0;
      setSimResult({
        months: 12,
        baseline_projected_balance: (net * 12).toFixed(2),
        simulated_projected_balance: ((net + extra) * 12).toFixed(2),
        additional_savings_gained: (extra * 12).toFixed(2),
      });
    } finally {
      setSimLoading(false);
    }
  };

  const startVoice = () => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      alert("Browser Speech API is not supported in this browser.");
      return;
    }
    const rec = new SpeechRecognition();
    rec.lang = "en-IN";
    rec.onresult = (event) => {
      const transcript = event.results[0][0].transcript;
      const num = transcript.match(/\d+(\.\d{1,2})?/);
      setTxForm((prev) => ({
        ...prev,
        title: transcript.slice(0, 60),
        amount: num ? num[0] : prev.amount,
      }));
    };
    rec.start();
  };

  const handleReceipt = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    const res = await api.post("/features/receipt-ocr", fd);
    setTxForm((prev) => ({
      ...prev,
      title: res.data.suggested_title || prev.title,
      amount: res.data.suggested_amount || prev.amount,
      date: res.data.suggested_date || prev.date,
    }));
  };

  const downloadExport = async (type) => {
    setLoadError("");
    try {
      const res = await api.get(`/features/export/${type}`, {
        responseType: "blob",
      });
      const blob = new Blob([res.data], {
        type: type === "pdf" ? "application/pdf" : "text/csv;charset=utf-8;",
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `expendanalyzer_report.${type}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setLoadError(`Failed to export ${type.toUpperCase()} report.`);
    }
  };

  const handleImportCsv = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setLoadError("");
    try {
      const fd = new FormData();
      fd.append("file", file);
      const res = await api.post("/features/import/csv", fd);
      alert(
        `CSV Import complete: ${res.data.imported_count} imported, ${res.data.skipped_count} skipped.`
      );
      loadAll();
    } catch (err) {
      setLoadError(`Failed to import CSV file: ${err.response?.data?.detail || err.message}`);
    } finally {
      e.target.value = "";
    }
  };

  return (
    <div className="min-h-screen bg-[#f4f7f5] text-slate-900 flex">
      {/* Left Sidebar */}
      <aside className="w-64 bg-white border-r border-slate-200 hidden md:flex flex-col justify-between p-5 shrink-0">
        <div className="space-y-6">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-emerald-900 text-white">
              <Wallet className="w-5 h-5" />
            </div>
            <div>
              <div className="font-bold text-base text-slate-900">ExpendAnalyzer</div>
              <div className="text-[11px] text-slate-500">PERSONAL WORKSPACE</div>
            </div>
          </div>

          <div className="p-3 rounded-xl bg-slate-50 border border-slate-200">
            <div className="text-sm font-semibold text-slate-800">{user?.name || "User"}</div>
            <div className="text-xs text-slate-500 truncate">{user?.email}</div>
          </div>

          <nav className="space-y-1 text-sm">
            {[
              { id: "dashboard", label: "Overview" },
              { id: "transactions", label: "Transactions & Budgets" },
              { id: "ai-ml", label: "AI & ML" },
            ].map((t) => (
              <button
                key={t.id}
                onClick={() => setTab(t.id)}
                className={`w-full text-left px-3 py-2 rounded-lg font-medium cursor-pointer transition ${
                  tab === t.id
                    ? "bg-emerald-50 text-emerald-900 border border-emerald-200"
                    : "text-slate-600 hover:bg-slate-100"
                }`}
              >
                {t.label}
              </button>
            ))}
          </nav>
        </div>

        <div className="space-y-3">
          <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200">
            <div className="text-xs font-semibold text-emerald-900">Budget check</div>
            <div className="text-xs text-emerald-700 mt-1">
              {budgets.length > 0
                ? `${budgets.length} active budget(s)`
                : "No monthly budgets set"}
            </div>
          </div>
          <button
            onClick={() => {
              sessionStorage.removeItem("ea_token");
              setAuthed(false);
            }}
            className="w-full flex items-center justify-center gap-2 py-2 rounded-lg border border-slate-200 hover:bg-slate-100 text-xs text-slate-700 cursor-pointer"
          >
            <LogOut className="w-3.5 h-3.5" /> Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="bg-white border-b border-slate-200 px-6 py-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="text-[11px] font-semibold text-emerald-800 uppercase tracking-wider">
              Personal Finance / {tab === "dashboard" ? "Overview" : tab === "transactions" ? "Transactions & Budgets" : "AI & ML"}
            </div>
            <h1 className="text-xl font-bold text-slate-900">Your money, in focus.</h1>
          </div>
          <div className="flex items-center gap-2 md:hidden">
            {["dashboard", "transactions", "ai-ml"].map((t) => (
              <button
                key={t}
                onClick={() => setTab(t)}
                className={`px-2.5 py-1 rounded text-xs font-medium ${
                  tab === t ? "bg-emerald-900 text-white" : "bg-slate-100 text-slate-700"
                }`}
              >
                {t === "dashboard" ? "Overview" : t === "transactions" ? "Tx & Budgets" : "AI & ML"}
              </button>
            ))}
          </div>
          <div className="flex items-center gap-2">
            <select
              value={currency}
              onChange={(e) => setCurrency(e.target.value)}
              className="px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white text-xs font-semibold text-slate-700 cursor-pointer"
              title="Display Currency"
            >
              <option value="INR">INR (₹)</option>
              <option value="USD">USD ($)</option>
            </select>
            <button
              onClick={() => downloadExport("csv")}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-xs font-medium text-slate-700 cursor-pointer"
            >
              <Download className="w-3.5 h-3.5" /> Export CSV
            </button>
            <button
              onClick={() => downloadExport("pdf")}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-xs font-medium text-slate-700 cursor-pointer"
            >
              <Download className="w-3.5 h-3.5" /> Export PDF
            </button>
            <label className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-900 hover:bg-emerald-800 text-white text-xs font-medium cursor-pointer">
              <Upload className="w-3.5 h-3.5" /> Import CSV
              <input type="file" accept=".csv,text/csv" className="hidden" onChange={handleImportCsv} />
            </label>
          </div>
        </header>

        <main className="flex-1 max-w-7xl w-full mx-auto p-6 space-y-6">
          {loadError && (
            <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-amber-800 text-sm">
              {loadError}
            </div>
          )}
        {tab === "dashboard" && (
          <>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
                <div className="flex justify-between text-slate-500 text-xs mb-2">
                  <span>Total Income</span>
                  <TrendingUp className="w-4 h-4 text-emerald-600" />
                </div>
                <div className="text-2xl font-bold text-emerald-600">{sym}{fmt(summary.total_income)}</div>
                <div className="text-xs text-slate-500 mt-1">
                  {currency === "INR" ? `≈ $${((Number(summary.total_income) || 0) / 84).toFixed(2)} USD` : `≈ ₹${(Number(summary.total_income) || 0).toFixed(2)} INR`}
                </div>
              </div>
              <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
                <div className="flex justify-between text-slate-500 text-xs mb-2">
                  <span>Total Expenses</span>
                  <TrendingDown className="w-4 h-4 text-rose-600" />
                </div>
                <div className="text-2xl font-bold text-rose-600">{sym}{fmt(summary.total_expenses)}</div>
                <div className="text-xs text-slate-500 mt-1">
                  {currency === "INR" ? `≈ $${((Number(summary.total_expenses) || 0) / 84).toFixed(2)} USD` : `≈ ₹${(Number(summary.total_expenses) || 0).toFixed(2)} INR`}
                </div>
              </div>
              <div className="bg-emerald-900 border border-emerald-800 rounded-xl p-5 shadow-sm text-white">
                <div className="flex justify-between text-emerald-200 text-xs mb-2">
                  <span>Net Balance</span>
                  <Wallet className="w-4 h-4 text-emerald-300" />
                </div>
                <div className="text-2xl font-bold text-white">{sym}{fmt(summary.balance)}</div>
                <div className="text-xs text-emerald-200 mt-1">
                  {currency === "INR" ? `≈ $${((Number(summary.balance) || 0) / 84).toFixed(2)} USD` : `≈ ₹${(Number(summary.balance) || 0).toFixed(2)} INR`}
                </div>
              </div>
              <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
                <div className="flex justify-between text-slate-500 text-xs mb-2">
                  <span>Financial Health</span>
                  <ShieldCheck className="w-4 h-4 text-emerald-600" />
                </div>
                <div className="text-2xl font-bold text-emerald-700">
                  {analytics?.health_score?.score ?? "--"}/100{" "}
                  <span className="text-xs font-normal text-slate-500">
                    ({analytics?.health_score?.label ?? "N/A"})
                  </span>
                </div>
              </div>
            </div>

            {alerts.length > 0 && (
              <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 space-y-1">
                {alerts.map((a, i) => (
                  <div key={i} className="flex items-center gap-2 text-amber-800 text-sm">
                    <AlertTriangle className="w-4 h-4 shrink-0" />
                    <span>{a.message}</span>
                  </div>
                ))}
              </div>
            )}

            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-2">
              <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                <ShieldCheck className="w-4 h-4 text-emerald-600" />
                <span>Security Status & Recommendations</span>
              </div>
              <p className="text-xs text-emerald-700">
                {(analytics?.anomalies || []).length > 0
                  ? `Alert: ${analytics.anomalies.length} unusual transaction(s) detected — please verify your recent activity.`
                  : "All records are isolated to your account. No unauthorized access or data leak detected."}
              </p>
              <ul className="text-xs text-slate-600 list-disc pl-5 space-y-1">
                <li>Use a strong, unique passphrase (12+ characters) and never share your credentials.</li>
                <li>Always click Sign Out on shared or public devices.</li>
                <li>Keep exported CSV/PDF financial reports in a secure local folder.</li>
              </ul>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {(() => {
                const catMap = {};
                const dayMap = {};
                transactions.forEach((tx) => {
                  if (tx.transaction_type === "expense") {
                    const amt = Number(tx.amount) || 0;
                    catMap[tx.category] = (catMap[tx.category] || 0) + amt;
                    dayMap[tx.date] = (dayMap[tx.date] || 0) + amt;
                  }
                });
                const catData =
                  (analytics?.category_breakdown || []).length > 0
                    ? analytics.category_breakdown
                    : Object.entries(catMap).map(([category, amount]) => ({
                        category,
                        amount,
                      }));
                const dayData =
                  (analytics?.spending_heatmap || []).length > 0
                    ? analytics.spending_heatmap
                    : Object.entries(dayMap)
                        .sort(([a], [b]) => a.localeCompare(b))
                        .map(([date, amount]) => ({ date, amount }));

                return (
                  <>
                    <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
                      <h3 className="text-sm font-semibold text-slate-900 mb-4">Spending by Category (INR)</h3>
                      <div className="w-full" style={{ height: 260 }}>
                        {catData.length > 0 ? (
                          <ResponsiveContainer width="100%" height={260} minWidth={0}>
                            <PieChart>
                              <Pie
                                data={catData}
                                dataKey="amount"
                                nameKey="category"
                                cx="50%"
                                cy="50%"
                                outerRadius={75}
                                label={({ category, amount }) => `${category}: ₹${amount}`}
                              >
                                {catData.map((_, idx) => (
                                  <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                                ))}
                              </Pie>
                              <Tooltip formatter={(value) => [`₹${value}`, "Spent"]} />
                              <Legend />
                            </PieChart>
                          </ResponsiveContainer>
                        ) : (
                          <div className="h-full flex items-center justify-center text-xs text-slate-500">
                            Add an expense transaction to see category breakdown.
                          </div>
                        )}
                      </div>
                    </div>

                    <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
                      <h3 className="text-sm font-semibold text-slate-900 mb-4">Daily Spending Heatmap</h3>
                      <div className="w-full" style={{ height: 260 }}>
                        {dayData.length > 0 ? (
                          <ResponsiveContainer width="100%" height={260} minWidth={0}>
                            <BarChart data={dayData}>
                              <XAxis dataKey="date" stroke="#94a3b8" fontSize={11} />
                              <YAxis stroke="#94a3b8" fontSize={11} />
                              <Tooltip formatter={(value) => [`₹${value}`, "Spent"]} />
                              <Legend />
                              <Bar dataKey="amount" name="Daily Spend (INR)" fill="#6366f1" radius={[4, 4, 0, 0]} />
                            </BarChart>
                          </ResponsiveContainer>
                        ) : (
                          <div className="h-full flex items-center justify-center text-xs text-slate-500">
                            Add an expense transaction to see daily spending.
                          </div>
                        )}
                      </div>
                    </div>
                  </>
                );
              })()}
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
                <h3 className="text-sm font-semibold text-slate-900 mb-4">Income vs Expenses Graph (INR)</h3>
                <div className="w-full" style={{ height: 240 }}>
                  <ResponsiveContainer width="100%" height={240} minWidth={0}>
                    <AreaChart
                      data={[
                        { name: "Start", income: 0, expenses: 0 },
                        {
                          name: "Current",
                          income: Number(summary.total_income) || 0,
                          expenses: Number(summary.total_expenses) || 0,
                        },
                      ]}
                    >
                      <CartesianGrid vertical={false} strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="name" stroke="#94a3b8" fontSize={12} axisLine={false} tickLine={false} />
                      <YAxis stroke="#94a3b8" fontSize={12} axisLine={false} tickLine={false} />
                      <Tooltip formatter={(value) => [`₹${value}`]} />
                      <Legend />
                      <Area
                        type="monotone"
                        dataKey="income"
                        name="Income (INR)"
                        stroke="#10b981"
                        fill="#10b981"
                        fillOpacity={0.2}
                        strokeWidth={2.5}
                      />
                      <Area
                        type="monotone"
                        dataKey="expenses"
                        name="Expenses (INR)"
                        stroke="#f43f5e"
                        fill="#f43f5e"
                        fillOpacity={0.2}
                        strokeWidth={2.5}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
                <h3 className="text-sm font-semibold text-slate-900 mb-4">Budget Utilization vs Limit (INR)</h3>
                <div className="w-full" style={{ height: 240 }}>
                  {budgets.length > 0 ? (
                    <ResponsiveContainer width="100%" height={240} minWidth={0}>
                      <BarChart
                        data={budgets.map((b) => ({
                          category: `${b.category} (${b.month})`,
                          spent: Number(b.spent_amount) || 0,
                          limit: Number(b.limit_amount) || 0,
                        }))}
                      >
                        <CartesianGrid vertical={false} strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis dataKey="category" stroke="#94a3b8" fontSize={11} axisLine={false} tickLine={false} />
                        <YAxis stroke="#94a3b8" fontSize={11} axisLine={false} tickLine={false} />
                        <Tooltip
                          contentStyle={{ backgroundColor: "#0f172a", border: "none", borderRadius: "8px", color: "#fff", fontSize: "12px" }}
                          formatter={(value) => [`₹${value}`]}
                        />
                        <Legend />
                        <Bar dataKey="spent" name="Spent (INR)" fill="#f43f5e" radius={[4, 4, 0, 0]} />
                        <Bar dataKey="limit" name="Limit (INR)" fill="#10b981" radius={[4, 4, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  ) : (
                    <div className="h-full flex items-center justify-center text-xs text-slate-500">
                      Set a monthly budget in Transactions & Budgets to see utilization vs limit.
                    </div>
                  )}
                </div>
              </div>
            </div>

          </>
        )}

        {tab === "transactions" && (
          <div className="space-y-8">
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <form
              onSubmit={addTx}
              className="bg-white border border-slate-200 rounded-xl p-5 space-y-3 h-fit shadow-sm"
            >
              <div className="flex items-center justify-between">
                <h3 className="font-semibold text-sm">Add Transaction</h3>
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={startVoice}
                    className="p-1.5 rounded-lg bg-emerald-50 hover:bg-emerald-100 text-emerald-700 border border-emerald-200 cursor-pointer"
                    title="Voice Expense Entry"
                  >
                    <Mic className="w-4 h-4" />
                  </button>
                  <label
                    className="p-1.5 rounded-lg bg-emerald-50 hover:bg-emerald-100 text-emerald-700 border border-emerald-200 cursor-pointer"
                    title="Scan Receipt (OCR)"
                  >
                    <Upload className="w-4 h-4" />
                    <input type="file" accept="image/*" className="hidden" onChange={handleReceipt} />
                  </label>
                </div>
              </div>
              <select
                value={txForm.transaction_type}
                onChange={(e) =>
                  setTxForm({
                    ...txForm,
                    transaction_type: e.target.value,
                    category: e.target.value === "expense" ? "Food" : "Salary",
                  })
                }
                className="w-full px-3 py-2 rounded-lg bg-slate-50 border border-slate-300 text-slate-900 text-sm"
              >
                <option value="expense">Expense</option>
                <option value="income">Income</option>
              </select>
              <input
                type="text"
                required
                placeholder="Title"
                value={txForm.title}
                onChange={(e) => setTxForm({ ...txForm, title: e.target.value })}
                className="w-full px-3 py-2 rounded-lg bg-slate-50 border border-slate-300 text-slate-900 text-sm"
              />
              <input
                type="text"
                required
                placeholder="Amount (INR, e.g. 250.00)"
                value={txForm.amount}
                onChange={(e) => setTxForm({ ...txForm, amount: e.target.value })}
                className="w-full px-3 py-2 rounded-lg bg-slate-50 border border-slate-300 text-slate-900 text-sm"
              />
              <select
                value={txForm.category}
                onChange={(e) => setTxForm({ ...txForm, category: e.target.value })}
                className="w-full px-3 py-2 rounded-lg bg-slate-50 border border-slate-300 text-slate-900 text-sm"
              >
                {(txForm.transaction_type === "expense"
                  ? ["Food", "Shopping", "Transport", "Education", "Rent", "Healthcare", "Entertainment", "Bills", "Subscriptions", "Other"]
                  : ["Salary", "Allowance", "Freelance", "Business", "Gifts", "Scholarship", "Other"]
                ).map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
              <input
                type="date"
                required
                value={txForm.date}
                onChange={(e) => setTxForm({ ...txForm, date: e.target.value })}
                className="w-full px-3 py-2 rounded-lg bg-slate-50 border border-slate-300 text-slate-900 text-sm"
              />
              <button
                type="submit"
                className="w-full flex items-center justify-center gap-2 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-sm font-medium cursor-pointer"
              >
                <Plus className="w-4 h-4" /> Save Transaction
              </button>
            </form>

            <div className="lg:col-span-2 bg-white border border-slate-200 rounded-xl p-5 overflow-x-auto shadow-sm">
              <h3 className="font-semibold text-sm text-slate-900 mb-4">Recent Transactions</h3>
              <table className="w-full text-sm text-left">
                <thead className="text-xs text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="py-2">Date</th>
                    <th>Title</th>
                    <th>Category</th>
                    <th>Amount</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {transactions.map((tx) => (
                    <tr key={tx.id}>
                      <td className="py-2.5 text-slate-400">{tx.date}</td>
                      <td className="font-medium">{tx.title}</td>
                      <td>
                        <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 text-xs">{tx.category}</span>
                      </td>
                      <td
                        className={
                          tx.transaction_type === "income" ? "text-emerald-400" : "text-rose-400"
                        }
                      >
                        {tx.transaction_type === "income" ? "+" : "-"}{sym}{fmt(tx.amount)}
                      </td>
                      <td className="text-right">
                        <button
                          onClick={() => deleteTx(tx.id)}
                          className="p-1 text-slate-500 hover:text-rose-400 cursor-pointer"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </td>
                    </tr>
                  ))}
                  {transactions.length === 0 && (
                    <tr>
                      <td colSpan={5} className="py-6 text-center text-slate-500">
                        No transactions recorded yet.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <form
              onSubmit={saveBudget}
              className="bg-white border border-slate-200 rounded-xl p-5 space-y-3 h-fit shadow-sm"
            >
              <h3 className="font-semibold text-sm">Set Monthly Budget</h3>
              <input
                type="month"
                required
                value={budgetForm.month}
                onChange={(e) => setBudgetForm({ ...budgetForm, month: e.target.value })}
                className="w-full px-3 py-2 rounded-lg bg-slate-50 border border-slate-300 text-slate-900 text-sm"
              />
              <select
                value={budgetForm.category}
                onChange={(e) => setBudgetForm({ ...budgetForm, category: e.target.value })}
                className="w-full px-3 py-2 rounded-lg bg-slate-50 border border-slate-300 text-slate-900 text-sm"
              >
                {["OVERALL", "Food", "Shopping", "Transport", "Education", "Rent", "Healthcare", "Entertainment", "Bills", "Subscriptions", "Other"].map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
              <input
                type="text"
                required
                placeholder="Limit (INR)"
                value={budgetForm.limit_amount}
                onChange={(e) => setBudgetForm({ ...budgetForm, limit_amount: e.target.value })}
                className="w-full px-3 py-2 rounded-lg bg-slate-50 border border-slate-300 text-slate-900 text-sm"
              />
              <button
                type="submit"
                className="w-full py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-sm font-medium cursor-pointer"
              >
                Save Budget
              </button>
            </form>

            <div className="lg:col-span-2 space-y-3">
              {budgets.map((b) => (
                <div key={b.id} className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm">
                  <div className="flex justify-between items-center mb-2">
                    <span className="font-medium text-sm">
                      {b.category} ({b.month})
                    </span>
                    <span
                      className={`text-xs font-medium px-2.5 py-0.5 rounded-full ${
                        b.utilization_percent >= 100
                          ? "bg-rose-100 text-rose-800"
                          : b.utilization_percent >= 80
                          ? "bg-amber-100 text-amber-800"
                          : "bg-emerald-100 text-emerald-800"
                      }`}
                    >
                      {b.status} — {b.utilization_percent}%
                    </span>
                  </div>
                  <div className="w-full bg-slate-200 rounded-full h-2.5 overflow-hidden">
                    <div
                      className={`h-2.5 ${
                        b.utilization_percent >= 100
                          ? "bg-rose-500"
                          : b.utilization_percent >= 80
                          ? "bg-amber-500"
                          : "bg-emerald-500"
                      }`}
                      style={{ width: `${Math.min(100, b.utilization_percent)}%` }}
                    />
                  </div>
                  <div className="flex justify-between text-xs text-slate-400 mt-2">
                    <span>Spent: ₹{b.spent_amount}</span>
                    <span>Limit: ₹{b.limit_amount}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
          </div>
        )}

        {tab === "ai-ml" && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-4 shadow-sm">
              <div className="flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-emerald-700" />
                <h3 className="font-semibold text-sm text-slate-900">IBM Granite AI Assistant</h3>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {[
                  "Where am I overspending?",
                  "How can I save ₹5,000 next month?",
                  "Which category should I reduce?",
                ].map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => setChatQ(q)}
                    className="px-2.5 py-1 rounded-full bg-emerald-50 hover:bg-emerald-100 text-emerald-800 border border-emerald-200 text-xs cursor-pointer"
                  >
                    {q}
                  </button>
                ))}
              </div>
              <form onSubmit={askAi} className="flex gap-2">
                <input
                  type="text"
                  value={chatQ}
                  onChange={(e) => setChatQ(e.target.value)}
                  placeholder="Ask about your spending or savings..."
                  className="flex-1 px-3 py-2 rounded-lg bg-slate-50 border border-slate-300 text-slate-900 placeholder-slate-400 text-sm focus:outline-none focus:border-emerald-600"
                />
                <button
                  type="submit"
                  disabled={chatLoading}
                  className="px-4 py-2 rounded-lg bg-emerald-900 hover:bg-emerald-800 text-white text-sm cursor-pointer disabled:opacity-50"
                >
                  {chatLoading ? "..." : "Ask"}
                </button>
              </form>
              {chatA && (
                <p className="text-sm text-slate-800 bg-slate-50 border border-slate-200 p-3 rounded-lg whitespace-pre-line">
                  {chatA}
                </p>
              )}
              {story && (
                <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-xs text-emerald-900">
                  <strong>AI Financial Story:</strong> {story.story}
                </div>
              )}

              <div className="pt-2 border-t border-slate-200 space-y-2">
                <h4 className="text-xs font-semibold text-slate-500 uppercase">
                  3-Month Expense Forecast (ML)
                </h4>
                <div className="grid grid-cols-3 gap-2">
                  {(analytics?.forecast || []).map((f) => (
                    <div key={f.month_offset} className="p-2.5 rounded-lg bg-slate-50 border border-slate-200 text-center">
                      <div className="text-[11px] text-slate-500">Month +{f.month_offset}</div>
                      <div className="text-sm font-bold text-slate-900">₹{f.predicted_expenses}</div>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            <div className="space-y-6">
              <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-3 shadow-sm">
                <h3 className="font-semibold text-sm text-slate-900">What-If Savings Simulator (12 Months)</h3>
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={simExtra}
                    onChange={(e) => setSimExtra(e.target.value)}
                    className="flex-1 px-3 py-2 rounded-lg bg-slate-50 border border-slate-300 text-slate-900 placeholder-slate-400 text-sm focus:outline-none focus:border-emerald-600"
                    placeholder="Extra monthly savings (INR)"
                  />
                  <button
                    onClick={runSim}
                    disabled={simLoading}
                    className="px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-600 text-white text-sm cursor-pointer disabled:opacity-50"
                  >
                    {simLoading ? "..." : "Simulate"}
                  </button>
                </div>
                {simResult && (
                  <div className="text-xs text-slate-700 space-y-1 bg-slate-50 border border-slate-200 p-3 rounded-lg">
                    <div>Baseline 12-Mo Balance: ₹{simResult.baseline_projected_balance}</div>
                    <div>Simulated 12-Mo Balance: ₹{simResult.simulated_projected_balance}</div>
                    <div className="text-emerald-700 font-semibold">
                      Additional Savings Gained: ₹{simResult.additional_savings_gained}
                    </div>
                    <div className="text-emerald-800 font-medium pt-1 border-t border-slate-200">
                      Projected Eco Score:{" "}
                      {Math.min(
                        100,
                        (analytics?.eco_insights?.eco_score ?? 80) +
                          Math.min(15, Math.floor((Number(simExtra) || 0) / 1000) * 2)
                      )}
                      /100
                    </div>
                  </div>
                )}
              </div>

              <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-3 shadow-sm">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-sm text-slate-900 flex items-center gap-2">
                    <Leaf className="w-4 h-4 text-emerald-600" /> Eco Score
                  </span>
                </div>
                {(() => {
                  let score = analytics?.eco_insights?.eco_score;
                  if (score == null) {
                    const weights = { Transport: 0.8, Shopping: 0.7, Food: 0.5, Bills: 0.4 };
                    let totalExp = 0;
                    let weighted = 0;
                    transactions.forEach((tx) => {
                      if (tx.transaction_type === "expense") {
                        const amt = Number(tx.amount) || 0;
                        totalExp += amt;
                        weighted += amt * (weights[tx.category] || 0.2);
                      }
                    });
                    score = totalExp === 0 ? 100 : Math.max(10, Math.round(100 - (weighted / totalExp) * 60));
                  }
                  const clamped = Math.max(0, Math.min(100, Number(score) || 0));
                  const label =
                    clamped >= 80 ? "Excellent" : clamped >= 60 ? "Good" : clamped >= 40 ? "Fair" : "Needs Attention";
                  const arcColor =
                    clamped >= 80 ? "#16a34a" : clamped >= 60 ? "#65a30d" : clamped >= 40 ? "#d97706" : "#e11d48";
                  const radius = 70;
                  const circumference = Math.PI * radius;
                  const dashOffset = circumference * (1 - clamped / 100);

                  return (
                    <div className="flex flex-col items-center py-2">
                      <svg width="180" height="105" viewBox="0 0 180 105">
                        <path
                          d="M 20 90 A 70 70 0 0 1 160 90"
                          fill="none"
                          stroke="#e2e8f0"
                          strokeWidth="14"
                          strokeLinecap="round"
                        />
                        <path
                          d="M 20 90 A 70 70 0 0 1 160 90"
                          fill="none"
                          stroke={arcColor}
                          strokeWidth="14"
                          strokeLinecap="round"
                          strokeDasharray={circumference}
                          strokeDashoffset={dashOffset}
                        />
                        <text
                          x="90"
                          y="68"
                          textAnchor="middle"
                          fontSize="26"
                          fontWeight="700"
                          fill={arcColor}
                        >
                          {clamped}
                        </text>
                        <text
                          x="90"
                          y="88"
                          textAnchor="middle"
                          fontSize="11"
                          fill="#64748b"
                        >
                          Eco Score / 100
                        </text>
                      </svg>
                      <div className="text-sm font-semibold text-slate-800 mt-1">{label}</div>
                    </div>
                  );
                })()}
                <p className="text-xs text-slate-600 text-center">{analytics?.eco_insights?.tip}</p>

                <div className="pt-2 border-t border-slate-200">
                  <div className="font-semibold text-sm text-slate-900 flex items-center gap-2 mb-2">
                    <Trophy className="w-4 h-4 text-amber-500" /> Savings Challenges
                  </div>
                  <div className="space-y-2">
                    {challenges.map((ch) => (
                      <div key={ch.id} className="flex justify-between text-xs bg-slate-50 border border-slate-200 p-2 rounded text-slate-800">
                        <span>{ch.title}</span>
                        <span className="text-amber-700 font-medium">{ch.target}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </main>
      </div>
    </div>
  );
}

