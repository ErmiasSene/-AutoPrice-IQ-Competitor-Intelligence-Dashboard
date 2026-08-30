"""Sentiment Agent — uses Groq to analyze market conditions."""
import os
import json
import time
from typing import List

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate

from app.models.schemas import AgentState, SentimentResult
import structlog

load_dotenv()
logger = structlog.get_logger()

SENTIMENT_PROMPT = """You are a market research analyst. Analyze competitor data and return JSON.

Our Product: {product_name} | Category: {category} | Price: ${current_price}

Competitor Data:
{competitor_data}

Return ONLY this JSON (no markdown, no explanation):
{{
    "overall_sentiment": "positive" or "neutral" or "negative",
    "sentiment_score": <float -1.0 to 1.0>,
    "key_themes": ["theme1", "theme2"],
    "price_sensitivity": "low" or "medium" or "high",
    "competitive_pressure": "low" or "medium" or "high",
    "demand_trend": "increasing" or "stable" or "decreasing"
}}"""


class SentimentAgent:
    def __init__(self):
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError("GROQ_API_KEY not set in .env")
        self.llm = ChatGroq(
            model="llama-3.3-70b-versatile",
            temperature=0.2,
            api_key=api_key,
            max_tokens=500,
        )

    def _format_competitors(self, matches: List) -> str:
        if not matches:
            return "No competitor data available."
        lines = []
        for i, m in enumerate(matches, 1):
            lines.append(
                f"{i}. {m.competitor_name}: {m.product_name} — "
                f"${m.price:.2f} | Rating {m.rating or 'N/A'}/5 "
                f"({m.review_count or 0} reviews) | {m.availability}"
            )
        return "\n".join(lines)

    async def run(self, state: AgentState) -> AgentState:
        logger.info("sentiment_agent_start", product_id=state.product_id)

        if not state.product:
            state.errors.append("No product data for sentiment analysis")
            return state

        try:
            prompt = ChatPromptTemplate.from_messages([
                ("human", SENTIMENT_PROMPT)
            ])
            chain = prompt | self.llm

            t0 = time.time()
            resp = await chain.ainvoke({
                "product_name": state.product.name,
                "category": state.product.category,
                "current_price": state.product.current_price,
                "competitor_data": self._format_competitors(state.competitor_matches),
            })
            latency = time.time() - t0

            raw = resp.content.strip()
            # Strip markdown fences if present
            if raw.startswith("```"):
                raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()

            data = json.loads(raw)
            state.sentiment = SentimentResult(product_id=state.product_id, **data)
            state.metadata["sentiment_latency_ms"] = round(latency * 1000, 1)

            logger.info("sentiment_agent_complete",
                        sentiment=state.sentiment.overall_sentiment,
                        latency_ms=state.metadata["sentiment_latency_ms"])

        except Exception as e:
            logger.error("sentiment_agent_error", error=str(e))
            state.errors.append(f"Sentiment error: {e}")

        return state