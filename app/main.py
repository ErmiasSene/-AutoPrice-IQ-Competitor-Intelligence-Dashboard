"""AutoPrice-IQ — FastAPI backend with demo mode for local testing."""
import os
import time
import uuid
from datetime import datetime
from typing import List, Optional

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import structlog
import asyncio
import json
from fastapi.responses import StreamingResponse

from app.models.schemas import (
    CompetitorProduct, ProductMatch, PricingRecommendation,
    SentimentResult, AgentState,
)
from app.agents.sentiment_agent import SentimentAgent
from app.agents.pricing_agent import PricingAgent

structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.format_exc_info,
        structlog.dev.ConsoleRenderer(),
    ],
    logger_factory=structlog.PrintLoggerFactory(),
)
logger = structlog.get_logger()

app = FastAPI(
    title="AutoPrice-IQ",
    description="Autonomous Competitor Intelligence & Dynamic Pricing",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Lazy-load agents (only when first request hits) ──
_sentiment_agent = None
_pricing_agent = None

def get_sentiment_agent():
    global _sentiment_agent
    if _sentiment_agent is None:
        _sentiment_agent = SentimentAgent()
    return _sentiment_agent

def get_pricing_agent():
    global _pricing_agent
    if _pricing_agent is None:
        _pricing_agent = PricingAgent()
    return _pricing_agent


# ── Demo product catalog (simulates your database) ──
DEMO_PRODUCTS = {
    "prod-001": CompetitorProduct(
        id="prod-001", sku="WH-1000", name="Wireless Noise-Cancelling Headphones",
        description="Premium over-ear headphones with ANC, 30hr battery",
        current_price=249.99, cost_price=85.00, category="electronics",
        brand="AudioTech", min_price=149.99, max_price=349.99, target_margin=0.40,
    ),
    "prod-002": CompetitorProduct(
        id="prod-002", sku="SS-500", name="Smart Fitness Watch",
        description="GPS, heart rate, sleep tracking, 7-day battery",
        current_price=199.99, cost_price=55.00, category="electronics",
        brand="FitGear", min_price=129.99, max_price=279.99, target_margin=0.45,
    ),
    "prod-003": CompetitorProduct(
        id="prod-003", sku="CB-200", name="Organic Coffee Beans 1kg",
        description="Single-origin Ethiopian Yirgacheffe, medium roast",
        current_price=24.99, cost_price=8.50, category="food",
        brand="BeanCraft", min_price=18.99, max_price=34.99, target_margin=0.50,
    ),
}

# ── Simulated competitor data (replaces real scraping for local dev) ──
DEMO_COMPETITORS = {
    "prod-001": [
        ProductMatch(competitor_id="amazon", competitor_name="Amazon",
                     product_url="https://amazon.com/dp/B0EXAMPLE", product_name="Sony WH-1000XM5",
                     price=278.00, rating=4.7, review_count=45230, availability="in_stock"),
        ProductMatch(competitor_id="bestbuy", competitor_name="Best Buy",
                     product_url="https://bestbuy.com/example", product_name="Bose QC Ultra",
                     price=329.00, rating=4.5, review_count=12450, availability="in_stock"),
        ProductMatch(competitor_id="walmart", competitor_name="Walmart",
                     product_url="https://walmart.com/example", product_name="JBL Tour One M2",
                     price=199.99, rating=4.3, review_count=3200, availability="in_stock"),
    ],
    "prod-002": [
        ProductMatch(competitor_id="amazon", competitor_name="Amazon",
                     product_url="https://amazon.com/dp/B0WATCH", product_name="Garmin Venu 3",
                     price=449.99, rating=4.6, review_count=8900, availability="in_stock"),
        ProductMatch(competitor_id="bestbuy", competitor_name="Best Buy",
                     product_url="https://bestbuy.com/watch", product_name="Samsung Galaxy Watch 6",
                     price=279.99, rating=4.4, review_count=15600, availability="in_stock"),
        ProductMatch(competitor_id="target", competitor_name="Target",
                     product_url="https://target.com/watch", product_name="Fitbit Sense 2",
                     price=179.99, rating=4.1, review_count=6700, availability="limited"),
    ],
    "prod-003": [
        ProductMatch(competitor_id="amazon", competitor_name="Amazon",
                     product_url="https://amazon.com/dp/B0COFFEE", product_name="Lavazza Super Crema",
                     price=18.99, rating=4.5, review_count=67800, availability="in_stock"),
        ProductMatch(competitor_id="walmart", competitor_name="Walmart",
                     product_url="https://walmart.com/coffee", product_name="Starbucks Espresso Roast",
                     price=22.49, rating=4.3, review_count=23400, availability="in_stock"),
    ],
}


# ── Request / Response ──
class PricingRequest(BaseModel):
    product_id: str

class PricingResponse(BaseModel):
    success: bool
    product: Optional[CompetitorProduct] = None
    competitors: List[ProductMatch] = []
    sentiment: Optional[SentimentResult] = None
    recommendation: Optional[PricingRecommendation] = None
    errors: List[str] = []
    task_id: str = ""
    processing_time_seconds: float = 0

class ProductListItem(BaseModel):
    id: str
    name: str
    sku: str
    current_price: float
    category: str


# ── Endpoints ──

@app.get("/health")
def health():
    groq_key = os.getenv("GROQ_API_KEY", "")
    return {
        "status": "ok",
        "groq_configured": bool(groq_key and groq_key.startswith("gsk_")),
        "demo_products": len(DEMO_PRODUCTS),
        "timestamp": datetime.utcnow().isoformat(),
    }


@app.get("/products", response_model=List[ProductListItem])
def list_products():
    """List all products in the demo catalog."""
    return [
        ProductListItem(id=p.id, name=p.name, sku=p.sku,
                        current_price=p.current_price, category=p.category)
        for p in DEMO_PRODUCTS.values()
    ]


@app.get("/products/{product_id}")
def get_product(product_id: str):
    """Get details for a specific product."""
    product = DEMO_PRODUCTS.get(product_id)
    if not product:
        raise HTTPException(404, f"Product {product_id} not found. Try: {list(DEMO_PRODUCTS.keys())}")
    competitors = DEMO_COMPETITORS.get(product_id, [])
    return {
        "product": product,
        "competitors": competitors,
        "competitor_count": len(competitors),
    }


@app.post("/pricing/analyze", response_model=PricingResponse)
async def analyze_pricing(req: PricingRequest):
    """Run the full AI pricing pipeline: scrape → sentiment → pricing."""
    t0 = time.time()
    task_id = str(uuid.uuid4())[:8]

    # 1. Look up product
    product = DEMO_PRODUCTS.get(req.product_id)
    if not product:
        raise HTTPException(
            404,
            f"Product '{req.product_id}' not found. "
            f"Available: {list(DEMO_PRODUCTS.keys())}"
        )

    # 2. Get competitor data (demo mode = instant)
    competitors = DEMO_COMPETITORS.get(req.product_id, [])
    logger.info("competitors_loaded", product_id=req.product_id, count=len(competitors))

    # 3. Build agent state
    state = AgentState(
        task_id=task_id,
        product_id=req.product_id,
        product=product,
        competitor_matches=competitors,
    )

    # 4. Run Sentiment Agent (Groq)
    try:
        sentiment_agent = get_sentiment_agent()
        state = await sentiment_agent.run(state)
    except Exception as e:
        state.errors.append(f"Sentiment agent: {e}")
        logger.error("sentiment_failed", error=str(e))

    # 5. Run Pricing Agent (Groq)
    try:
        pricing_agent = get_pricing_agent()
        state = await pricing_agent.run(state)
    except Exception as e:
        state.errors.append(f"Pricing agent: {e}")
        logger.error("pricing_failed", error=str(e))

    elapsed = time.time() - t0

    return PricingResponse(
        success=len(state.errors) == 0,
        product=product,
        competitors=competitors,
        sentiment=state.sentiment,
        recommendation=state.pricing_recommendation,
        errors=state.errors,
        task_id=task_id,
        processing_time_seconds=round(elapsed, 2),
    )


@app.post("/pricing/analyze-all")
async def analyze_all():
    """Run pricing analysis on ALL demo products at once."""
    results = []
    for pid in DEMO_PRODUCTS:
        req = PricingRequest(product_id=pid)
        result = await analyze_pricing(req)
        results.append(result)
    return {
        "total_products": len(results),
        "successful": sum(1 for r in results if r.success),
        "failed": sum(1 for r in results if not r.success),
        "results": results,
    }