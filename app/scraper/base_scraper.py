"""Base scraper with anti-detection and retry logic."""
import asyncio
import random
from abc import ABC, abstractmethod
from typing import List, Optional
from playwright.async_api import async_playwright, Page, Browser
from tenacity import retry, stop_after_attempt, wait_exponential
import structlog

logger = structlog.get_logger()


class BaseScraper(ABC):
    """Base class for all competitor scrapers."""
    
    def __init__(self, delay_seconds: float = 2.0):
        self.delay_seconds = delay_seconds
        self.browser: Optional[Browser] = None
    
    async def __aenter__(self):
        await self.start_browser()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close_browser()
    
    async def start_browser(self):
        """Start Playwright browser with stealth settings."""
        playwright = await async_playwright().start()
        self.browser = await playwright.chromium.launch(
            headless=True,
            args=[
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-blink-features=AutomationControlled',
            ]
        )
    
    async def close_browser(self):
        if self.browser:
            await self.browser.close()
    
    async def new_page(self) -> Page:
        """Create a new page with stealth headers."""
        context = await self.browser.new_context(
            user_agent=self._get_random_user_agent(),
            viewport={'width': 1920, 'height': 1080},
            locale='en-US',
            timezone_id='America/New_York',
        )
        
        page = await context.new_page()
        
        # Remove webdriver property
        await page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
            Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
        """)
        
        return page
    
    def _get_random_user_agent(self) -> str:
        """Return a random realistic user agent."""
        user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
        ]
        return random.choice(user_agents)
    
    async def random_delay(self):
        """Add human-like delay between requests."""
        delay = self.delay_seconds + random.uniform(0.5, 2.0)
        await asyncio.sleep(delay)
    
    @abstractmethod
    async def scrape_product(self, url: str) -> Optional[dict]:
        """Scrape a single product page."""
        pass
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True
    )
    async def scrape_with_retry(self, url: str) -> Optional[dict]:
        """Scrape with automatic retry on failure."""
        try:
            result = await self.scrape_product(url)
            if result:
                logger.info("scrape_success", url=url)
            return result
        except Exception as e:
            logger.error("scrape_failed", url=url, error=str(e))
            raise