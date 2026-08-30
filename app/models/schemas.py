"""Pydantic models for the entire system."""
from datetime import datetime
from typing import List, Optional, Dict, Any, Literal
from pydantic import BaseModel, Field

Urgency = Literal["critical", "high", "medium", "low"]
Category = Literal["billing", "technical", "account", "security", "feature_request", "praise", "other"]
Sentiment = Literal["positive", "negative", "neutral"]

URGENCY_PRIORITY = {"critical": 0, "high": 1, "medium": 2, "low": 3}


class ProductMatch(BaseModel):
    competitor_id: str
    competitor_name: str
    product_url: str
    product_name: str
    price: float
    currency: str = "USD"
    availability: Literal["in_stock", "out_of_stock", "limited"] = "in_stock"
    rating: Optional[float] = None
    review_count: Optional[int] = None
    scraped_at: datetime = Field(default_factory=datetime.utcnow)
    image_url: Optional[str] = None
    description: Optional[str] = None


class SentimentResult(BaseModel):
    product_id: str = ""
    overall_sentiment: str = "neutral"
    sentiment_score: float = 0.0
    key_themes: List[str] = []
    price_sensitivity: str = "medium"
    competitive_pressure: str = "medium"
    demand_trend: str = "stable"


class PricingRecommendation(BaseModel):
    product_id: str = ""
    current_price: float = 0
    recommended_price: float = 0
    price_change_percent: float = 0
    confidence_score: float = 0
    reasoning: str = ""
    factors: Dict[str, Any] = {}
    action: str = "maintain"
    urgency: str = "monitor"


class CompetitorProduct(BaseModel):
    id: str
    sku: str
    name: str
    description: str
    current_price: float
    cost_price: float
    category: str
    brand: str
    image_url: Optional[str] = None
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    target_margin: float = 0.30


class AgentState(BaseModel):
    task_id: str = ""
    product_id: str = ""
    product: Optional[CompetitorProduct] = None
    competitor_matches: List[ProductMatch] = []
    sentiment: Optional[SentimentResult] = None
    pricing_recommendation: Optional[PricingRecommendation] = None
    errors: List[str] = []
    metadata: Dict[str, Any] = {}