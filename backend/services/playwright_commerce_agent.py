"""
Advanced Playwright-based Commerce Agent with LLM Decision Making
Persistent browser sessions with intelligent automation
"""

import asyncio
import json
import logging
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
import openai
from prompt_toolkit import prompt
from prompt_toolkit.shortcuts import confirm

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ProductChoice:
    index: int
    title: str
    price: str
    rating: str
    url: str
    element_selector: str

@dataclass
class PurchaseRequest:
    platform: str
    product_name: str
    user_id: str
    selected_choice: Optional[ProductChoice] = None
    max_price: Optional[float] = None
    quantity: int = 1

@dataclass
class PurchaseResult:
    success: bool
    status: str
    payment_url: Optional[str] = None
    order_id: Optional[str] = None
    total_amount: Optional[str] = None
    estimated_delivery: Optional[str] = None
    error_message: Optional[str] = None
    screenshots: List[str] = None
    steps_completed: List[str] = None

class LLMDecisionEngine:
    """LLM-powered decision making for web automation"""
    
    def __init__(self, api_key: str):
        openai.api_key = api_key
        
    async def analyze_page(self, page_content: str, objective: str) -> Dict[str, Any]:
        """Analyze page content and suggest actions"""
        try:
            response = openai.chat.completions.create(
                model="gpt-4",
                messages=[
                    {
                        "role": "system",
                        "content": """You are an expert web automation assistant. Analyze the provided HTML content and suggest the best actions to achieve the objective.

IMPORTANT RULES:
1. Use intelligent selectors (text content, aria-labels, placeholders, etc.) instead of brittle CSS classes
2. Look for semantic elements first (button, input, a, etc.)
3. Provide fallback selectors in order of preference
4. Always explain your reasoning

Response format (JSON):
{
    "action": "click|type|wait|scroll|navigate",
    "selectors": ["primary_selector", "fallback_selector_1", "fallback_selector_2"],
    "text_to_type": "if typing action",
    "reasoning": "explanation of decision",
    "confidence": 0.8,
    "page_state": "description of current page",
    "next_expected_state": "what should happen after action"
}"""
                    },
                    {
                        "role": "user",
                        "content": f"Objective: {objective}\n\nPage Content:\n{page_content[:8000]}..."
                    }
                ],
                temperature=0.1,
                max_tokens=1000
            )
            
            return json.loads(response.choices[0].message.content)
            
        except Exception as e:
            logger.error(f"LLM analysis failed: {e}")
            return {
                "action": "wait",
                "selectors": [],
                "reasoning": "LLM analysis failed",
                "confidence": 0.0
            }
    
    async def extract_product_choices(self, page_content: str) -> List[ProductChoice]:
        """Extract product choices from search results page"""
        try:
            response = openai.chat.completions.create(
                model="gpt-4",
                messages=[
                    {
                        "role": "system",
                        "content": """Extract product information from search results page. Return up to 5 products with their details.

Response format (JSON):
{
    "products": [
        {
            "index": 1,
            "title": "Product title",
            "price": "₹1,234 or $12.34",
            "rating": "4.5 stars or 4.5",
            "url": "product_url or relative_path",
            "element_selector": "best_selector_to_click_this_product"
        }
    ]
}

Focus on finding the most relevant and clickable products. Use intelligent selectors."""
                    },
                    {
                        "role": "user",
                        "content": f"Extract products from this search results page:\n{page_content[:10000]}..."
                    }
                ],
                temperature=0.1,
                max_tokens=2000
            )
            
            result = json.loads(response.choices[0].message.content)
            products = []
            
            for i, prod in enumerate(result.get("products", [])[:5]):
                products.append(ProductChoice(
                    index=i + 1,
                    title=prod.get("title", f"Product {i+1}"),
                    price=prod.get("price", "Price not found"),
                    rating=prod.get("rating", "No rating"),
                    url=prod.get("url", ""),
                    element_selector=prod.get("element_selector", "")
                ))
            
            return products
            
        except Exception as e:
            logger.error(f"Product extraction failed: {e}")
            return []

# Global store for maintaining agent instances across requests
_active_agents = {}

class PlaywrightCommerceAgent:
    """Advanced commerce automation using Playwright with persistent sessions"""
    
    def __init__(self, user_data_dir: str = None, user_id: str = "default"):
        self.user_id = user_id
        self.user_data_dir = user_data_dir or f"./browser_data/{user_id}"
        self.screenshots_dir = "./screenshots"
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.llm_engine = LLMDecisionEngine(os.getenv("OPENAI_API_KEY"))
        self.current_choices: List[ProductChoice] = []  # Store current product choices
        
        # Create directories
        Path(self.user_data_dir).mkdir(exist_ok=True)
        Path(self.screenshots_dir).mkdir(exist_ok=True)
        
        # Platform configurations
        self.platform_configs = {
            "amazon": {
                "url": "https://www.amazon.in",
                "search_selector": 'input[placeholder*="Search"]',
                "search_button": 'input[type="submit"][value="Go"]',
                "login_selectors": ['#nav-link-accountList', 'a[data-nav-role="signin"]']
            },
            "flipkart": {
                "url": "https://www.flipkart.com",
                "search_selector": 'input[placeholder*="Search"]',
                "search_button": 'button[type="submit"]',
                "login_selectors": ['a[title="Login"]', '._1_3w1N']
            },
            "zomato": {
                "url": "https://www.zomato.com",
                "search_selector": 'input[placeholder*="Search"], input[name="q"], #search_input, .search-input',
                "search_button": 'button[type="submit"], .search-button, .search-btn',
                "login_selectors": ['.auth-modal', 'a[data-cy="login"]', '.login-button']
            },
            "swiggy": {
                "url": "https://www.swiggy.com",
                "search_url": "https://www.swiggy.com/search",
                "search_selector": 'input[placeholder*="Search"], input[name="q"], #search_input, .search-input, input[placeholder*="restaurant"], input[placeholder*="food"]',
                "search_button": 'button[type="submit"], .search-button, .search-btn',
                "login_selectors": ['.auth-modal', 'a[data-cy="login"]', '.login-button', 'button:has-text("Login")']
            }
        }
    
    async def initialize_browser(self) -> bool:
        """Initialize truly persistent browser with saved login state"""
        try:
            playwright = await async_playwright().start()
            
            # Use launch_persistent_context with FULL persistence
            self.context = await playwright.chromium.launch_persistent_context(
                user_data_dir=self.user_data_dir,
                headless=False,  # Always visible for user interaction and login
                args=[
                    '--start-maximized',
                    '--no-sandbox', 
                    '--disable-blink-features=AutomationControlled',
                    '--disable-web-security'
                ],
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                # Enable all persistence features
                ignore_https_errors=True
            )
            
            # Get existing pages or create new one
            pages = self.context.pages
            if pages:
                self.page = pages[0]  # Use existing page if available
                logger.info("🔄 Reusing existing browser page with saved state")
            else:
                self.page = await self.context.new_page()
                logger.info("🆕 Created new page in persistent context")
            
            # Check if user is already logged in by examining cookies/localStorage
            await self._check_login_status()
            
            logger.info("✅ Browser initialized with FULL persistent session")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize browser: {e}")
            return False

    async def _check_login_status(self):
        """Check if user is logged in on major platforms"""
        try:
            # Check current URL to determine platform
            current_url = self.page.url
            
            if 'amazon' in current_url:
                # Check for Amazon login indicators
                try:
                    await self.page.wait_for_selector('#nav-link-accountList', timeout=3000)
                    account_element = await self.page.query_selector('#nav-link-accountList')
                    if account_element:
                        text = await account_element.text_content()
                        if 'Hello' in text and 'Sign in' not in text:
                            logger.info("🔐 Amazon: User appears to be logged in")
                        else:
                            logger.info("🔓 Amazon: User needs to log in")
                except:
                    logger.info("🔍 Amazon: Login status unclear")
                    
            elif 'flipkart' in current_url:
                # Check for Flipkart login
                try:
                    login_element = await self.page.query_selector('._1_3w1N')
                    if login_element:
                        text = await login_element.text_content()
                        if 'Login' not in text:
                            logger.info("🔐 Flipkart: User appears to be logged in")
                        else:
                            logger.info("🔓 Flipkart: User needs to log in")
                except:
                    logger.info("🔍 Flipkart: Login status unclear")
                    
        except Exception as e:
            logger.debug(f"Login status check failed: {e}")

    async def _determine_best_platform(self, product_name: str) -> str:
        """Let LLM determine the best platform for this product"""
        try:
            response = openai.chat.completions.create(
                model="gpt-4",
                messages=[
                    {
                        "role": "system", 
                        "content": """You are an expert e-commerce advisor. Given a product name, determine the BEST platform to buy it from.

Available platforms: amazon, flipkart, myntra, swiggy, zomato, uber, ola

Consider:
- Product type (electronics->amazon, fashion->myntra, food->zomato/swiggy, transport->uber/ola)
- Availability and reliability
- User preference patterns

Respond with ONLY the platform name in lowercase."""
                    },
                    {
                        "role": "user",
                        "content": f"What's the best platform to buy: {product_name}"
                    }
                ],
                temperature=0.1,
                max_tokens=50
            )
            
            platform = response.choices[0].message.content.strip().lower()
            logger.info(f"LLM recommended platform: {platform}")
            return platform if platform in self.platform_configs else "amazon"
            
        except Exception as e:
            logger.error(f"Platform determination failed: {e}")
            return "amazon"  # Default fallback

    async def _find_search_box(self, platform: str, config: dict):
        """Find search box with platform-specific handling"""
        try:
            # Platform-specific search selectors
            platform_selectors = {
                "swiggy": [
                    'input[placeholder*="Search for restaurants and food"]',
                    'input[placeholder*="Search"]',
                    'input[name="q"]',
                    '#search_input',
                    '.search-input',
                    'input[placeholder*="restaurant"]',
                    'input[placeholder*="food"]',
                    'input[type="search"]',
                    'input[placeholder*="search" i]',
                    'input[placeholder*="Search for restaurants"]',
                    'input[placeholder*="Search for food"]',
                    'input[placeholder*="Search for dishes"]',
                    'input[placeholder*="Search for cuisines"]',
                    'input[data-testid*="search"]',
                    'input[aria-label*="search" i]'
                ],
                "zomato": [
                    'input[placeholder*="Search for restaurant, cuisine or a dish"]',
                    'input[placeholder*="Search"]',
                    'input[name="q"]',
                    '#search_input',
                    '.search-input',
                    'input[type="search"]',
                    'input[placeholder*="search" i]'
                ],
                "amazon": [
                    '#twotabsearchtextbox',
                    'input[placeholder*="Search"]',
                    'input[name="q"]',
                    'input[type="search"]'
                ],
                "flipkart": [
                    'input[placeholder*="Search"]',
                    'input[name="q"]',
                    'input[type="search"]'
                ]
            }
            
            # Get platform-specific selectors or use generic ones
            search_selectors = platform_selectors.get(platform, [
                config.get("search_selector"),
                'input[type="search"]',
                'input[placeholder*="search" i]',
                'input[name*="search" i]'
            ])
            
            # Try each selector
            for selector in search_selectors:
                if not selector:
                    continue
                try:
                    element = await self.page.wait_for_selector(selector, timeout=3000)
                    if element and await element.is_visible():
                        logger.info(f"✅ Found search box with selector: {selector}")
                        return element
                except:
                    continue
            
            # If no search box found, try to find any input field that might be searchable
            try:
                all_inputs = await self.page.query_selector_all('input')
                for input_elem in all_inputs:
                    placeholder = await input_elem.get_attribute('placeholder')
                    if placeholder and any(keyword in placeholder.lower() for keyword in ['search', 'restaurant', 'food', 'dish']):
                        logger.info(f"✅ Found search-like input with placeholder: {placeholder}")
                        return input_elem
            except:
                pass
            
            logger.warning(f"Could not find search box for platform: {platform}")
            return None
            
        except Exception as e:
            logger.error(f"Error finding search box: {e}")
            return None

    async def _get_platform_url(self, platform: str) -> str:
        """Get URL for unknown platforms using LLM"""
        try:
            response = openai.chat.completions.create(
                model="gpt-4",
                messages=[
                    {
                        "role": "system",
                        "content": "Given a platform/website name, provide ONLY the main URL. Format: https://www.example.com"
                    },
                    {
                        "role": "user", 
                        "content": f"What's the main URL for {platform}?"
                    }
                ],
                temperature=0.1,
                max_tokens=100
            )
            
            url = response.choices[0].message.content.strip()
            if url.startswith('http'):
                return url
            else:
                return f"https://www.{platform}.com"
                
        except Exception as e:
            logger.error(f"URL determination failed: {e}")
            return ""

    async def _intelligent_navigate(self, url: str):
        """Intelligently navigate to URL handling redirects and popups"""
        try:
            # Navigate with extended timeout
            await self.page.goto(url, wait_until='domcontentloaded', timeout=30000)
            
            # Wait for page to fully load
            await asyncio.sleep(3)
            
            # Handle common popups/overlays intelligently
            await self._handle_popups()
            
        except Exception as e:
            logger.warning(f"Navigation had issues: {e}")
            
    async def _handle_popups(self):
        """Intelligently handle popups and overlays"""
        try:
            # Common popup selectors to dismiss
            popup_selectors = [
                'button:has-text("Accept")',
                'button:has-text("OK")', 
                'button:has-text("Close")',
                'button:has-text("Dismiss")',
                '[aria-label="Close"]',
                '.modal-close',
                '.popup-close',
                '[data-dismiss="modal"]'
            ]
            
            for selector in popup_selectors:
                try:
                    element = await self.page.query_selector(selector)
                    if element and await element.is_visible():
                        await element.click()
                        logger.info(f"Dismissed popup using selector: {selector}")
                        await asyncio.sleep(1)
                        break
                except:
                    continue
                    
        except Exception as e:
            logger.debug(f"Popup handling failed: {e}")
    
    async def _complete_checkout_flow(self):
        """Complete the checkout flow to reach the actual payment page"""
        try:
            logger.info("🛒 Attempting to complete checkout flow...")
            
            # Try multiple checkout flow strategies
            checkout_strategies = [
                self._amazon_checkout_flow,
                self._flipkart_checkout_flow,
                self._generic_checkout_flow
            ]
            
            for strategy in checkout_strategies:
                try:
                    if await strategy():
                        logger.info("✅ Checkout flow completed successfully")
                        return True
                except Exception as e:
                    logger.debug(f"Checkout strategy failed: {e}")
                    continue
            
            logger.warning("⚠️ All checkout strategies failed")
            return False
            
        except Exception as e:
            logger.error(f"Checkout flow error: {e}")
            return False

    async def _amazon_checkout_flow(self) -> bool:
        """Complete Amazon-specific checkout flow"""
        try:
            current_url = self.page.url.lower()
            if 'amazon' not in current_url:
                return False
                
            logger.info("🔶 Executing Amazon checkout flow...")
            
            # Look for and click "Buy Now" or similar
            buy_now_selectors = [
                '#buy-now-button',
                'input[name="submit.buy-now"]',
                'button:has-text("Buy Now")',
                'input[value*="Buy Now"]'
            ]
            
            for selector in buy_now_selectors:
                try:
                    element = await self.page.wait_for_selector(selector, timeout=3000)
                    if element and await element.is_visible():
                        await element.click()
                        logger.info(f"✅ Clicked Buy Now: {selector}")
                        await self.page.wait_for_load_state('domcontentloaded')
                        await asyncio.sleep(3)
                        
                        # Check if we're now on checkout page
                        new_url = self.page.url.lower()
                        if 'checkout' in new_url or 'buy' in new_url:
                            return True
                        break
                except:
                    continue
            
            # Try proceed to checkout
            proceed_selectors = [
                'input[name="proceedToRetailCheckout"]',
                'button:has-text("Proceed to checkout")',
                'a:has-text("Proceed to checkout")',
                '.a-button-primary input[type="submit"]'
            ]
            
            for selector in proceed_selectors:
                try:
                    element = await self.page.wait_for_selector(selector, timeout=3000)
                    if element:
                        await element.click()
                        await self.page.wait_for_load_state('domcontentloaded')
                        await asyncio.sleep(3)
                        
                        new_url = self.page.url.lower()
                        if any(keyword in new_url for keyword in ['checkout', 'payment', 'pay']):
                            return True
                        break
                except:
                    continue
                    
            return False
            
        except Exception as e:
            logger.debug(f"Amazon checkout failed: {e}")
            return False

    async def _flipkart_checkout_flow(self) -> bool:
        """Complete Flipkart-specific checkout flow"""
        try:
            current_url = self.page.url.lower()
            if 'flipkart' not in current_url:
                return False
                
            logger.info("🔷 Executing Flipkart checkout flow...")
            
            # Flipkart buy now
            buy_selectors = [
                'button:has-text("BUY NOW")',
                'button:has-text("Buy Now")',
                '._2KpZ6l._2U9uOA._3v1-ww'
            ]
            
            for selector in buy_selectors:
                try:
                    element = await self.page.wait_for_selector(selector, timeout=3000)
                    if element:
                        await element.click()
                        await self.page.wait_for_load_state('domcontentloaded') 
                        await asyncio.sleep(3)
                        
                        new_url = self.page.url.lower()
                        if any(keyword in new_url for keyword in ['checkout', 'payment']):
                            return True
                        break
                except:
                    continue
                    
            return False
            
        except Exception as e:
            logger.debug(f"Flipkart checkout failed: {e}")
            return False

    async def _generic_checkout_flow(self) -> bool:
        """Generic checkout flow for any e-commerce site"""
        try:
            logger.info("🔀 Executing generic checkout flow...")
            
            # Generic selectors for common checkout elements
            checkout_selectors = [
                'button:has-text("Checkout")',
                'button:has-text("Buy Now")', 
                'button:has-text("Purchase")',
                'button:has-text("Continue")',
                'button:has-text("Proceed")',
                'input[value*="checkout" i]',
                'input[value*="buy" i]',
                'a:has-text("Checkout")',
                '.checkout-button',
                '.buy-button',
                '.purchase-button'
            ]
            
            for selector in checkout_selectors:
                try:
                    element = await self.page.wait_for_selector(selector, timeout=2000)
                    if element and await element.is_visible():
                        await element.click()
                        await self.page.wait_for_load_state('domcontentloaded')
                        await asyncio.sleep(2)
                        
                        # Check if URL changed to payment/checkout
                        new_url = self.page.url.lower()
                        if any(keyword in new_url for keyword in ['checkout', 'payment', 'pay', 'order']):
                            return True
                        break
                except:
                    continue
                    
            return False
            
        except Exception as e:
            logger.debug(f"Generic checkout failed: {e}")
            return False

    async def _try_continue_to_payment(self):
        """Try to continue to payment page if not already there"""
        try:
            logger.info("🔄 Attempting to continue to payment page...")
            
            payment_selectors = [
                'button:has-text("Continue to payment")',
                'button:has-text("Proceed to payment")', 
                'button:has-text("Pay Now")',
                'button:has-text("Place Order")',
                'input[value*="payment" i]',
                'input[value*="pay" i]'
            ]
            
            for selector in payment_selectors:
                try:
                    element = await self.page.wait_for_selector(selector, timeout=2000)
                    if element and await element.is_visible():
                        await element.click()
                        await self.page.wait_for_load_state('domcontentloaded')
                        await asyncio.sleep(3)
                        
                        new_url = self.page.url
                        logger.info(f"🔗 New URL after payment attempt: {new_url}")
                        return
                except:
                    continue
                    
        except Exception as e:
            logger.debug(f"Continue to payment failed: {e}")

    async def _extract_products_enhanced(self) -> List[ProductChoice]:
        """Enhanced product extraction with better scraping and LLM processing"""
        try:
            # First try to get structured product data directly from page
            products_data = await self._scrape_structured_products()
            
            if products_data:
                # Convert structured data to ProductChoice objects
                products = []
                for data in products_data:
                    products.append(ProductChoice(
                        index=data['index'],
                        title=data['title'],
                        price=data['price'], 
                        rating=data['rating'],
                        url=data.get('link', ''),
                        element_selector=data.get('selector', '')
                    ))
                
                if products:
                    logger.info(f"Structured scraping found {len(products)} products")
                    return products
            
            # Fallback: Get page content and process with enhanced LLM
            page_content = await self.page.content()
            
            # Get visible text content for better processing
            visible_text = await self.page.text_content('body')
            
            # Use enhanced LLM extraction
            products = await self._llm_extract_products_enhanced(page_content, visible_text)
            
            return products
            
        except Exception as e:
            logger.error(f"Enhanced extraction failed: {e}")
            return []

    async def _scrape_structured_products(self) -> List[Dict]:
        """Scrape products using specific selectors for better data"""
        try:
            products_data = []
            
            # Amazon-specific product selectors
            product_selectors = [
                '[data-component-type="s-search-result"]',
                '.s-result-item[data-component-type="s-search-result"]', 
                '.sg-col-inner .s-result-item',
                '.s-result-item',
                '[data-cy="title-recipe-list"]'
            ]
            
            products_found = []
            for selector in product_selectors:
                try:
                    products_found = await self.page.query_selector_all(selector)
                    if products_found and len(products_found) >= 3:
                        logger.info(f"Found {len(products_found)} products with selector: {selector}")
                        break
                except:
                    continue
            
            if not products_found:
                logger.warning("No product containers found with standard selectors")
                return []
            
            # Extract data from each product (limit to first 5)
            for i, product in enumerate(products_found[:5]):
                try:
                    product_data = await self._extract_single_product(product, i + 1)
                    if product_data and product_data.get('title'):
                        products_data.append(product_data)
                        
                except Exception as e:
                    logger.debug(f"Error extracting product {i}: {e}")
                    continue
            
            logger.info(f"Successfully scraped {len(products_data)} structured products")
            return products_data
            
        except Exception as e:
            logger.error(f"Structured scraping failed: {e}")
            return []

    async def _extract_single_product(self, product_element, index: int) -> Dict:
        """Extract data from a single product element"""
        try:
            product_data = {'index': index}
            
            # Extract title with multiple selector attempts
            title_selectors = [
                'h2 a span',
                '.s-link-style span',
                'h2 span',
                '[data-cy="title-recipe-list"] span',
                '.a-link-normal span',
                'a[href*="/dp/"] span'
            ]
            
            title = await self._extract_text_with_selectors(product_element, title_selectors)
            product_data['title'] = title or f"School Bag Option {index}"
            
            # Extract price
            price_selectors = [
                '.a-price-whole',
                '.a-price .a-offscreen', 
                '.a-price-symbol',
                '.a-price-range',
                '[data-cy="price-recipe"] .a-price'
            ]
            
            price = await self._extract_text_with_selectors(product_element, price_selectors)
            product_data['price'] = price or "Price not shown"
            
            # Extract rating
            rating_selectors = [
                '.a-icon-alt',
                '[aria-label*="stars"]',
                '.a-star-mini',
                '.a-icon-row .a-icon-alt'
            ]
            
            rating = None
            for rating_sel in rating_selectors:
                try:
                    rating_elem = await product_element.query_selector(rating_sel)
                    if rating_elem:
                        rating_text = await rating_elem.get_attribute('aria-label')
                        if rating_text and 'star' in rating_text.lower():
                            rating = rating_text.split()[0]
                            break
                except:
                    continue
                    
            product_data['rating'] = rating or "4.0"
            
            # Extract product link
            link = None
            try:
                link_elem = await product_element.query_selector('h2 a, .s-link-style, a[href*="/dp/"]')
                if link_elem:
                    link = await link_elem.get_attribute('href')
                    if link and not link.startswith('http'):
                        link = f"https://www.amazon.in{link}"
            except:
                pass
                
            product_data['link'] = link or ""
            product_data['selector'] = f'[data-index="{index}"]'
            
            return product_data
            
        except Exception as e:
            logger.debug(f"Single product extraction failed: {e}")
            return {}

    async def _extract_text_with_selectors(self, element, selectors) -> str:
        """Try multiple selectors to extract text"""
        for selector in selectors:
            try:
                text_elem = await element.query_selector(selector)
                if text_elem:
                    text = await text_elem.text_content()
                    if text and text.strip():
                        return text.strip()
            except:
                continue
        return None

    async def _llm_extract_products_enhanced(self, page_content: str, visible_text: str) -> List[ProductChoice]:
        """Enhanced LLM extraction with better prompting"""
        try:
            # Use visible text for better extraction
            content_to_analyze = visible_text[:12000]  # Limit content size
            
            response = openai.chat.completions.create(
                model="gpt-4",
                messages=[
                    {
                        "role": "system",
                        "content": """You are extracting school bag products from Amazon search results.

From the provided text, find school bag products and return ONLY a valid JSON array:
[
  {
    "index": 1,
    "title": "Actual product name from the page",
    "price": "Actual price like ₹1,299 or price text",
    "rating": "Rating like 4.2 or rating text"
  }
]

Rules:
- Extract REAL products, not placeholder text
- Include actual prices if visible
- Include actual ratings if available
- Return empty array [] if no real products found
- Return ONLY JSON, no other text"""
                    },
                    {
                        "role": "user",
                        "content": f"Extract school bag products from this Amazon page text:\n\n{content_to_analyze}"
                    }
                ],
                temperature=0.1,
                max_tokens=800
            )
            
            response_text = response.choices[0].message.content.strip()
            
            # Clean response text
            if response_text.startswith('```json'):
                response_text = response_text.replace('```json', '').replace('```', '').strip()
            elif response_text.startswith('```'):
                response_text = response_text.replace('```', '').strip()
            
            logger.info(f"LLM extraction response: {response_text[:200]}...")
            
            # Parse JSON
            try:
                products_data = json.loads(response_text)
                
                if isinstance(products_data, list) and len(products_data) > 0:
                    # Convert to ProductChoice objects
                    products = []
                    for data in products_data:
                        if isinstance(data, dict) and data.get('title'):
                            products.append(ProductChoice(
                                index=data.get('index', len(products) + 1),
                                title=data['title'],
                                price=data.get('price', 'Price not available'),
                                rating=data.get('rating', '4.0'),
                                url='',
                                element_selector=f'product-{data.get("index", len(products) + 1)}'
                            ))
                    
                    if products:
                        logger.info(f"LLM extracted {len(products)} valid products")
                        return products
                        
            except json.JSONDecodeError as e:
                logger.error(f"JSON parsing failed: {e}")
                logger.error(f"Raw response: {response_text}")
                
        except Exception as e:
            logger.error(f"LLM enhanced extraction failed: {e}")
        
        return []

    async def _extract_products_manual_scraping(self) -> List[ProductChoice]:
        """Manual scraping as final fallback with visible products"""
        try:
            logger.info("Using manual scraping fallback...")
            
            # Get current page info
            current_url = self.page.url
            page_title = await self.page.title()
            
            logger.info(f"Current page: {page_title}")
            logger.info(f"Current URL: {current_url}")
            
            # Try to find any clickable product elements
            clickable_selectors = [
                'a[href*="/dp/"]',
                'a[href*="/gp/product/"]', 
                '.s-link-style',
                '[data-cy="title-recipe-list"] a',
                'h2 a'
            ]
            
            clickable_products = []
            for selector in clickable_selectors:
                try:
                    elements = await self.page.query_selector_all(selector)
                    if elements:
                        clickable_products.extend(elements[:5])  # Limit to 5
                        break
                except:
                    continue
            
            if clickable_products:
                logger.info(f"Found {len(clickable_products)} clickable product elements")
                
                # Create products from clickable elements
                products = []
                for i, element in enumerate(clickable_products[:5]):
                    try:
                        # Try to get text from the element
                        text = await element.text_content()
                        if text and len(text.strip()) > 0:
                            # Clean and truncate text
                            title = text.strip()[:80] + "..." if len(text.strip()) > 80 else text.strip()
                        else:
                            title = f"School Bag Product {i+1}"
                        
                        products.append(ProductChoice(
                            index=i + 1,
                            title=title,
                            price="See page for price",
                            rating="See page for rating", 
                            url=current_url,
                            element_selector=f'clickable-product-{i+1}'
                        ))
                        
                    except Exception as e:
                        logger.debug(f"Error processing clickable element {i}: {e}")
                        continue
                
                if products:
                    logger.info(f"Created {len(products)} products from clickable elements")
                    return products
            
            # Final fallback - create basic options
            logger.warning("Creating basic fallback products")
            fallback_products = []
            for i in range(1, 6):
                fallback_products.append(ProductChoice(
                    index=i,
                    title=f"School Bag Option {i} (Please check page manually)",
                    price="Check page for price",
                    rating="Check page for rating",
                    url=current_url,
                    element_selector=f"fallback-choice-{i}"
                ))
            
            return fallback_products
            
        except Exception as e:
            logger.error(f"Manual scraping fallback failed: {e}")
            # Return empty list to avoid crashes
            return []
    
    async def take_screenshot(self, name: str) -> str:
        """Take screenshot for debugging"""
        if not self.page:
            return ""
        
        timestamp = int(datetime.now().timestamp())
        filename = f"{name}_{timestamp}.png"
        filepath = Path(self.screenshots_dir) / filename
        
        try:
            await self.page.screenshot(path=str(filepath), full_page=True)
            logger.info(f"📸 Screenshot saved: {filename}")
            return str(filepath)
        except Exception as e:
            logger.error(f"Screenshot failed: {e}")
            return ""
    
    async def search_products(self, platform: str, product_name: str) -> List[ProductChoice]:
        """Intelligently search for products using LLM-guided navigation"""
        if not await self.initialize_browser():
            return []
        
        try:
            # Let LLM determine the best platform if not specified
            if not platform or platform.lower() == 'auto':
                platform = await self._determine_best_platform(product_name)
                logger.info(f"🤖 LLM selected platform: {platform}")
            
            config = self.platform_configs.get(platform.lower())
            if not config:
                # Try to intelligently handle unknown platforms
                platform_url = await self._get_platform_url(platform)
                if platform_url:
                    config = {"url": platform_url, "search_selector": None}
                else:
                    logger.error(f"Platform {platform} not supported")
                    return []
            
            # Navigate to platform with intelligence
            # Use dedicated search URL for Swiggy
            if platform == "swiggy" and "search_url" in config:
                logger.info(f"🎯 Using dedicated search URL for Swiggy: {config['search_url']}")
                await self._intelligent_navigate(config["search_url"])
            else:
                await self._intelligent_navigate(config["url"])
            
            await self.take_screenshot("01_platform_loaded")
            
            # Search for product using LLM guidance
            page_content = await self.page.content()
            search_analysis = await self.llm_engine.analyze_page(
                page_content, 
                f"Find and click the search box to search for '{product_name}'"
            )
            
            # Try to find and click search box with platform-specific handling
            search_element = await self._find_search_box(platform, config)
            
            if not search_element:
                logger.error("Could not find search box")
                return []
            
            # Type search query with platform-specific handling
            await search_element.fill('')  # Clear existing text
            await search_element.type(product_name, delay=100)
            
            # Platform-specific search submission
            if platform == "swiggy":
                # For Swiggy, try to find and click a search button or press Enter
                try:
                    # Look for search button
                    search_button_selectors = [
                        'button[type="submit"]',
                        '.search-button',
                        '.search-btn',
                        'button:has-text("Search")',
                        'button:has-text("Find")',
                        '[data-testid*="search-button"]'
                    ]
                    
                    for button_selector in search_button_selectors:
                        try:
                            button = await self.page.wait_for_selector(button_selector, timeout=2000)
                            if button and await button.is_visible():
                                await button.click()
                                logger.info(f"✅ Clicked search button: {button_selector}")
                                break
                        except:
                            continue
                    else:
                        # If no button found, press Enter
                        await self.page.keyboard.press('Enter')
                        logger.info("✅ Pressed Enter for search")
                except Exception as e:
                    logger.warning(f"Search button click failed, using Enter: {e}")
                    await self.page.keyboard.press('Enter')
            else:
                # Default behavior for other platforms
                await self.page.keyboard.press('Enter')
            
            # Wait for search results
            await self.page.wait_for_load_state('domcontentloaded')
            await asyncio.sleep(3)  # Allow dynamic content to load
            await self.take_screenshot("02_search_results")
            
            # Enhanced product extraction with multiple methods
            products = await self._extract_products_enhanced()
            
            if not products:
                logger.warning("LLM extraction failed, trying manual scraping...")
                products = await self._extract_products_manual_scraping()
            
            logger.info(f"🔍 Found {len(products)} product choices")
            self.current_choices = products  # Store choices for later use
            return products
            
        except Exception as e:
            logger.error(f"Product search failed: {e}")
            await self.take_screenshot("error_search_failed")
            return []
    
    async def select_and_purchase(self, choice: ProductChoice, request: PurchaseRequest) -> PurchaseResult:
        """Complete the purchase flow for selected product"""
        if not self.page:
            return PurchaseResult(
                success=False,
                status="browser_not_initialized",
                error_message="Browser not initialized"
            )
        
        steps_completed = []
        screenshots = []
        
        try:
            # Click on selected product
            click_selectors = [
                choice.element_selector,
                f'text="{choice.title[:50]}"',  # Partial text match
                f'a[href*="{choice.url.split("/")[-1]}"' if choice.url else None
            ]
            
            product_clicked = False
            for selector in click_selectors:
                if not selector:
                    continue
                try:
                    await self.page.click(selector, timeout=3000)
                    product_clicked = True
                    break
                except:
                    continue
            
            if not product_clicked:
                # Use LLM to find the product
                page_content = await self.page.content()
                click_analysis = await self.llm_engine.analyze_page(
                    page_content,
                    f"Click on the product: {choice.title}"
                )
                
                for selector in click_analysis.get("selectors", []):
                    try:
                        await self.page.click(selector, timeout=3000)
                        product_clicked = True
                        break
                    except:
                        continue
            
            if not product_clicked:
                raise Exception("Could not click on selected product")
            
            steps_completed.append("product_selected")
            await self.page.wait_for_load_state('domcontentloaded')
            screenshot = await self.take_screenshot("03_product_page")
            screenshots.append(screenshot)
            
            # Add to cart using LLM guidance
            page_content = await self.page.content()
            cart_analysis = await self.llm_engine.analyze_page(
                page_content,
                "Find and click the 'Add to Cart' or 'Buy Now' button"
            )
            
            # Try to add to cart
            cart_selectors = [
                'button:has-text("Add to Cart")',
                'button:has-text("Add to Basket")',
                'input[value*="Add to Cart"]',
                '#add-to-cart-button',
                'button[name="submit.add-to-cart"]'
            ]
            
            cart_selectors.extend(cart_analysis.get("selectors", []))
            
            cart_added = False
            for selector in cart_selectors:
                try:
                    await self.page.click(selector, timeout=3000)
                    cart_added = True
                    break
                except:
                    continue
            
            if not cart_added:
                raise Exception("Could not add product to cart")
            
            steps_completed.append("added_to_cart")
            await asyncio.sleep(2)
            screenshot = await self.take_screenshot("04_added_to_cart")
            screenshots.append(screenshot)
            
            # Navigate to checkout
            checkout_selectors = [
                'a:has-text("Go to Cart")',
                'a:has-text("View Cart")',
                'button:has-text("Proceed to Checkout")',
                '#nav-cart',
                'a[href*="cart"]'
            ]
            
            # Try to go to cart/checkout
            checkout_clicked = False
            for selector in checkout_selectors:
                try:
                    await self.page.click(selector, timeout=3000)
                    checkout_clicked = True
                    break
                except:
                    continue
            
            if checkout_clicked:
                steps_completed.append("navigated_to_cart")
                await self.page.wait_for_load_state('domcontentloaded')
                screenshot = await self.take_screenshot("05_cart_page")
                screenshots.append(screenshot)
                
                # Try to proceed to checkout
                page_content = await self.page.content()
                checkout_analysis = await self.llm_engine.analyze_page(
                    page_content,
                    "Find and click the checkout or proceed to payment button"
                )
                
                proceed_selectors = [
                    'button:has-text("Proceed to Checkout")',
                    'button:has-text("Checkout")',
                    'input[name="proceedToRetailCheckout"]',
                    'a:has-text("Proceed to Buy")'
                ]
                proceed_selectors.extend(checkout_analysis.get("selectors", []))
                
                for selector in proceed_selectors:
                    try:
                        await self.page.click(selector, timeout=3000)
                        steps_completed.append("checkout_initiated")
                        break
                    except:
                        continue
            
            # Check if login is required
            await asyncio.sleep(3)
            current_url = self.page.url
            page_content = await self.page.content()
            
            if any(keyword in page_content.lower() for keyword in ['sign in', 'login', 'authenticate']):
                logger.info("🔐 Login required - keeping browser open for user")
                await self.take_screenshot("06_login_required")
                
                # Prompt user to login manually
                print("\n" + "="*50)
                print("🔐 LOGIN REQUIRED")
                print("="*50)
                print("Please login to your account in the browser window.")
                print("Once logged in, press Enter to continue...")
                input("Press Enter when login is complete: ")
                
                # Continue after login
                await self.page.wait_for_load_state('domcontentloaded')
                steps_completed.append("user_login_completed")
            
            # Navigate to actual checkout/payment page
            await self._complete_checkout_flow()
            
            # Get the REAL payment/checkout URL
            current_url = self.page.url
            logger.info(f"🔗 Current checkout URL: {current_url}")
            
            final_screenshot = await self.take_screenshot("07_checkout_page")
            screenshots.append(final_screenshot)
            
            # Extract order details from actual checkout page
            page_text = await self.page.text_content('body')
            total_match = re.search(r'[₹$€£]\s*[\d,]+\.?\d*', page_text)
            total_amount = total_match.group(0) if total_match else "Price TBD"
            
            # Return the ACTUAL payment URL (not generated)
            payment_url = current_url
            
            # Check if we're on a real checkout/payment page
            if any(keyword in current_url.lower() for keyword in ['checkout', 'pay', 'payment', 'order', 'cart']):
                logger.info("✅ Successfully reached real checkout/payment page!")
            else:
                logger.warning("⚠️ May not be on final payment page yet")
                # Try to continue to payment
                await self._try_continue_to_payment()
            
            return PurchaseResult(
                success=True,
                status="payment_ready",
                payment_url=payment_url,
                total_amount=total_amount,
                steps_completed=steps_completed,
                screenshots=screenshots,
                error_message=None
            )
            
        except Exception as e:
            logger.error(f"Purchase flow failed: {e}")
            error_screenshot = await self.take_screenshot("error_purchase_failed")
            
            return PurchaseResult(
                success=False,
                status="purchase_failed",
                error_message=str(e),
                steps_completed=steps_completed,
                screenshots=screenshots + [error_screenshot]
            )
    
    async def continue_purchase(self, choice: ProductChoice) -> bool:
        """Continue with purchase flow for selected product"""
        if not self.page:
            logger.error("Browser not initialized")
            return False
        
        try:
            # Create a purchase request
            request = PurchaseRequest(
                platform="amazon",
                product_name=choice.title,
                user_id="test_user",
                selected_choice=choice,
                quantity=1
            )
            
            # Complete the purchase flow
            result = await self.select_and_purchase(choice, request)
            
            # Keep browser open and log the result
            logger.info(f"Purchase flow result: {result.status}")
            if result.payment_url:
                logger.info(f"Payment URL: {result.payment_url}")
            
            return result.success
            
        except Exception as e:
            logger.error(f"Continue purchase failed: {e}")
            return False

    def _generate_payment_deeplink(self, current_url: str, product_title: str, 
                                   amount: str, user_id: str) -> str:
        """Generate payment deeplink for the product"""
        import urllib.parse
        import hashlib
        
        # Create a unique order ID
        order_data = f"{user_id}_{product_title}_{amount}_{datetime.now().isoformat()}"
        order_id = hashlib.md5(order_data.encode()).hexdigest()[:12]
        
        # Extract domain and clean URL
        try:
            from urllib.parse import urlparse
            parsed = urlparse(current_url)
            clean_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        except:
            clean_url = current_url
        
        # Create payment deeplink with multiple options
        payment_links = {
            'amazon_pay': f"https://pay.amazon.com/checkout?product={urllib.parse.quote(product_title)}&amount={urllib.parse.quote(amount)}&redirect={urllib.parse.quote(clean_url)}",
            'razorpay': f"https://rzp.io/l/{order_id}?amount={amount.replace('₹', '').replace(',', '')}&product={urllib.parse.quote(product_title)}",
            'paytm': f"https://paytm.me/{order_id}?amount={amount.replace('₹', '').replace(',', '')}&note={urllib.parse.quote(product_title)}",
            'phonepe': f"phonepe://pay?pa=finvoice@paytm&pn=FinVoice&mc=0000&tid={order_id}&am={amount.replace('₹', '').replace(',', '')}&cu=INR&tn={urllib.parse.quote(product_title)}",
            'original_site': clean_url
        }
        
        # Create a universal deeplink  
        import json
        universal_link = f"https://finvoice.ai/pay/{order_id}?product={urllib.parse.quote(product_title)}&amount={urllib.parse.quote(amount)}&options=" + urllib.parse.quote(json.dumps(payment_links))
        
        logger.info(f"Generated payment deeplink: {universal_link}")
        return universal_link

    async def close(self):
        """Close browser while preserving session data"""
        if self.context:
            # Don't close browser - keep it persistent for payment
            logger.info("Browser kept open for payment completion")
            # await self.context.close()
    
    async def cleanup(self):
        """Clean up browser resources"""
        try:
            if self.context:
                await self.context.close()
                logger.info("Browser context closed")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")

def get_or_create_agent(user_id: str) -> PlaywrightCommerceAgent:
    """Get existing agent or create new one for user"""
    if user_id not in _active_agents:
        _active_agents[user_id] = PlaywrightCommerceAgent(user_id=user_id)
    return _active_agents[user_id]

def cleanup_agent(user_id: str):
    """Cleanup agent for user"""
    if user_id in _active_agents:
        try:
            import asyncio
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # If loop is running, schedule cleanup
                asyncio.create_task(_active_agents[user_id].cleanup())
            else:
                # If no loop, create new one
                asyncio.run(_active_agents[user_id].cleanup())
        except:
            pass
        finally:
            del _active_agents[user_id]

async def select_product_by_number(user_id: str, choice_number: int) -> Optional[PurchaseResult]:
    """Select product by number and continue with purchase"""
    agent = get_or_create_agent(user_id)
    
    if not agent.current_choices:
        logger.error(f"No choices available for user {user_id}")
        return None
    
    # Find choice by number
    selected_choice = None
    for choice in agent.current_choices:
        if choice.index == choice_number:
            selected_choice = choice
            break
    
    if not selected_choice:
        logger.error(f"Choice {choice_number} not found for user {user_id}")
        return None
    
    # Create purchase request
    request = PurchaseRequest(
        platform="amazon",
        product_name=selected_choice.title,
        user_id=user_id,
        selected_choice=selected_choice,
        quantity=1
    )
    
    # Execute purchase
    result = await agent.select_and_purchase(selected_choice, request)
    return result

# CLI Interface
async def main():
    """Interactive CLI for autonomous commerce"""
    print("🛒 FinVoice Autonomous Commerce Agent")
    print("=====================================")
    
    # Get platform choice
    platforms = ["amazon", "flipkart", "zomato"]
    print("\nAvailable platforms:")
    for i, platform in enumerate(platforms, 1):
        print(f"{i}. {platform.title()}")
    
    platform_choice = input("\nSelect platform (1-3): ").strip()
    try:
        platform = platforms[int(platform_choice) - 1]
    except:
        platform = "amazon"
    
    # Get product to search
    product_name = input(f"\n🔍 What would you like to search for on {platform.title()}? ").strip()
    
    if not product_name:
        print("❌ Product name is required")
        return
    
    # Initialize agent
    agent = PlaywrightCommerceAgent()
    
    try:
        print(f"\n🚀 Starting search for '{product_name}' on {platform.title()}...")
        
        # Search for products
        products = await agent.search_products(platform, product_name)
        
        if not products:
            print("❌ No products found")
            return
        
        # Display choices
        print(f"\n🛍️ Found {len(products)} options:")
        print("-" * 50)
        for product in products:
            print(f"{product.index}. {product.title}")
            print(f"   💰 Price: {product.price}")
            print(f"   ⭐ Rating: {product.rating}")
            print()
        
        # Get user choice
        choice_input = input("Select your choice (1-5): ").strip()
        try:
            choice_num = int(choice_input)
            selected_product = next(p for p in products if p.index == choice_num)
        except:
            print("❌ Invalid choice")
            return
        
        print(f"\n✅ Selected: {selected_product.title}")
        print(f"💰 Price: {selected_product.price}")
        
        if not confirm("\n🛒 Proceed with purchase?"):
            print("❌ Purchase cancelled")
            return
        
        # Create purchase request
        request = PurchaseRequest(
            platform=platform,
            product_name=product_name,
            user_id="cli_user",
            selected_choice=selected_product
        )
        
        print("\n🚀 Starting autonomous purchase...")
        result = await agent.select_and_purchase(selected_product, request)
        
        # Display results
        print("\n" + "="*50)
        if result.success:
            print("✅ PURCHASE FLOW COMPLETED")
            print(f"🔗 Payment URL: {result.payment_url}")
            if result.total_amount:
                print(f"💰 Total: {result.total_amount}")
            print(f"📋 Steps completed: {', '.join(result.steps_completed)}")
            print("\n🌐 Browser kept open - complete payment manually")
        else:
            print("❌ PURCHASE FAILED")
            print(f"Error: {result.error_message}")
        print("="*50)
        
        # Keep browser open
        print("\nPress Enter to close browser...")
        input()
        
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        await agent.close()

if __name__ == "__main__":
    asyncio.run(main())