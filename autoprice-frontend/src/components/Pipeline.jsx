import { useEffect, useRef, useState } from "react";
import { analyzeStream, analyzeProduct } from "../api";

const STAGES = [
  { key: "competitor_scan", icon: "🕵️", label: "Competitor Scan", desc: "Agents scrape competitor prices" },
  { key: "sentiment", icon: "🧠", label: "Market Sentiment", desc: "LLM evaluates market dynamics" },
  { key: "pricing", icon: "💰", label: "Pricing Decision", desc: "Strategy agent sets optimal price" },
];

export default function Pipeline({ productId, onComplete }) {
  const [stages, setStages] = useState({});
  const [error, setError] = useState(null);
  const busy = useRef(false);

  useEffect(() => {
    if (!productId) return;
    setStages({});
    setError(null);
    busy.current = true;

    (async () => {
      try {
        await analyzeStream(productId, evt => {
          if (evt.type === "stage") {
            setStages(s => ({ ...s, [evt.stage]: evt.status }));
          } else if (evt.type === "done") {
            busy.current = false;
            onComplete && onComplete(evt.result);
          }
        });
      } catch {
        // Fallback if SSE endpoint missing: run normal analysis
        try {
          const res = await analyzeProduct(productId);
          setStages({ competitor_scan: "done", sentiment: "done", pricing: "done" });
          busy.current = false;
          onComplete && onComplete(res);
        } catch (e2) {
          busy.current = false;
          setError(e2.message);
        }
      }
    })();
  }, [productId]);

  return (
    <div className="panel pipeline-panel">
      <div className="panel-head">
        <h3>Agent Pipeline</h3>
        <span className="live-dot">LIVE</span>
      </div>
      <div className="stages">
        {STAGES.map(s => {
          const st = stages[s.key];
          return (
            <div key={s.key} className={`stage ${st || "idle"}`}>
              <div className="stage-icon">{s.icon}</div>
              <div className="stage-text">
                <div className="stage-label">{s.label}</div>
                <div className="stage-desc">{st === "running" ? "processing…" : s.desc}</div>
              </div>
              <div className="stage-status">
                {st === "running" && <span className="spinner" />}
                {st === "done" && <span className="check">✓</span>}
              </div>
            </div>
          );
        })}
      </div>
      {error && <div className="error-box">Pipeline error: {error}</div>}
    </div>
  );
}