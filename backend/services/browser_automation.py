"""
Universal Browser Automation Engine for FinVoice
Handles headless browser operations for all commerce platforms
"""

import os
import json
import logging
import asyncio
import time
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

@dataclass
class SearchResult:
    title: str
    price: str
    rating: float
    delivery_time: str
    image_url: str
    restaurant_id: str
    platform: str
    deep_link: str
    metadata: Dict[str, Any]

@dataclass
class OrderDetails:
    order_id: str
    platform: str
    total_amount: float
    items: List[Dict[str, Any]]
    delivery_address: Dict[str, Any]
    payment_url: str
    estimated_delivery: str

class BrowserPool:
    """Pool of browser instances for concurrent operations"""
    
    def __init__(self, pool_size: int = 3):
        self.pool_size = pool_size
        self.browsers = []
        self.available = []
        self.in_use = []
        self._lock = asyncio.Lock()
        self._initialize_pool()
    
    def _create_browser(self) -> webdriver.Chrome:
        """Create a new browser instance"""
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--disable-extensions')
        chrome_options.add_argument('--disable-logging')
        chrome_options.add_argument('--disable-web-security')
        chrome_options.add_argument('--allow-running-insecure-content')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        # Performance optimizations
        prefs = {
            "profile.default_content_setting_values": {
                "images": 2,  # Block images
                "plugins": 2,
                "popups": 2,
                "geolocation": 2,
                "notifications": 2,
                "media_stream": 2,
            }
        }
        chrome_options.add_experimental_option("prefs", prefs)
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        try:
            service = Service(ChromeDriverManager().install())
            browser = webdriver.Chrome(service=service, options=chrome_options)
            browser.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            browser.set_page_load_timeout(30)
            browser.implicitly_wait(10)
            return browser
        except Exception as e:
            logger.error(f"Failed to create browser instance: {e}")
            raise
    
    def _initialize_pool(self):
        """Initialize browser pool"""
        for _ in range(self.pool_size):
            try:
                browser = self._create_browser()
                self.browsers.append(browser)
                self.available.append(browser)
                logger.info("Browser instance added to pool")
            except Exception as e:
                logger.error(f"Failed to initialize browser pool: {e}")
    
    async def get_browser(self) -> webdriver.Chrome:
        """Get an available browser from the pool"""
        async with self._lock:
            if not self.available:
                # Wait for a browser to become available or create new one
                if len(self.browsers) < self.pool_size * 2:  # Allow scaling up
                    try:
                        browser = self._create_browser()
                        self.browsers.append(browser)
                        self.available.append(browser)
                    except Exception as e:
                        logger.error(f"Failed to create new browser: {e}")
                        # Wait for existing browser
                        await asyncio.sleep(1)
                        return await self.get_browser()
            
            if self.available:
                browser = self.available.pop(0)
                self.in_use.append(browser)
                return browser
            else:
                raise Exception("No browsers available")
    
    async def return_browser(self, browser: webdriver.Chrome):
        """Return browser to pool"""
        async with self._lock:
            if browser in self.in_use:
                self.in_use.remove(browser)
                self.available.append(browser)
                # Clear browser state
                try:
                    browser.delete_all_cookies()
                    browser.get("about:blank")
                except:
                    pass
    
    def cleanup(self):
        """Cleanup all browsers"""
        for browser in self.browsers:
            try:
                browser.quit()
            except:
                pass

class PlatformAutomator:
    """Base class for platform-specific automation"""
    
    def __init__(self, browser_pool: BrowserPool):
        self.browser_pool = browser_pool
    
    async def search(self, query: str, location: str = None, **kwargs) -> List[SearchResult]:
        """Search for items on the platform"""
        raise NotImplementedError
    
    async def add_to_cart(self, browser: webdriver.Chrome, item_id: str, quantity: int = 1) -> bool:
        """Add item to cart"""
        raise NotImplementedError
    
    async def get_cart_total(self, browser: webdriver.Chrome) -> float:
        """Get total cart amount"""
        raise NotImplementedError
    
    async def proceed_to_checkout(self, browser: webdriver.Chrome, address: Dict[str, Any]) -> str:
        """Proceed to checkout and return payment URL"""
        raise NotImplementedError

class ZomatoAutomator(PlatformAutomator):
    """Zomato platform automation"""
    
    BASE_URL = "https://www.zomato.com"
    
    async def search(self, query: str, location: str = "Bangalore", **kwargs) -> List[SearchResult]:
        """Search for restaurants on Zomato"""
        browser = await self.browser_pool.get_browser()
        try:
            # Navigate to Zomato
            browser.get(f"{self.BASE_URL}/{location.lower()}")
            await asyncio.sleep(2)
            
            # Search for query
            search_box = WebDriverWait(browser, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "input[placeholder*='Search']"))
            )
            search_box.clear()
            search_box.send_keys(query)
            search_box.submit()
            
            await asyncio.sleep(3)
            
            # Extract results
            results = []
            restaurant_cards = browser.find_elements(By.CSS_SELECTOR, "[data-testid='search-result-card']")
            
            for card in restaurant_cards[:10]:  # Limit to top 10
                try:
                    title = card.find_element(By.CSS_SELECTOR, "h4").text
                    price_elem = card.find_element(By.CSS_SELECTOR, "[data-testid='price-for-two']")
                    price = price_elem.text if price_elem else "₹300 for two"
                    
                    rating_elem = card.find_element(By.CSS_SELECTOR, "[data-testid='rating']")
                    rating = float(rating_elem.text) if rating_elem and rating_elem.text else 4.0
                    
                    delivery_elem = card.find_element(By.CSS_SELECTOR, "[data-testid='delivery-time']")
                    delivery_time = delivery_elem.text if delivery_elem else "30-40 mins"
                    
                    image_elem = card.find_element(By.CSS_SELECTOR, "img")
                    image_url = image_elem.get_attribute("src") if image_elem else ""
                    
                    # Generate deep link for payment
                    restaurant_link = card.find_element(By.TAG_NAME, "a").get_attribute("href")
                    
                    results.append(SearchResult(
                        title=title,
                        price=price,
                        rating=rating,
                        delivery_time=delivery_time,
                        image_url=image_url,
                        restaurant_id=restaurant_link.split("/")[-1] if restaurant_link else "",
                        platform="zomato",
                        deep_link=restaurant_link,
                        metadata={"cuisine": query, "location": location}
                    ))
                    
                except Exception as e:
                    logger.error(f"Error parsing Zomato result: {e}")
                    continue
            
            return results
            
        except Exception as e:
            logger.error(f"Zomato search failed: {e}")
            return []
        finally:
            await self.browser_pool.return_browser(browser)
    
    async def add_to_cart(self, browser: webdriver.Chrome, restaurant_url: str, items: List[str]) -> bool:
        """Add items to cart on Zomato"""
        try:
            browser.get(restaurant_url)
            await asyncio.sleep(3)
            
            # Add items to cart
            for item_name in items:
                # Search for item
                item_cards = browser.find_elements(By.CSS_SELECTOR, "[data-testid='menu-item']")
                for card in item_cards:
                    if item_name.lower() in card.text.lower():
                        add_button = card.find_element(By.CSS_SELECTOR, "button[data-testid='add-item']")
                        browser.execute_script("arguments[0].click();", add_button)
                        await asyncio.sleep(1)
                        break
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to add items to cart: {e}")
            return False

class SwiggyAutomator(PlatformAutomator):
    """Swiggy platform automation"""
    
    BASE_URL = "https://www.swiggy.com"
    
    async def search(self, query: str, location: str = "Bangalore", **kwargs) -> List[SearchResult]:
        """Search for restaurants on Swiggy"""
        browser = await self.browser_pool.get_browser()
        try:
            # Navigate to Swiggy
            browser.get(f"{self.BASE_URL}/")
            await asyncio.sleep(2)
            
            # Handle location popup if present
            try:
                location_input = WebDriverWait(browser, 5).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "input[placeholder*='location']"))
                )
                location_input.clear()
                location_input.send_keys(location)
                await asyncio.sleep(2)
                
                # Select first suggestion
                suggestions = browser.find_elements(By.CSS_SELECTOR, "[data-testid='location-suggestion']")
                if suggestions:
                    suggestions[0].click()
                    await asyncio.sleep(2)
            except TimeoutException:
                pass  # Location might already be set
            
            # Search for query
            search_box = WebDriverWait(browser, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "input[placeholder*='Search']"))
            )
            search_box.clear()
            search_box.send_keys(query)
            search_box.submit()
            
            await asyncio.sleep(3)
            
            # Extract results
            results = []
            restaurant_cards = browser.find_elements(By.CSS_SELECTOR, "[data-testid='restaurant-card']")
            
            for card in restaurant_cards[:10]:
                try:
                    title = card.find_element(By.CSS_SELECTOR, "h3").text
                    price_elem = card.find_element(By.CSS_SELECTOR, ".cost-for-two")
                    price = price_elem.text if price_elem else "₹300 for two"
                    
                    rating_elem = card.find_element(By.CSS_SELECTOR, ".rating")
                    rating = float(rating_elem.text.split()[0]) if rating_elem else 4.0
                    
                    delivery_elem = card.find_element(By.CSS_SELECTOR, ".delivery-time")
                    delivery_time = delivery_elem.text if delivery_elem else "30-40 mins"
                    
                    image_elem = card.find_element(By.CSS_SELECTOR, "img")
                    image_url = image_elem.get_attribute("src") if image_elem else ""
                    
                    restaurant_link = card.get_attribute("href") or browser.current_url
                    
                    results.append(SearchResult(
                        title=title,
                        price=price,
                        rating=rating,
                        delivery_time=delivery_time,
                        image_url=image_url,
                        restaurant_id=restaurant_link.split("/")[-1] if restaurant_link else "",
                        platform="swiggy",
                        deep_link=restaurant_link,
                        metadata={"cuisine": query, "location": location}
                    ))
                    
                except Exception as e:
                    logger.error(f"Error parsing Swiggy result: {e}")
                    continue
            
            return results
            
        except Exception as e:
            logger.error(f"Swiggy search failed: {e}")
            return []
        finally:
            await self.browser_pool.return_browser(browser)

class UniversalCommerceEngine:
    """Main engine that orchestrates all platform automators"""
    
    def __init__(self, pool_size: int = 3):
        self.browser_pool = BrowserPool(pool_size)
        self.automators = {
            'zomato': ZomatoAutomator(self.browser_pool),
            'swiggy': SwiggyAutomator(self.browser_pool),
            # Add more platforms as needed
        }
        self.cache = {}  # Simple in-memory cache
        self.executor = ThreadPoolExecutor(max_workers=5)
    
    async def search_food(self, query: str, location: str = "Bangalore", 
                         preferred_apps: List[str] = None) -> Dict[str, List[SearchResult]]:
        """Search for food across multiple platforms"""
        if preferred_apps is None:
            preferred_apps = ['zomato', 'swiggy']
        
        # Check cache first
        cache_key = f"food:{query}:{location}:{':'.join(preferred_apps)}"
        if cache_key in self.cache:
            cached_result = self.cache[cache_key]
            if time.time() - cached_result['timestamp'] < 300:  # 5 minutes cache
                return cached_result['data']
        
        # Search across platforms concurrently
        tasks = []
        for platform in preferred_apps:
            if platform in self.automators:
                tasks.append(self._search_platform(platform, query, location, "food"))
        
        if not tasks:
            return {}
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Organize results by platform
        platform_results = {}
        for i, result in enumerate(results):
            platform = preferred_apps[i]
            if isinstance(result, Exception):
                logger.error(f"Platform {platform} search failed: {result}")
                platform_results[platform] = []
            else:
                platform_results[platform] = result or []
        
        # Cache results
        self.cache[cache_key] = {
            'data': platform_results,
            'timestamp': time.time()
        }
        
        return platform_results
    
    async def _search_platform(self, platform: str, query: str, location: str, service_type: str) -> List[SearchResult]:
        """Search a specific platform"""
        try:
            if platform in self.automators:
                return await self.automators[platform].search(query, location)
            else:
                logger.warning(f"Platform {platform} not supported")
                return []
        except Exception as e:
            logger.error(f"Platform {platform} search error: {e}")
            return []
    
    async def create_order(self, platform: str, restaurant_id: str, items: List[str], 
                          delivery_address: Dict[str, Any]) -> Optional[OrderDetails]:
        """Create an order on specified platform"""
        try:
            browser = await self.browser_pool.get_browser()
            
            # Navigate to restaurant
            if platform == 'zomato':
                restaurant_url = f"https://www.zomato.com/restaurant/{restaurant_id}"
            elif platform == 'swiggy':
                restaurant_url = f"https://www.swiggy.com/restaurants/{restaurant_id}"
            else:
                raise ValueError(f"Unsupported platform: {platform}")
            
            # Add items to cart
            automator = self.automators[platform]
            success = await automator.add_to_cart(browser, restaurant_url, items)
            
            if not success:
                return None
            
            # Get cart total
            total_amount = await automator.get_cart_total(browser)
            
            # Proceed to checkout
            payment_url = await automator.proceed_to_checkout(browser, delivery_address)
            
            await self.browser_pool.return_browser(browser)
            
            return OrderDetails(
                order_id=f"{platform}_{int(time.time())}",
                platform=platform,
                total_amount=total_amount,
                items=[{"name": item} for item in items],
                delivery_address=delivery_address,
                payment_url=payment_url,
                estimated_delivery="30-45 minutes"
            )
            
        except Exception as e:
            logger.error(f"Order creation failed: {e}")
            return None
    
    async def track_order(self, platform: str, order_id: str) -> Dict[str, Any]:
        """Track order status"""
        browser = await self.browser_pool.get_browser()
        try:
            # Platform-specific order tracking
            if platform == 'zomato':
                tracking_url = f"https://www.zomato.com/orders/{order_id}"
            elif platform == 'swiggy':
                tracking_url = f"https://www.swiggy.com/my-account/orders/{order_id}"
            else:
                return {"status": "unsupported_platform"}
            
            browser.get(tracking_url)
            await asyncio.sleep(3)
            
            # Extract order status
            try:
                status_elem = browser.find_element(By.CSS_SELECTOR, "[data-testid='order-status']")
                status = status_elem.text
            except NoSuchElementException:
                status = "Order placed"
            
            # Extract additional details
            details = {
                "status": status,
                "platform": platform,
                "order_id": order_id,
                "timestamp": time.time()
            }
            
            return details
            
        except Exception as e:
            logger.error(f"Order tracking failed: {e}")
            return {"status": "tracking_failed", "error": str(e)}
        finally:
            await self.browser_pool.return_browser(browser)
    
    def cleanup(self):
        """Cleanup resources"""
        self.browser_pool.cleanup()
        self.executor.shutdown()

# Global instance
commerce_engine: Optional[UniversalCommerceEngine] = None

def get_commerce_engine() -> UniversalCommerceEngine:
    """Get global commerce engine instance"""
    global commerce_engine
    if commerce_engine is None:
        commerce_engine = UniversalCommerceEngine()
    return commerce_engine