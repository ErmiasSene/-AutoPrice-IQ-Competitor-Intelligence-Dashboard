"""Pricing Agent — uses Groq to generate pricing recommendations."""
import os
import json
import time

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate

from app.models.schemas import AgentState, PricingRecommendation
import structlog

load_dotenv()
logger = structlog.get_logger()

PRICING_PROMPT = """You are a pricing strategist. Generate a pricing recommendation.

Our Product: {product_name}
Current Price: ${current_price} | Cost: ${cost_price} | Target Margin: {target_margin}%
Min Price: ${min_price} | Max Price: ${max_price}

Competitor Prices:
{competitor_prices}

Market Sentiment: {sentiment} | Price Sensitivity: {price_sensitivity}
Competitive Pressure: {competitive_pressure} | Demand: {demand_trend}

Rules: Never below cost. Respect min/max. Factor in competition and demand.

Return ONLY this JSON (no markdown):
{{
    "recommended_price": <float>,
    "price_change_percent": <float>,
    "confidence_score": <float 0-1>,
    "reasoning": "<2-3 sentences>",
    "factors": {{"competition": "<summary>", "demand": "<summary>", "margin": "<summary>"}},
    "action": "increase" or "decrease" or "maintain",
    "urgency": "immediate" or "within_24h" or "monitor"
}}"""


class PricingAgent:
    def __init__(self):
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError("GROQ_API_KEY not set in .env")
        self.llm = ChatGroq(
            model="llama-3.3-70b-versatile",
            temperature=0.1,
            api_key=api_key,
            max_tokens=800,
        )

    def _format_prices(self, matches: list) -> str:
        if not matches:
            return "No competitor pricing data."
        lines = [f"- {m.competitor_name}: ${m.price:.2f}" for m in matches]
        avg = sum(m.price for m in matches) / len(matches)
        lines.append(f"\nAverage: ${avg:.2f}")
        return "\n".join(lines)

    async def run(self, state: AgentState) -> AgentState:
        logger.info("pricing_agent_start", product_id=state.product_id)

        if not state.product:
            state.errors.append("No product data for pricing")
            return state

        try:
            prompt = ChatPromptTemplate.from_messages([("human", PRICING_PROMPT)])
            chain = prompt | self.llm

            s = state.sentiment
            t0 = time.time()
            resp = await chain.ainvoke({
                "product_name": state.product.name,
                "current_price": state.product.current_price,
                "cost_price": state.product.cost_price,
                "target_margin": state.product.target_margin * 100,
                "min_price": state.product.min_price or state.product.cost_price,
                "max_price": state.product.max_price or state.product.current_price * 2,
                "competitor_prices": self._format_prices(state.competitor_matches),
                "sentiment": s.overall_sentiment if s else "neutral",
                "price_sensitivity": s.price_sensitivity if s else "medium",
                "competitive_pressure": s.competitive_pressure if s else "medium",
                "demand_trend": s.demand_trend if s else "stable",
            })
            latency = time.time() - t0

            raw = resp.content.strip()
            if raw.startswith("```"):
                raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()

            data = json.loads(raw)
            state.pricing_recommendation = PricingRecommendation(
                product_id=state.product_id,
                current_price=state.product.current_price,
                **data,
            )
            state.metadata["pricing_latency_ms"] = round(latency * 1000, 1)

            logger.info("pricing_agent_complete",
                        action=state.pricing_recommendation.action,
                        recommended=state.pricing_recommendation.recommended_price)

        except Exception as e:
            logger.error("pricing_agent_error", error=str(e))
            state.errors.append(f"Pricing error: {e}")

        return state