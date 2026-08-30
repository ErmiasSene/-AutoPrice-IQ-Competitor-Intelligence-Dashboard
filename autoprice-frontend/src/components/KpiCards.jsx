export default function KpiCards({ analyses, products }) {
  const list = Object.values(analyses).filter(a => a && a.recommendation);
  const analyzed = list.length;
  const avgConf = analyzed
    ? list.reduce((s, a) => s + (a.recommendation.confidence_score || 0), 0) / analyzed
    : 0;
  const increases = list.filter(a => a.recommendation.action === "increase").length;
  const decreases = list.filter(a => a.recommendation.action === "decrease").length;
  const avgTime = analyzed
    ? list.reduce((s, a) => s + (a.processing_time_seconds || 0), 0) / analyzed
    : 0;

  const cards = [
    { label: "Products Monitored", value: products.length, sub: `${analyzed} analyzed`, accent: "cyan" },
    { label: "Avg Model Confidence", value: analyzed ? `${Math.round(avgConf * 100)}%` : "—", sub: "Groq Llama-3.3 70B", accent: "violet" },
    { label: "Price Actions", value: `${increases}↑ ${decreases}↓`, sub: `${analyzed - increases - decreases} maintain`, accent: "amber" },
    { label: "Avg Pipeline Time", value: analyzed ? `${avgTime.toFixed(1)}s` : "—", sub: "scan → sentiment → pricing", accent: "green" },
  ];

  return (
    <div className="kpi-grid">
      {cards.map(c => (
        <div key={c.label} className={`kpi-card accent-${c.accent}`}>
          <div className="kpi-label">{c.label}</div>
          <div className="kpi-value">{c.value}</div>
          <div className="kpi-sub">{c.sub}</div>
        </div>
      ))}
    </div>
  );
}