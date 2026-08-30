import { useEffect, useState } from "react";
import { getHealth, getProducts, analyzeAll } from "./api";
import KpiCards from "./components/KpiCards";
import ProductTable from "./components/ProductTable";
import Pipeline from "./components/Pipeline";
import AnalysisDetail from "./components/AnalysisDetail";

export default function App() {
  const [health, setHealth] = useState(null);
  const [products, setProducts] = useState([]);
  const [analyses, setAnalyses] = useState({});
  const [selectedId, setSelectedId] = useState(null);
  const [runningAll, setRunningAll] = useState(false);
  const [toasts, setToasts] = useState([]);

  const toast = (msg, kind = "info") => {
    const id = Date.now() + Math.random();
    setToasts(t => [...t, { id, msg, kind }]);
    setTimeout(() => setToasts(t => t.filter(x => x.id !== id)), 3500);
  };

  useEffect(() => {
    getHealth().then(setHealth).catch(() => setHealth({ status: "down" }));
    getProducts()
      .then(p => { setProducts(p); if (p.length) setSelectedId(p[0].id); })
      .catch(() => toast("Backend unreachable — run: uvicorn app.main:app", "error"));
  }, []);

  const runAll = async () => {
    setRunningAll(true);
    toast("Analyzing full portfolio…");
    try {
      const res = await analyzeAll();
      const map = {};
      res.results.forEach(r => { if (r.product) map[r.product.id] = r; });
      setAnalyses(map);
      toast(`Analyzed ${res.successful}/${res.total_products} products`, "success");
    } catch (e) {
      toast("Bulk analysis failed: " + e.message, "error");
    }
    setRunningAll(false);
  };

  const analysis = selectedId ? analyses[selectedId] : null;

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="logo">⚡ AutoPrice-IQ</div>
        <div className="stack">
          <span className="chip">LangGraph</span>
          <span className="chip">Groq</span>
          <span className="chip">FastAPI</span>
          <span className="chip">React</span>
        </div>
        <div className={`sys ${health?.status === "ok" ? "ok" : "down"}`}>
          <span className="dot" /> {health?.status === "ok" ? "Agent Online" : "Agent Offline"}
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <h1>Competitor Intelligence Dashboard</h1>
            <p className="muted">Autonomous multi-agent pricing orchestration</p>
          </div>
          <button className="btn primary" onClick={runAll} disabled={runningAll}>
            {runningAll ? "Analyzing…" : "▶ Analyze All"}
          </button>
        </header>

        <KpiCards analyses={analyses} products={products} />

        <div className="workspace">
          <ProductTable
            products={products}
            analyses={analyses}
            selectedId={selectedId}
            onSelect={setSelectedId}
          />
          <section className="detail">
            {selectedId ? (
              <>
                <Pipeline
                  productId={selectedId}
                  onComplete={result => {
                    setAnalyses(prev => ({ ...prev, [selectedId]: result }));
                    toast("Analysis complete", "success");
                  }}
                />
                <AnalysisDetail analysis={analysis} />
              </>
            ) : (
              <div className="panel placeholder">Select a product to run the agent</div>
            )}
          </section>
        </div>
      </main>

      <div className="toasts">
        {toasts.map(t => <div key={t.id} className={`toast ${t.kind}`}>{t.msg}</div>)}
      </div>
    </div>
  );
}