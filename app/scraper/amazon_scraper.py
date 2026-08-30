# Paste amazon_scraper.py code here
"""Amazon product scraper."""
from typing import Optional
from playwright.async_api import TimeoutError as PlaywrightTimeout
from .base_scraper import BaseScraper
from app.models.schemas import ProductMatch
import structlog

logger = structlog.get_logger()


class AmazonScraper(BaseScraper):
    """Scraper for Amazon product pages."""
    
    async def scrape_product(self, url: str) -> Optional[dict]:
        """Scrape Amazon product details."""
        page = await self.new_page()
        
        try:
            await page.goto(url, wait_until='domcontentloaded', timeout=30000)
            await self.random_delay()
            
            # Wait for price element
            try:
                await page.wait_for_selector('.a-price-whole', timeout=5000)
            except PlaywrightTimeout:
                logger.warning("price_element_not_found", url=url)
            
            # Extract product data
            data = await page.evaluate("""
                () => {
                    const getText = (selector) => {
                        const el = document.querySelector(selector);
                        return el ? el.textContent.trim() : null;
                    };
                    
                    const getPrice = () => {
                        const whole = document.querySelector('.a-price-whole');
                        const fraction = document.querySelector('.a-price-fraction');
                        if (!whole) return null;
                        const priceStr = whole.textContent.replace(/[,.]/g, '') + 
                                        (fraction ? '.' + fraction.textContent : '.00');
                        return parseFloat(priceStr);
                    };
                    
                    const getRating = () => {
                        const ratingEl = document.querySelector('.a-icon-star');
                        if (!ratingEl) return null;
                        const text = ratingEl.textContent;
                        const match = text.match(/([\\d.]+)/);
                        return match ? parseFloat(match[1]) : null;
                    };
                    
                    const getReviewCount = () => {
                        const el = document.querySelector('#acrCustomerReviewText');
                        if (!el) return null;
                        const text = el.textContent.replace(/[^0-9]/g, '');
                        return parseInt(text) || null;
                    };
                    
                    const getAvailability = () => {
                        const el = document.querySelector('#availability');
                        if (!el) return 'unknown';
                        const text = el.textContent.toLowerCase();
                        if (text.includes('in stock')) return 'in_stock';
                        if (text.includes('out of stock')) return 'out_of_stock';
                        if (text.includes('only') && text.includes('left')) return 'limited';
                        return 'unknown';
                    };
                    
                    return {
                        title: getText('#productTitle'),
                        price: getPrice(),
                        rating: getRating(),
                        review_count: getReviewCount(),
                        availability: getAvailability(),
                        image_url: document.querySelector('#landingImage')?.src || null,
                        description: getText('#productDescription') || getText('#feature-bullets'),
                    };
                }
            """)
            
            if not data or not data.get('price'):
                logger.warning("incomplete_data", url=url, data=data)
                return None
            
            return {
                'competitor_id': 'amazon',
                'competitor_name': 'Amazon',
                'product_url': url,
                'product_name': data['title'],
                'price': data['price'],
                'currency': 'USD',
                'availability': data['availability'],
                'rating': data['rating'],
                'review_count': data['review_count'],
                'image_url': data['image_url'],
                'description': data['description'],
            }
            
        except Exception as e:
            logger.error("amazon_scrape_error", url=url, error=str(e))
            return None
        finally:
            await page.close()