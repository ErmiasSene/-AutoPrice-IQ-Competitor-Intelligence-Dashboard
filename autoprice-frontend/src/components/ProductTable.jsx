const ACTION_STYLE = { increase: "up", decrease: "down", maintain: "flat" };

export default function ProductTable({ products, analyses, selectedId, onSelect }) {
  return (
    <div className="panel table-panel">
      <div className="panel-head">
        <h3>Product Portfolio</h3>
        <span className="muted">{products.length} SKUs</span>
      </div>
      <table className="product-table">
        <thead>
          <tr>
            <th>Product</th>
            <th>Price</th>
            <th>Recommended</th>
            <th>Action</th>
          </tr>
        </thead>
        <tbody>
          {products.map(p => {
            const a = analyses[p.id];
            const rec = a?.recommendation;
            return (
              <tr
                key={p.id}
                className={selectedId === p.id ? "selected" : ""}
                onClick={() => onSelect(p.id)}
              >
                <td>
                  <div className="p-name">{p.name}</div>
                  <div className="p-sku">{p.sku} · {p.category}</div>
                </td>
                <td className="mono">${p.current_price.toFixed(2)}</td>
                <td className="mono">
                  {rec ? `$${rec.recommended_price.toFixed(2)}` : <span className="muted">—</span>}
                </td>
                <td>
                  {rec ? (
                    <span className={`badge action-${ACTION_STYLE[rec.action] || "flat"}`}>
                      {rec.action.toUpperCase()}
                    </span>
                  ) : (
                    <span className="badge action-idle">PENDING</span>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}