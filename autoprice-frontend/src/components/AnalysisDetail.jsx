import { useEffect, useState } from "react";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell, ReferenceLine,
} from "recharts";

export default function AnalysisDetail({ analysis }) {
  const rec = analysis?.recommendation;
  const product = analysis?.product;
  const comps = analysis?.competitors || [];
  const sent = analysis?.sentiment;

  const [simPrice, setSimPrice] = useState(0);
  useEffect(() => {
    setSimPrice(rec?.recommended_price || product?.current_price || 0);
  }, [analysis]);

  if (!analysis) return null;

  const chartData = [
    { name: "US", price: product.current_price },
    ...comps.map(c => ({ name: c.competitor_name, price: c.price })),
  ];
  const compAvg = comps.length
    ? comps.reduce((s, c) => s + c.price, 0) / comps.length
    : null;

  // What-if simulator math
  const cost = product.cost_price || 0;
  const margin = simPrice > 0 ? ((simPrice - cost) / simPrice) * 100 : 0;
  const delta = compAvg ? ((simPrice - compAvg) / compAvg) * 100 : 0;
  const position = delta < -5 ? "AGGRESSIVE" : delta > 5 ? "PREMIUM" : "COMPETITIVE";

  const exportReport = () => {
    const blob = new Blob([JSON.stringify(analysis, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `autoprice-${product.sku}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="detail-stack">
      {/* Recommendation */}
      {rec && (
        <div className="panel rec-panel">
          <div className="panel-head">
            <h3>Pricing Decision</h3>
            <button className="btn ghost" onClick={exportReport}>⬇ Export</button>
          </div>
          <div className="rec-grid">
            <div>
              <div className="rec-price mono">${rec.recommended_price.toFixed(2)}</div>
              <div className={`rec-change ${rec.price_change_percent >= 0 ? "up" : "down"}`}>
                {rec.price_change_percent >= 0 ? "▲" : "▼"} {Math.abs(rec.price_change_percent).toFixed(1)}% vs current
              </div>
            </div>
            <div>
              <div className="conf-label">Confidence {Math.round(rec.confidence_score * 100)}%</div>
              <div className="conf-bar"><div className="conf-fill" style={{ width: `${rec.confidence_score * 100}%` }} /></div>
              <div className="rec-meta">
                <span className={`badge action-${rec.action === "increase" ? "up" : rec.action === "decrease" ? "down" : "flat"}`}>{rec.action.toUpperCase()}</span>
                <span className="badge urgency">{rec.urgency.replace("_", " ").toUpperCase()}</span>
              </div>
            </div>
          </div>
          <p className="reasoning">“{rec.reasoning}”</p>
        </div>
      )}

      {/* Competitor chart */}
      <div className="panel">
        <div className="panel-head"><h3>Competitor Positioning</h3></div>
        <div style={{ height: 200 }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
              <XAxis dataKey="name" tick={{ fontSize: 11, fill: "#8b98a9" }} />
              <YAxis tick={{ fontSize: 11, fill: "#8b98a9" }} />
              <Tooltip cursor={{ fill: "rgba(255,255,255,0.04)" }} />
              {compAvg && (
                <ReferenceLine y={compAvg} stroke="#f59e0b" strokeDasharray="4 4" />
              )}
              <Bar dataKey="price" radius={[4, 4, 0, 0]}>
                {chartData.map((d, i) => (
                  <Cell key={i} fill={i === 0 ? "#22d3ee" : "#3b4a63"} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Sentiment */}
      {sent && (
        <div className="panel">
          <div className="panel-head"><h3>Market Intelligence</h3></div>
          <div className="sent-grid">
            <div className="sent-item"><span className="muted">Sentiment</span><b>{sent.overall_sentiment}</b></div>
            <div className="sent-item"><span className="muted">Price Sensitivity</span><b>{sent.price_sensitivity}</b></div>
            <div className="sent-item"><span className="muted">Pressure</span><b>{sent.competitive_pressure}</b></div>
            <div className="sent-item"><span className="muted">Demand</span><b>{sent.demand_trend}</b></div>
          </div>
          <div className="themes">
            {(sent.key_themes || []).map(t => <span key={t} className="chip">{t}</span>)}
          </div>
        </div>
      )}

      {/* What-if simulator */}
      <div className="panel">
        <div className="panel-head"><h3>What-If Price Simulator</h3></div>
        <input
          type="range"
          min={cost}
          max={product.max_price || product.current_price * 2}
          step="0.5"
          value={simPrice}
          onChange={e => setSimPrice(parseFloat(e.target.value))}
        />
        <div className="sim-price mono">${simPrice.toFixed(2)}</div>
        <div className="sim-stats">
          <div className="sim-item"><span className="muted">Margin</span><b>{margin.toFixed(1)}%</b></div>
          <div className="sim-item"><span className="muted">vs Competitors</span><b>{delta >= 0 ? "+" : ""}{delta.toFixed(1)}%</b></div>
          <div className="sim-item"><span className="muted">Position</span><b className={position.toLowerCase()}>{position}</b></div>
        </div>
      </div>
    </div>
  );
}