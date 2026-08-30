const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export async function getHealth() {
  const r = await fetch(`${API_URL}/health`);
  if (!r.ok) throw new Error("backend down");
  return r.json();
}

export async function getProducts() {
  const r = await fetch(`${API_URL}/products`);
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return r.json();
}

export async function analyzeProduct(productId) {
  const r = await fetch(`${API_URL}/pricing/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ product_id: productId }),
  });
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return r.json();
}

export async function analyzeAll() {
  const r = await fetch(`${API_URL}/pricing/analyze-all`, { method: "POST" });
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return r.json();
}

/** Streams agent pipeline stages over SSE */
export async function analyzeStream(productId, onEvent) {
  const r = await fetch(`${API_URL}/pricing/analyze-stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ product_id: productId }),
  });
  if (!r.ok) throw new Error(`HTTP ${r.status}`);

  const reader = r.body.getReader();
  const decoder = new TextDecoder();
  let buf = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    const lines = buf.split("\n");
    buf = lines.pop();
    for (const line of lines) {
      if (line.startsWith("data: ")) {
        try { onEvent(JSON.parse(line.slice(6))); } catch { /* ignore */ }
      }
    }
  }
}