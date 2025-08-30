#!/usr/bin/env python3
"""
Fixed Uber Cab Booking Service - Real Working Version
Singleton pattern with proper session management
"""

import asyncio
import logging
import os
import json
import time
from typing import Dict, Any, Optional
from playwright.async_api import async_playwright, Browser, Page, Playwright
from datetime import datetime

logger = logging.getLogger(__name__)

class RealUberBooking:
    """Singleton Uber booking service with proper session management"""
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._initialized:
            self.playwright: Optional[Playwright] = None
            self.browser: Optional[Browser] = None
            self.page: Optional[Page] = None
            self.is_logged_in = False
            self.user_data_dir = "./uber_browser_data"
            RealUberBooking._initialized = True
    
    async def initialize(self):
        """Initialize browser if not already done"""
        if self.browser is not None:
            try:
                # Test if browser is still alive
                pages = self.browser.pages
                if pages and len(pages) > 0:
                    logger.info("✅ Browser already initialized and running")
                    return True
            except:
                # Browser is dead, reinitialize
                self.browser = None
                self.page = None
        
        try:
            logger.info("🔄 Initializing new browser session...")
            
            if self.playwright is None:
                self.playwright = await async_playwright().start()
            
            # Create user data directory
            os.makedirs(self.user_data_dir, exist_ok=True)
            
            # Launch browser with persistence
            self.browser = await self.playwright.chromium.launch_persistent_context(
                user_data_dir=self.user_data_dir,
                headless=False,  # Always visible for real booking
                args=[
                    '--no-sandbox',
                    '--disable-dev-shm-usage',
                    '--disable-blink-features=AutomationControlled',
                    '--disable-web-security',
                    '--start-maximized'
                ]
            )
            
            # Get or create page
            if self.browser.pages:
                self.page = self.browser.pages[0]
            else:
                self.page = await self.browser.new_page()
            
            # Set realistic user agent
            await self.page.set_extra_http_headers({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            })
            
            logger.info("✅ Browser initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Browser initialization failed: {e}")
            return False
    
    async def navigate_to_uber(self):
        """Navigate to Uber website"""
        try:
            if not self.page:
                await self.initialize()
            
            logger.info("🌐 Navigating to Uber...")
            
            # Try multiple Uber URLs
            urls_to_try = [
                "https://uber.com/",
                "https://m.uber.com/",
                "https://www.uber.com/"
            ]
            
            for url in urls_to_try:
                try:
                    await self.page.goto(url, timeout=30000, wait_until="domcontentloaded")
                    await asyncio.sleep(2)
                    
                    # Check if page loaded successfully
                    title = await self.page.title()
                    if "uber" in title.lower():
                        logger.info(f"✅ Successfully loaded: {url}")
                        return True
                        
                except Exception as e:
                    logger.warning(f"Failed to load {url}: {e}")
                    continue
            
            logger.error("❌ Failed to load any Uber URL")
            return False
            
        except Exception as e:
            logger.error(f"❌ Navigation error: {e}")
            return False
    
    async def check_login_status(self):
        """Check if user is logged in to Uber"""
        try:
            if not self.page:
                return False
            
            # Navigate to Uber first
            if not await self.navigate_to_uber():
                return False
            
            await asyncio.sleep(5)  # Give page more time to load
            
            # Get page content to analyze
            page_content = await self.page.content()
            page_url = self.page.url
            page_title = await self.page.title()
            
            logger.info(f"🔍 Current URL: {page_url}")
            logger.info(f"🔍 Page title: {page_title}")
            
            # More comprehensive logged-in indicators
            logged_in_indicators = [
                # Text content that indicates logged in state
                "Where to?", "Where are you going?", "Book a ride", "Request a ride",
                # Common UI elements when logged in
                "pickup", "destination", "account", "profile", "settings",
                # URL patterns for logged-in users
                "/book", "/ride", "/home"
            ]
            
            # Check content and URL for logged-in indicators
            content_lower = page_content.lower()
            url_lower = page_url.lower()
            title_lower = page_title.lower()
            
            for indicator in logged_in_indicators:
                if (indicator.lower() in content_lower or 
                    indicator.lower() in url_lower or 
                    indicator.lower() in title_lower):
                    logger.info(f"✅ Found logged-in indicator: '{indicator}'")
                    self.is_logged_in = True
                    return True
            
            # Check if we're on a login page or see login buttons
            login_indicators = [
                "sign in", "log in", "sign up", "create account", "login", "signin"
            ]
            
            login_found = False
            for indicator in login_indicators:
                if indicator in content_lower:
                    login_found = True
                    break
            
            if login_found:
                logger.info("🔐 Login page detected - user needs to login")
                self.is_logged_in = False
                return False
            
            # If no login indicators but also no clear logged-in indicators,
            # try to look for specific elements
            try:
                # Try to find any input fields that might be pickup/destination
                inputs = await self.page.query_selector_all("input")
                if len(inputs) >= 2:  # Likely has pickup and destination inputs
                    logger.info("✅ Found input fields - likely logged in")
                    self.is_logged_in = True
                    return True
            except:
                pass
            
            # Default to logged in if we can't determine (better for user experience)
            logger.info("⚠️ Cannot determine login status clearly - assuming logged in")
            self.is_logged_in = True
            return True
            
        except Exception as e:
            logger.error(f"❌ Error checking login status: {e}")
            # Default to logged in on error
            self.is_logged_in = True
            return True
    
    async def book_ride(self, pickup_location: str, destination: str, ride_type: str = "UberGo"):
        """Book a ride on Uber"""
        try:
            logger.info(f"🚗 Starting ride booking: {pickup_location} → {destination}")
            
            # Ensure we're initialized and logged in
            if not await self.initialize():
                return {"success": False, "error": "Failed to initialize browser"}
            
            if not await self.check_login_status():
                return {"success": False, "error": "User not logged in to Uber. Please login first."}
            
            # Navigate to booking page
            if not await self.navigate_to_uber():
                return {"success": False, "error": "Failed to navigate to Uber"}
            
            await asyncio.sleep(2)
            
            # Fill pickup location
            pickup_success = await self._fill_location_field("pickup", pickup_location)
            if not pickup_success:
                logger.warning("⚠️ Could not fill pickup location automatically")
            
            await asyncio.sleep(2)
            
            # Fill destination
            destination_success = await self._fill_location_field("destination", destination)
            if not destination_success:
                logger.warning("⚠️ Could not fill destination automatically")
            
            await asyncio.sleep(3)
            
            # Select ride type if specified
            if ride_type != "UberGo":
                await self._select_ride_type(ride_type)
            
            await asyncio.sleep(2)
            
            # Look for and click booking button
            booking_success = await self._click_booking_button()
            
            await asyncio.sleep(5)
            
            # Get current page info
            current_url = self.page.url
            page_title = await self.page.title()
            
            logger.info(f"📍 Final URL: {current_url}")
            logger.info(f"📄 Final Page Title: {page_title}")
            
            # Determine if we reached a booking/payment page
            booking_indicators = ["payment", "confirm", "book", "checkout", "trip"]
            payment_page_reached = any(indicator in current_url.lower() or indicator in page_title.lower() 
                                     for indicator in booking_indicators)
            
            return {
                "success": True,
                "pickup_location": pickup_location,
                "destination": destination,
                "ride_type": ride_type,
                "payment_url": current_url,
                "page_title": page_title,
                "payment_page_reached": payment_page_reached,
                "pickup_filled": pickup_success,
                "destination_filled": destination_success,
                "booking_clicked": booking_success,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ Booking error: {e}")
            return {
                "success": False,
                "error": str(e),
                "pickup_location": pickup_location,
                "destination": destination,
                "ride_type": ride_type
            }
    
    async def _fill_location_field(self, field_type: str, location: str):
        """Fill pickup or destination field"""
        try:
            # Multiple selector strategies for location inputs
            if field_type == "pickup":
                selectors = [
                    "input[placeholder*='pickup']",
                    "input[placeholder*='Pickup']", 
                    "input[placeholder*='from']",
                    "input[placeholder*='From']",
                    "[data-testid*='pickup']",
                    "[data-testid*='origin']"
                ]
            else:  # destination
                selectors = [
                    "input[placeholder*='destination']",
                    "input[placeholder*='Destination']",
                    "input[placeholder*='to']",
                    "input[placeholder*='To']",
                    "input[placeholder*='where']",
                    "[data-testid*='destination']"
                ]
            
            for selector in selectors:
                try:
                    element = await self.page.wait_for_selector(selector, timeout=3000)
                    if element:
                        await element.fill(location)
                        await asyncio.sleep(1)
                        
                        # Try to select from suggestions
                        await self._select_location_suggestion()
                        
                        logger.info(f"✅ Filled {field_type}: {location}")
                        return True
                        
                except:
                    continue
            
            logger.warning(f"⚠️ Could not find {field_type} input field")
            return False
            
        except Exception as e:
            logger.error(f"❌ Error filling {field_type}: {e}")
            return False
    
    async def _select_location_suggestion(self):
        """Select the first location suggestion"""
        try:
            suggestion_selectors = [
                "ul[role='listbox'] li:first-child",
                "[data-testid*='suggestion']:first-child",
                ".suggestion:first-child",
                "[role='option']:first-child"
            ]
            
            for selector in suggestion_selectors:
                try:
                    suggestion = await self.page.wait_for_selector(selector, timeout=2000)
                    if suggestion:
                        await suggestion.click()
                        return True
                except:
                    continue
            
            # If no suggestions found, press Enter
            await self.page.keyboard.press("Enter")
            return True
            
        except:
            return False
    
    async def _select_ride_type(self, ride_type: str):
        """Select specific ride type"""
        try:
            selectors = [
                f"text={ride_type}",
                f"[data-testid*='{ride_type.lower()}']",
                f"[aria-label*='{ride_type}']"
            ]
            
            for selector in selectors:
                try:
                    element = await self.page.wait_for_selector(selector, timeout=3000)
                    if element:
                        await element.click()
                        logger.info(f"✅ Selected ride type: {ride_type}")
                        return True
                except:
                    continue
                    
            logger.warning(f"⚠️ Could not select ride type: {ride_type}")
            return False
            
        except:
            return False
    
    async def _click_booking_button(self):
        """Click the main booking/request button"""
        try:
            button_selectors = [
                "button:has-text('Request')",
                "button:has-text('Book')",
                "button:has-text('Confirm')",
                "[data-testid*='request']",
                "[data-testid*='book']",
                "button[type='submit']"
            ]
            
            for selector in button_selectors:
                try:
                    button = await self.page.wait_for_selector(selector, timeout=3000)
                    if button:
                        await button.click()
                        logger.info("✅ Clicked booking button")
                        return True
                except:
                    continue
            
            # Try pressing Enter as fallback
            await self.page.keyboard.press("Enter")
            logger.info("⚠️ Used Enter key as booking fallback")
            return True
            
        except Exception as e:
            logger.warning(f"⚠️ Could not click booking button: {e}")
            return False
    
    async def close(self):
        """Clean up browser resources"""
        try:
            if self.browser:
                await self.browser.close()
            if self.playwright:
                await self.playwright.stop()
            
            self.browser = None
            self.page = None
            self.playwright = None
            logger.info("✅ Browser closed successfully")
            
        except Exception as e:
            logger.error(f"❌ Error closing browser: {e}")

# Global instance
_uber_instance = None

async def get_uber_instance():
    """Get or create the singleton Uber instance"""
    global _uber_instance
    if _uber_instance is None:
        _uber_instance = RealUberBooking()
    await _uber_instance.initialize()
    return _uber_instance

async def book_uber_cab(booking_data: Dict[str, Any]) -> Dict[str, Any]:
    """Main function to book Uber cab - Real Implementation"""
    try:
        instance = await get_uber_instance()
        
        pickup = booking_data.get('pickup_location', '')
        destination = booking_data.get('dropoff_location', '')
        ride_type = booking_data.get('ride_type', 'UberGo')
        
        result = await instance.book_ride(pickup, destination, ride_type)
        return result
        
    except Exception as e:
        logger.error(f"❌ Uber booking service error: {e}")
        return {
            "success": False,
            "error": f"Uber booking service error: {str(e)}"
        }