"""
Autonomous Commerce Agent with Full Selenium Automation
Complete end-to-end purchase flow from login to checkout across all platforms
"""

import os
import json
import time
import logging
import asyncio
import random
from typing import Dict, List, Any, Optional, Tuple
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException
from dataclasses import dataclass
import requests
from urllib.parse import urljoin, urlparse
import re

logger = logging.getLogger(__name__)

@dataclass
class PurchaseRequest:
    """Purchase request with all necessary details"""
    platform: str
    product_name: str
    user_id: str
    max_price: Optional[float] = None
    quantity: int = 1
    delivery_address: Optional[str] = None
    payment_method: Optional[str] = None
    user_credentials: Optional[Dict[str, str]] = None

@dataclass
class PurchaseResult:
    """Result of autonomous purchase attempt"""
    success: bool
    status: str
    order_id: Optional[str] = None
    total_amount: Optional[float] = None
    estimated_delivery: Optional[str] = None
    payment_url: Optional[str] = None
    error_message: Optional[str] = None
    steps_completed: List[str] = None
    screenshots: List[str] = None

class AutonomousCommerceAgent:
    """Fully autonomous commerce agent with complete purchase flow"""
    
    def __init__(self):
        self.driver: Optional[webdriver.Chrome] = None
        self.wait: Optional[WebDriverWait] = None
        self.session_data = {}
        self.screenshots_dir = "screenshots"
        
        # Ensure screenshots directory exists
        os.makedirs(self.screenshots_dir, exist_ok=True)
        
        # Platform-specific configurations
        self.platform_configs = {
            'amazon': {
                'url': 'https://www.amazon.in',
                'search_selectors': [
                    '#twotabsearchtextbox',
                    'input[name="field-keywords"]',
                    '[data-cy="search-input"]'
                ],
                'search_button_selectors': [
                    '#nav-search-submit-button',
                    'input[type="submit"][value="Go"]',
                    '[data-cy="search-submit"]'
                ],
                'product_selectors': [
                    '[data-component-type="s-search-result"]',
                    '.s-result-item',
                    '.sg-col-inner'
                ],
                'login_selectors': {
                    'email': '#ap_email',
                    'password': '#ap_password',
                    'submit': '#signInSubmit'
                }
            },
            'flipkart': {
                'url': 'https://www.flipkart.com',
                'search_selectors': [
                    'input[name="q"]',
                    '._3704LK',
                    '[placeholder="Search for products, brands and more"]'
                ],
                'search_button_selectors': [
                    '._2iLD__',
                    'button[type="submit"]',
                    '.L0Z3Pu'
                ],
                'product_selectors': [
                    '._1AtVbE',
                    '._13oc-S',
                    '[data-id]'
                ],
                'login_selectors': {
                    'email': 'input[class*="r4vIwl BV+Dqf"]',
                    'password': 'input[type="password"]',
                    'submit': 'button[type="submit"]'
                }
            }
        }
        
    def _init_driver(self) -> webdriver.Chrome:
        """Initialize Chrome driver with optimal settings"""
        chrome_options = ChromeOptions()
        
        # Add essential options for automation
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        # User agent to appear more human-like
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        # Set window size
        chrome_options.add_argument('--window-size=1920,1080')
        
        # Optional: Run in headless mode for production
        # chrome_options.add_argument('--headless')
        
        driver = webdriver.Chrome(options=chrome_options)
        
        # Execute script to remove webdriver property
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        self.wait = WebDriverWait(driver, 20)
        return driver
    
    def _take_screenshot(self, step_name: str) -> str:
        """Take screenshot and return filename"""
        if not self.driver:
            return ""
            
        timestamp = int(time.time())
        filename = f"{step_name}_{timestamp}.png"
        filepath = os.path.join(self.screenshots_dir, filename)
        
        try:
            self.driver.save_screenshot(filepath)
            logger.info(f"Screenshot saved: {filepath}")
            return filename
        except Exception as e:
            logger.error(f"Failed to take screenshot: {e}")
            return ""
    
    def _human_type(self, element, text: str, clear: bool = True):
        """Type text like a human with random delays"""
        if clear:
            element.clear()
        
        for char in text:
            element.send_keys(char)
            time.sleep(random.uniform(0.05, 0.15))
    
    def _human_click(self, element):
        """Click element with human-like behavior"""
        # Small random delay before clicking
        time.sleep(random.uniform(0.5, 1.0))
        
        # Move to element first
        ActionChains(self.driver).move_to_element(element).pause(random.uniform(0.2, 0.5)).click().perform()
    
    def _find_element_by_selectors(self, selectors: List[str], timeout: int = 10) -> Optional[Any]:
        """Try multiple selectors until one works"""
        for selector in selectors:
            try:
                element = WebDriverWait(self.driver, timeout).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                )
                return element
            except TimeoutException:
                continue
        return None
    
    async def search_and_get_choices(self, product_name: str, platform: str) -> List[dict]:
        """Search for product and return choices for user selection"""
        choices = []
        
        try:
            # Initialize driver for search
            self.driver = self._init_driver()
            
            config = self.platform_configs.get(platform.lower())
            if not config:
                return []
            
            # Navigate to platform
            self.driver.get(config['url'])
            await asyncio.sleep(2)
            
            # Search for product
            search_success = await self._search_product(config, product_name)
            if not search_success:
                return []
            
            await asyncio.sleep(3)  # Wait for results to load
            
            # Extract product choices from search results
            try:
                if platform.lower() == 'amazon':
                    # Amazon product extraction
                    products = self.driver.find_elements(By.CSS_SELECTOR, '[data-component-type="s-search-result"]')[:5]
                    
                    for i, product in enumerate(products):
                        try:
                            # Extract title
                            title_elem = product.find_element(By.CSS_SELECTOR, 'h2 a span, .a-link-normal .a-text-normal')
                            title = title_elem.text.strip()
                            
                            # Extract price
                            price = "Price not found"
                            price_selectors = ['.a-price-whole', '.a-price .a-offscreen', '.a-price-symbol']
                            for selector in price_selectors:
                                try:
                                    price_elem = product.find_element(By.CSS_SELECTOR, selector)
                                    price = price_elem.text.strip()
                                    break
                                except:
                                    continue
                            
                            # Extract rating
                            rating = "No rating"
                            try:
                                rating_elem = product.find_element(By.CSS_SELECTOR, '.a-icon-alt')
                                rating = rating_elem.get_attribute('innerHTML').split()[0] if rating_elem else "No rating"
                            except:
                                pass
                            
                            # Extract product URL
                            url = ""
                            try:
                                url_elem = product.find_element(By.CSS_SELECTOR, 'h2 a')
                                url = url_elem.get_attribute('href')
                            except:
                                pass
                            
                            if title and len(title) > 10:  # Only include products with meaningful titles
                                choices.append({
                                    'index': i + 1,
                                    'title': title[:100] + "..." if len(title) > 100 else title,
                                    'price': price,
                                    'rating': rating,
                                    'url': url,
                                    'element_index': i
                                })
                        except Exception as e:
                            logger.warning(f"Error extracting product {i}: {e}")
                            continue
                
                elif platform.lower() == 'flipkart':
                    # Flipkart product extraction
                    products = self.driver.find_elements(By.CSS_SELECTOR, '._1AtVbE')[:5]
                    
                    for i, product in enumerate(products):
                        try:
                            title_elem = product.find_element(By.CSS_SELECTOR, '._4rR01T')
                            title = title_elem.text.strip()
                            
                            price = "Price not found"
                            try:
                                price_elem = product.find_element(By.CSS_SELECTOR, '._30jeq3')
                                price = price_elem.text.strip()
                            except:
                                pass
                            
                            rating = "No rating"
                            try:
                                rating_elem = product.find_element(By.CSS_SELECTOR, '._3LWZlK')
                                rating = rating_elem.text.strip()
                            except:
                                pass
                            
                            url = ""
                            try:
                                url_elem = product.find_element(By.CSS_SELECTOR, '._1fQZEK')
                                url = url_elem.get_attribute('href')
                            except:
                                pass
                            
                            if title and len(title) > 10:
                                choices.append({
                                    'index': i + 1,
                                    'title': title[:100] + "..." if len(title) > 100 else title,
                                    'price': price,
                                    'rating': rating,
                                    'url': url,
                                    'element_index': i
                                })
                        except Exception as e:
                            logger.warning(f"Error extracting Flipkart product {i}: {e}")
                            continue
            
            except Exception as e:
                logger.error(f"Error extracting product choices: {e}")
            
            # Take screenshot of search results
            self._take_screenshot("search_results_for_choice")
            
        except Exception as e:
            logger.error(f"Error in search_and_get_choices: {e}")
        
        finally:
            if self.driver:
                try:
                    self.driver.quit()
                except:
                    pass
                self.driver = None
        
        return choices

    async def autonomous_purchase(self, request: PurchaseRequest) -> PurchaseResult:
        """Complete autonomous purchase flow"""
        steps_completed = []
        screenshots = []
        
        try:
            # Initialize driver
            self.driver = self._init_driver()
            logger.info(f"🚀 Starting autonomous purchase for {request.product_name} on {request.platform}")
            
            # Step 1: Navigate to platform
            config = self.platform_configs.get(request.platform.lower())
            if not config:
                return PurchaseResult(
                    success=False,
                    status="unsupported_platform",
                    error_message=f"Platform {request.platform} not supported",
                    steps_completed=steps_completed
                )
            
            self.driver.get(config['url'])
            steps_completed.append("navigated_to_platform")
            screenshots.append(self._take_screenshot("01_platform_loaded"))
            
            # Step 2: Handle login if credentials provided
            if request.user_credentials:
                login_success = await self._handle_login(config, request.user_credentials)
                if login_success:
                    steps_completed.append("login_completed")
                    screenshots.append(self._take_screenshot("02_logged_in"))
                else:
                    steps_completed.append("login_attempted")
                    logger.warning("Login failed, continuing without login")
            
            # Step 3: Search for product
            search_success = await self._search_product(config, request.product_name)
            if not search_success:
                return PurchaseResult(
                    success=False,
                    status="search_failed",
                    error_message=f"Could not search for {request.product_name}",
                    steps_completed=steps_completed,
                    screenshots=screenshots
                )
            
            steps_completed.append("product_searched")
            screenshots.append(self._take_screenshot("03_search_results"))
            
            # Step 4: Select best product
            product_selected = await self._select_product(config, request)
            if not product_selected:
                return PurchaseResult(
                    success=False,
                    status="product_selection_failed",
                    error_message="Could not select suitable product",
                    steps_completed=steps_completed,
                    screenshots=screenshots
                )
            
            steps_completed.append("product_selected")
            screenshots.append(self._take_screenshot("04_product_selected"))
            
            # Step 5: Add to cart
            cart_success = await self._add_to_cart(config, request.quantity)
            if not cart_success:
                return PurchaseResult(
                    success=False,
                    status="add_to_cart_failed",
                    error_message="Could not add product to cart",
                    steps_completed=steps_completed,
                    screenshots=screenshots
                )
            
            steps_completed.append("added_to_cart")
            screenshots.append(self._take_screenshot("05_added_to_cart"))
            
            # Step 6: Proceed to checkout
            checkout_url = await self._proceed_to_checkout(config)
            if not checkout_url:
                return PurchaseResult(
                    success=False,
                    status="checkout_failed",
                    error_message="Could not proceed to checkout",
                    steps_completed=steps_completed,
                    screenshots=screenshots
                )
            
            steps_completed.append("checkout_initiated")
            screenshots.append(self._take_screenshot("06_checkout_page"))
            
            # Step 7: Fill delivery details if provided
            if request.delivery_address:
                address_filled = await self._fill_delivery_address(config, request.delivery_address)
                if address_filled:
                    steps_completed.append("delivery_address_filled")
                    screenshots.append(self._take_screenshot("07_address_filled"))
            
            # Step 8: Get final payment URL and order summary
            payment_url, order_details = await self._get_payment_info(config)
            
            steps_completed.append("reached_payment")
            screenshots.append(self._take_screenshot("08_payment_page"))
            
            # Success! Return payment URL for user to complete
            return PurchaseResult(
                success=True,
                status="ready_for_payment",
                payment_url=payment_url or self.driver.current_url,
                total_amount=order_details.get('total_amount'),
                estimated_delivery=order_details.get('delivery_date'),
                steps_completed=steps_completed,
                screenshots=screenshots
            )
            
        except Exception as e:
            logger.error(f"Autonomous purchase failed: {e}")
            if self.driver:
                screenshots.append(self._take_screenshot("error_state"))
            
            return PurchaseResult(
                success=False,
                status="automation_error",
                error_message=str(e),
                steps_completed=steps_completed,
                screenshots=screenshots
            )
        
        finally:
            if self.driver:
                # Keep browser open for user to complete payment
                logger.info("🎯 Browser kept open for payment completion")
                # Optional: Save session for continuation
                self._save_session()
    
    async def _handle_login(self, config: Dict, credentials: Dict[str, str]) -> bool:
        """Handle platform login"""
        try:
            # Look for login link/button
            login_buttons = [
                'a[href*="signin"]',
                'a[href*="login"]',
                '[data-cy="login"]',
                '.nav-line-1:contains("Hello")',
                'span:contains("Login")'
            ]
            
            login_element = self._find_element_by_selectors(login_buttons, timeout=5)
            if login_element:
                self._human_click(login_element)
                time.sleep(2)
            
            # Fill email
            email_field = self._find_element_by_selectors([config['login_selectors']['email']])
            if email_field:
                self._human_type(email_field, credentials.get('email', ''))
                
                # Some platforms require clicking continue after email
                continue_buttons = ['#continue', 'input[type="submit"]', 'button:contains("Continue")']
                continue_btn = self._find_element_by_selectors(continue_buttons, timeout=2)
                if continue_btn:
                    self._human_click(continue_btn)
                    time.sleep(2)
            
            # Fill password
            password_field = self._find_element_by_selectors([config['login_selectors']['password']])
            if password_field:
                self._human_type(password_field, credentials.get('password', ''))
                
                # Submit login
                submit_button = self._find_element_by_selectors([config['login_selectors']['submit']])
                if submit_button:
                    self._human_click(submit_button)
                    time.sleep(3)
                    
                    # Check if login was successful
                    success_indicators = [
                        '[data-cy="user-menu"]',
                        '.nav-line-1:contains("Hello")',
                        'span:contains("Account")',
                        '[href*="account"]'
                    ]
                    
                    for indicator in success_indicators:
                        try:
                            self.driver.find_element(By.CSS_SELECTOR, indicator)
                            return True
                        except NoSuchElementException:
                            continue
            
            return False
            
        except Exception as e:
            logger.error(f"Login failed: {e}")
            return False
    
    async def _search_product(self, config: Dict, product_name: str) -> bool:
        """Search for product on platform"""
        try:
            # Find search box
            search_box = self._find_element_by_selectors(config['search_selectors'])
            if not search_box:
                return False
            
            # Type product name
            self._human_type(search_box, product_name)
            
            # Click search button or press Enter
            search_button = self._find_element_by_selectors(config['search_button_selectors'], timeout=2)
            if search_button:
                self._human_click(search_button)
            else:
                search_box.send_keys(Keys.RETURN)
            
            # Wait for results to load
            time.sleep(3)
            
            # Check if we have search results
            results = self._find_element_by_selectors(config['product_selectors'], timeout=10)
            return results is not None
            
        except Exception as e:
            logger.error(f"Product search failed: {e}")
            return False
    
    async def _select_product(self, config: Dict, request: PurchaseRequest) -> bool:
        """Select the best matching product"""
        try:
            # Get all product elements
            products = self.driver.find_elements(By.CSS_SELECTOR, config['product_selectors'][0])
            
            if not products:
                return False
            
            # Analyze products and select best match
            best_product = None
            best_score = 0
            
            for i, product in enumerate(products[:5]):  # Check first 5 products
                try:
                    # Get product text content
                    product_text = product.text.lower()
                    product_name_lower = request.product_name.lower()
                    
                    # Simple scoring based on keyword matches
                    score = 0
                    keywords = product_name_lower.split()
                    for keyword in keywords:
                        if keyword in product_text:
                            score += 1
                    
                    # Bonus for exact matches
                    if product_name_lower in product_text:
                        score += 5
                    
                    # Check price if max_price is specified
                    if request.max_price:
                        price_match = re.search(r'₹[\d,]+', product_text)
                        if price_match:
                            price_str = price_match.group().replace('₹', '').replace(',', '')
                            try:
                                price = float(price_str)
                                if price <= request.max_price:
                                    score += 2
                                else:
                                    score -= 3  # Penalty for exceeding budget
                            except ValueError:
                                pass
                    
                    if score > best_score:
                        best_score = score
                        best_product = product
                        
                except Exception as e:
                    logger.debug(f"Error analyzing product {i}: {e}")
                    continue
            
            if best_product:
                # Click on the best product
                self._human_click(best_product)
                time.sleep(2)
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Product selection failed: {e}")
            return False
    
    async def _add_to_cart(self, config: Dict, quantity: int) -> bool:
        """Add product to cart"""
        try:
            # Common add-to-cart button selectors
            add_to_cart_selectors = [
                '#add-to-cart-button',
                'button[name="submit.add-to-cart"]',
                '._2KpZ6l',
                'button:contains("Add to Cart")',
                'button:contains("Add to Bag")',
                '[data-cy="add-to-cart"]',
                '.a-button-input[aria-labelledby="submit.add-to-cart-announce"]'
            ]
            
            # Set quantity if more than 1
            if quantity > 1:
                quantity_selectors = [
                    '#quantity',
                    'select[name="quantity"]',
                    '[data-cy="quantity-selector"]'
                ]
                
                quantity_dropdown = self._find_element_by_selectors(quantity_selectors, timeout=3)
                if quantity_dropdown:
                    quantity_dropdown.click()
                    time.sleep(0.5)
                    # Select quantity option
                    quantity_option = self.driver.find_element(By.CSS_SELECTOR, f'option[value="{quantity}"]')
                    if quantity_option:
                        quantity_option.click()
            
            # Click add to cart
            add_to_cart_btn = self._find_element_by_selectors(add_to_cart_selectors)
            if add_to_cart_btn:
                self._human_click(add_to_cart_btn)
                time.sleep(2)
                
                # Handle any popups or confirmation dialogs
                popup_close_selectors = [
                    '.a-button-close',
                    '[aria-label="Close"]',
                    'button:contains("Close")',
                    '.close'
                ]
                
                popup_close = self._find_element_by_selectors(popup_close_selectors, timeout=2)
                if popup_close:
                    self._human_click(popup_close)
                
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Add to cart failed: {e}")
            return False
    
    async def _proceed_to_checkout(self, config: Dict) -> Optional[str]:
        """Proceed to checkout page"""
        try:
            # Go to cart first if not already there
            cart_selectors = [
                '#nav-cart',
                'a[href*="cart"]',
                '[data-cy="cart-icon"]',
                '.nav-cart-icon'
            ]
            
            cart_icon = self._find_element_by_selectors(cart_selectors, timeout=5)
            if cart_icon:
                self._human_click(cart_icon)
                time.sleep(2)
            
            # Click checkout/proceed to buy
            checkout_selectors = [
                'input[name="proceedToRetailCheckout"]',
                '#sc-buy-box-ptc-button',
                'button:contains("Proceed to Buy")',
                'button:contains("Checkout")',
                '._2KpZ6l',
                '[data-cy="checkout-button"]'
            ]
            
            checkout_btn = self._find_element_by_selectors(checkout_selectors)
            if checkout_btn:
                self._human_click(checkout_btn)
                time.sleep(3)
                return self.driver.current_url
            
            return None
            
        except Exception as e:
            logger.error(f"Checkout failed: {e}")
            return None
    
    async def _fill_delivery_address(self, config: Dict, address: str) -> bool:
        """Fill delivery address if required"""
        try:
            # Common address field selectors
            address_selectors = [
                'input[name="address1"]',
                'textarea[name="address"]',
                '#address-ui-widgets-enterAddressLine1',
                '[data-cy="address-field"]'
            ]
            
            address_field = self._find_element_by_selectors(address_selectors, timeout=5)
            if address_field:
                self._human_type(address_field, address)
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Address filling failed: {e}")
            return False
    
    async def _get_payment_info(self, config: Dict) -> Tuple[Optional[str], Dict[str, Any]]:
        """Extract payment information and order details"""
        try:
            order_details = {}
            
            # Extract total amount
            price_selectors = [
                '.grand-total-price',
                '#subtotals-marketplace-table .a-offscreen',
                '.a-size-medium.a-color-price',
                '[data-cy="order-total"]'
            ]
            
            for selector in price_selectors:
                try:
                    price_element = self.driver.find_element(By.CSS_SELECTOR, selector)
                    price_text = price_element.text
                    price_match = re.search(r'₹[\d,\.]+', price_text)
                    if price_match:
                        price_str = price_match.group().replace('₹', '').replace(',', '')
                        order_details['total_amount'] = float(price_str)
                        break
                except NoSuchElementException:
                    continue
            
            # Extract delivery date
            delivery_selectors = [
                '[data-cy="delivery-date"]',
                '.a-color-success',
                'span:contains("Delivery")'
            ]
            
            for selector in delivery_selectors:
                try:
                    delivery_element = self.driver.find_element(By.CSS_SELECTOR, selector)
                    delivery_text = delivery_element.text
                    if 'delivery' in delivery_text.lower():
                        order_details['delivery_date'] = delivery_text
                        break
                except NoSuchElementException:
                    continue
            
            # Return current URL as payment URL
            return self.driver.current_url, order_details
            
        except Exception as e:
            logger.error(f"Payment info extraction failed: {e}")
            return None, {}
    
    def _save_session(self):
        """Save browser session for continuation"""
        try:
            if self.driver:
                cookies = self.driver.get_cookies()
                self.session_data = {
                    'cookies': cookies,
                    'current_url': self.driver.current_url,
                    'timestamp': time.time()
                }
                logger.info("Session saved for continuation")
        except Exception as e:
            logger.error(f"Session save failed: {e}")
    
    def cleanup(self):
        """Clean up resources"""
        if self.driver:
            # Don't quit driver immediately - let user complete payment
            # self.driver.quit()
            pass

# Global agent instance
commerce_agent: Optional[AutonomousCommerceAgent] = None

def get_commerce_agent() -> AutonomousCommerceAgent:
    """Get global commerce agent instance"""
    global commerce_agent
    if commerce_agent is None:
        commerce_agent = AutonomousCommerceAgent()
    return commerce_agent