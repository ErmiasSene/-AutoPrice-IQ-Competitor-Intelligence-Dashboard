# Paste walmart_scraper.py code here
"""Walmart product scraper."""
from typing import Optional
from .base_scraper import BaseScraper
import structlog

logger = structlog.get_logger()


class WalmartScraper(BaseScraper):
    """Scraper for Walmart product pages."""
    
    async def scrape_product(self, url: str) -> Optional[dict]:
        page = await self.new_page()
        
        try:
            await page.goto(url, wait_until='domcontentloaded', timeout=30000)
            await self.random_delay()
            
            # Walmart uses JSON-LD structured data
            data = await page.evaluate("""
                () => {
                    const scripts = document.querySelectorAll('script[type="application/ld+json"]');
                    for (const script of scripts) {
                        try {
                            const json = JSON.parse(script.textContent);
                            if (json['@type'] === 'Product') {
                                return {
                                    title: json.name,
                                    price: json.offers?.price || json.offers?.[0]?.price,
                                    currency: json.offers?.priceCurrency || 'USD',
                                    availability: json.offers?.availability?.includes('InStock') ? 'in_stock' : 'out_of_stock',
                                    rating: json.aggregateRating?.ratingValue,
                                    review_count: json.aggregateRating?.reviewCount,
                                    image_url: json.image,
                                    description: json.description,
                                };
                            }
                        } catch (e) {}
                    }
                    return null;
                }
            """)
            
            if not data or not data.get('price'):
                return None
            
            return {
                'competitor_id': 'walmart',
                'competitor_name': 'Walmart',
                'product_url': url,
                'product_name': data['title'],
                'price': float(data['price']),
                'currency': data['currency'],
                'availability': data['availability'],
                'rating': float(data['rating']) if data['rating'] else None,
                'review_count': int(data['review_count']) if data['review_count'] else None,
                'image_url': data['image_url'],
                'description': data['description'],
            }
            
        except Exception as e:
            logger.error("walmart_scrape_error", url=url, error=str(e))
            return None
        finally:
            await page.close()