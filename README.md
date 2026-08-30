# ⚡ AutoPrice-IQ

### Autonomous Competitor Intelligence & Dynamic Pricing Agent

**AutoPrice-IQ** is a production-style autonomous agent system that continuously monitors competitor pricing, evaluates market sentiment, and generates AI-powered pricing recommendations — in **~2–3 seconds per product**, thanks to Groq's inference speed.

Built as a **stateful multi-agent workflow** (not a chatbot wrapper): each stage — competitor scan → sentiment analysis → pricing decision — is orchestrated with **LangGraph**, streams live over **SSE**, and renders in a real-time **React dashboard**.

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11-blue.svg" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-0.115-green.svg" alt="FastAPI">
  <img src="https://img.shields.io/badge/LangGraph-orchestration-orange.svg" alt="LangGraph">
  <img src="https://img.shields.io/badge/Groq-Llama--3.3--70B-red.svg" alt="Groq">
  <img src="https://img.shields.io/badge/React-18-61dafb.svg" alt="React">
  <img src="https://img.shields.io/badge/license-MIT-lightgrey.svg" alt="License">
</p>

---

## 🎥 Demo

> *Click a product → watch the agent pipeline execute live (Scan → Sentiment → Pricing) → inspect the AI's reasoning, confidence & urgency → drag the What-If simulator → export the report.*

*(Add a `demo.gif` or video link here — record your dashboard running!)*

---

## 🏗️ Architecture

```
┌──────────────────────────  React Dashboard (:5173)  ──────────────────────────┐
│  KPI Command Center · Live Pipeline View · Competitor Charts · What-If Sim   │
└───────────────────────────────▲──────────────────────────────────────────────┘
                                │  SSE (text/event-stream) + REST
┌───────────────────────────────┴──────────────────────────────────────────────┐
│                        FastAPI Backend (:8000)                               │
│                                                                              │
│   ┌────────────────────────  LangGraph Orchestrator  ────────────────────┐   │
│   │                                                                      │   │
│   │  [1] Scraper Agent ──▶ [2] Sentiment Agent ──▶ [3] Pricing Agent     │   │
│   │      Playwright            Groq (Llama 3.3)      Groq (Llama 3.3)    │   │
│   │      stealth scrape        market dynamics       strategy + JSON     │   │
│   └──────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│   Vector Store: Pinecone (prod) ⇄ Chroma + HuggingFace (local fallback)    │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## ✨ Features

### 🤖 Autonomous Agent Pipeline
- **Scraper Agent** — Playwright-based competitor scraping with stealth headers, human-like delays, and exponential-backoff retries (`tenacity`)
- **Sentiment Agent** — Groq Llama-3.3 70B evaluates market sentiment, price sensitivity, competitive pressure & demand trend
- **Pricing Agent** — generates a schema-validated pricing decision: recommended price, confidence score, action, urgency & human-readable reasoning
- **LangGraph orchestration** — stateful workflow with per-stage error isolation and graceful short-circuiting

### 📡 Real-Time Streaming
- `POST /pricing/analyze-stream` — **Server-Sent Events** stream each agent stage to the frontend as it happens

### 🖥️ React Dashboard
- Live pipeline visualization with animated stage states
- KPI command center (confidence, actions, latency)
- Competitor price positioning charts (Recharts)
- **What-If Price Simulator** — margin & competitiveness recompute live
- One-click JSON report export

### 🛡️ Production-Grade Engineering
- **Structured output** — Pydantic-validated JSON from the LLM (no free-text parsing)
- **Automatic fallback** — Pinecone + OpenAI embeddings in prod; Chroma + local HuggingFace embeddings in dev (zero external accounts needed)
- Retry logic, structured logging (`structlog`), Docker + docker-compose deployment

---

## 🧰 Tech Stack

| Layer                | Technology                                    |
| -------------------- | --------------------------------------------- |
| Orchestration        | LangGraph                                     |
| LLM Reasoning        | Groq API (Llama 3.3 70B)                      |
| Web Scraping         | Playwright (stealth) + BeautifulSoup          |
| Embeddings           | HuggingFace `all-MiniLM-L6-v2` / OpenAI       |
| Vector DB            | Chroma (local) / Pinecone (production)        |
| Backend              | FastAPI + SSE                                 |
| Frontend             | React 18 + Recharts                           |
| Resilience           | tenacity (retries), structlog (logging)       |
| Deployment           | Docker, docker-compose, Gunicorn/Uvicorn      |

---

## 📁 Project Structure

```
autoprice-iq/
├── app/
│   ├── main.py                  # FastAPI app, REST + SSE endpoints, demo catalog
│   ├── agents/
│   │   ├── orchestrator.py      # LangGraph state machine
│   │   ├── scraper_agent.py     # competitor discovery + scraping
│   │   ├── sentiment_agent.py   # Groq market sentiment analysis
│   │   └── pricing_agent.py     # Groq pricing strategy engine
│   ├── scraper/
│   │   ├── base_scraper.py      # stealth Playwright base class
│   │   ├── amazon_scraper.py
│   │   └── walmart_scraper.py
│   ├── models/
│   │   └── schemas.py           # Pydantic schemas (structured output)
│   ├── services/
│   │   ├── vector_store.py      # Pinecone ⇄ Chroma auto-fallback
│   │   └── scheduler.py         # APScheduler periodic monitoring
│   └── utils/
├── frontend/                    # React dashboard (Vite)
│   └── src/
│       ├── App.jsx
│       ├── api.js               # REST + SSE client
│       └── components/          # KpiCards · ProductTable · Pipeline · AnalysisDetail
├── tests/
│   └── test_pricing_workflow.py
├── .env.example
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites
- Python 3.11+
- Node 18+
- A free [Groq API key](https://console.groq.com/keys)

### 1️⃣ Backend

```bash
git clone https://github.com/<your-username>/autoprice-iq.git
cd autoprice-iq

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
playwright install chromium

cp .env.example .env            # add your GROQ_API_KEY
uvicorn app.main:app --reload --port 8000
```

API docs → **http://127.0.0.1:8000/docs**

### 2️⃣ Frontend

```bash
cd frontend
npm install
npm run dev                     # http://localhost:5173
```

### 3️⃣ Quick API test

```bash
curl -X POST http://127.0.0.1:8000/pricing/analyze \
  -H "Content-Type: application/json" \
  -d '{"product_id": "prod-001"}'
```

---

## 🔑 Environment Variables

| Variable               | Required | Purpose                                   |
| ---------------------- | -------- | ----------------------------------------- |
| `GROQ_API_KEY`         | ✅       | LLM reasoning (Llama 3.3 70B)             |
| `PINECONE_API_KEY`     | ⬜       | Production vector DB (falls back to Chroma) |
| `OPENAI_API_KEY`       | ⬜       | OpenAI embeddings (falls back to HuggingFace) |
| `REDIS_URL`            | ⬜       | Celery task queue (production)            |

> 💡 **No Pinecone/OpenAI keys?** The system automatically runs 100% locally with Chroma + HuggingFace embeddings.

---

## 📡 API Reference

| Method | Endpoint                  | Description                              |
| ------ | ------------------------- | ---------------------------------------- |
| GET    | `/health`                 | Liveness + configuration check           |
| GET    | `/products`               | List monitored products                  |
| GET    | `/products/{id}`          | Product + competitor snapshot            |
| POST   | `/pricing/analyze`        | Full agent pipeline for one product      |
| POST   | `/pricing/analyze-all`    | Batch analysis of the whole portfolio    |
| POST   | `/pricing/analyze-stream` | **SSE** — live per-stage agent streaming |

### Sample response

```json
{
  "success": true,
  "product": { "id": "prod-001", "name": "Wireless Noise-Cancelling Headphones", "current_price": 249.99 },
  "competitors": [
    { "competitor_name": "Amazon", "price": 278.00, "rating": 4.7 },
    { "competitor_name": "Walmart", "price": 199.99, "rating": 4.3 }
  ],
  "sentiment": {
    "overall_sentiment": "positive",
    "price_sensitivity": "high",
    "competitive_pressure": "high",
    "demand_trend": "increasing"
  },
  "recommendation": {
    "recommended_price": 259.99,
    "price_change_percent": 4.0,
    "confidence_score": 0.82,
    "action": "increase",
    "urgency": "within_24h",
    "reasoning": "Competitor average is $269 while our price sits at $249.99; demand is increasing and sentiment positive, so a moderate increase preserves competitiveness while recovering margin."
  },
  "processing_time_seconds": 2.34
}
```

---

## 🧠 Design Decisions

1. **Structured output or nothing** — every LLM call returns Pydantic-validated JSON; a bad parse can never silently corrupt a pricing decision.
2. **Orchestration > prompting** — LangGraph gives a stateful pipeline where each stage can fail, retry, or short-circuit independently.
3. **Speed is a feature** — Groq's ~500 tok/s inference makes *real-time* triage possible instead of overnight batch jobs.
4. **Observability by default** — SSE streaming + structured logs mean you can *watch the agent think*, which is the only way to debug autonomous systems.
5. **Design the fallback first** — Pinecone→Chroma and OpenAI→HuggingFace fallbacks let the system degrade gracefully instead of dying.

---

## 🐳 Docker Deployment

```bash
docker-compose up --build -d
```

---

## 🗺️ Roadmap

- [ ] Shopify / WooCommerce price-sync webhooks
- [ ] PostgreSQL price-history + audit log
- [ ] A/B pricing strategy experiments
- [ ] Prometheus + Grafana observability
- [ ] Multi-region competitor monitoring

---

## 🧪 Testing

```bash
pytest tests/ -v
```

---

## 📜 License

MIT — free to use, modify, and learn from.

---

## 👤 Author

**[Your Name]** — AI / Backend Engineer
Building autonomous multi-agent systems with LangGraph, Groq & FastAPI.

- 💼 LinkedIn: https://www.linkedin.com/in/ermias-sene-68745a92/
- 🐙 GitHub: https://github.com/ErmiasSene
- ✉️ Email: hanaermias@gmail.com

---

> ⭐ If you found this project interesting, a star helps a lot!
