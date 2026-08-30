"""Scraper Agent - finds and scrapes competitor products."""
import asyncio
from typing import List
from app.scraper.amazon_scraper import AmazonScraper
from app.scraper.walmart_scraper import WalmartScraper
from app.services.vector_store import ProductVectorStore
from app.models.schemas import AgentState, ProductMatch
import structlog

logger = structlog.get_logger()


class ScraperAgent:
    """Orchestrates competitor scraping."""
    
    def __init__(self, max_concurrent: int = 3):
        self.max_concurrent = max_concurrent
        self.vector_store = ProductVectorStore()
    
    async def find_competitor_urls(self, product_name: str, category: str) -> List[str]:
        """Use vector search to find competitor product URLs."""
        # In production, you'd have a database of competitor URLs
        # Here we simulate finding URLs based on product similarity
        
        # For demo, return hardcoded URLs (replace with your DB lookup)
        sample_urls = {
            'electronics': [
                'https://www.amazon.com/dp/B0EXAMPLE1',
                'https://www.walmart.com/ip/EXAMPLE2',
            ],
            'clothing': [
                'https://www.amazon.com/dp/B0EXAMPLE3',
            ]
        }
        
        return sample_urls.get(category.lower(), [])
    
    async def run(self, state: AgentState) -> AgentState:
        """Execute scraping workflow."""
        logger.info("scraper_agent_start", product_id=state.product_id)
        
        if not state.product:
            state.errors.append("No product data provided")
            return state
        
        try:
            # Find competitor URLs
            urls = await self.find_competitor_urls(
                state.product.name,
                state.product.category
            )
            
            if not urls:
                logger.warning("no_competitor_urls_found", product_id=state.product_id)
                return state
            
            # Scrape all competitors concurrently
            semaphore = asyncio.Semaphore(self.max_concurrent)
            
            async def scrape_with_limit(url: str):
                async with semaphore:
                    if 'amazon.com' in url:
                        async with AmazonScraper() as scraper:
                            return await scraper.scrape_with_retry(url)
                    elif 'walmart.com' in url:
                        async with WalmartScraper() as scraper:
                            return await scraper.scrape_with_retry(url)
                    return None
            
            tasks = [scrape_with_limit(url) for url in urls]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Process results
            for result in results:
                if isinstance(result, Exception):
                    logger.error("scrape_task_failed", error=str(result))
                    continue
                
                if result:
                    match = ProductMatch(**result)
                    state.competitor_matches.append(match)
            
            logger.info(
                "scraper_agent_complete",
                product_id=state.product_id,
                matches_found=len(state.competitor_matches)
            )
            
        except Exception as e:
            logger.error("scraper_agent_error", error=str(e))
            state.errors.append(f"Scraper error: {str(e)}")
        
        return state