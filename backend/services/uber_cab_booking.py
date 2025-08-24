#!/usr/bin/env python3
"""
Uber Cab Booking Service - Demo Version
Persistent headless browser with direct variable mapping
"""

import asyncio
import logging
from typing import Dict, Any, Optional
from playwright.async_api import async_playwright, Browser, Page
import os
import json
from datetime import datetime

logger = logging.getLogger(__name__)

class UberCabBooking:
    def __init__(self):
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.is_logged_in = False
        self.user_data_dir = "./uber_browser_data"
        
    async def initialize_browser(self):
        """Initialize persistent browser session"""
        try:
            self.playwright = await async_playwright().start()
            
            # Create user data directory for persistent session
            os.makedirs(self.user_data_dir, exist_ok=True)
            
            self.browser = await self.playwright.chromium.launch_persistent_context(
                user_data_dir=self.user_data_dir,
                headless=False,  # Visible browser for testing
                args=[
                    '--no-sandbox',
                    '--disable-dev-shm-usage',
                    '--disable-blink-features=AutomationControlled',
                    '--disable-web-security',
                    '--disable-features=VizDisplayCompositor'
                ]
            )
            
            self.page = self.browser.pages[0] if self.browser.pages else await self.browser.new_page()
            
            # Set user agent to avoid detection
            await self.page.set_extra_http_headers({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            })
            
            logger.info("✅ Browser initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Browser initialization failed: {e}")
            return False
    
    async def check_login_status(self):
        """Check if already logged in to Uber"""
        try:
            await self.page.goto("https://m.uber.com/", wait_until="networkidle")
            await asyncio.sleep(3)
            
            # Check for login indicators
            login_indicators = [
                "//button[contains(text(), 'Sign in')]",
                "//a[contains(text(), 'Sign in')]",
                "//div[contains(text(), 'Sign in')]",
                "//span[contains(text(), 'Sign in')]"
            ]
            
            for indicator in login_indicators:
                try:
                    element = await self.page.wait_for_selector(indicator, timeout=2000)
                    if element:
                        self.is_logged_in = False
                        logger.info("🔐 Not logged in to Uber")
                        return False
                except:
                    continue
            
            # If no login indicators found, assume logged in
            self.is_logged_in = True
            logger.info("✅ Already logged in to Uber")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error checking login status: {e}")
            return False
    
    async def login_to_uber(self, email: str, password: str):
        """Login to Uber account"""
        try:
            if self.is_logged_in:
                logger.info("✅ Already logged in, skipping login")
                return True
            
            await self.page.goto("https://m.uber.com/", wait_until="networkidle")
            await asyncio.sleep(3)
            
            # Click sign in button
            sign_in_selectors = [
                "//button[contains(text(), 'Sign in')]",
                "//a[contains(text(), 'Sign in')]",
                "//div[contains(text(), 'Sign in')]",
                "//span[contains(text(), 'Sign in')]"
            ]
            
            for selector in sign_in_selectors:
                try:
                    sign_in_btn = await self.page.wait_for_selector(selector, timeout=3000)
                    if sign_in_btn:
                        await sign_in_btn.click()
                        break
                except:
                    continue
            
            await asyncio.sleep(2)
            
            # Enter email
            email_selectors = [
                "input[type='email']",
                "input[name='email']",
                "input[placeholder*='email']",
                "input[placeholder*='Email']"
            ]
            
            for selector in email_selectors:
                try:
                    email_input = await self.page.wait_for_selector(selector, timeout=3000)
                    if email_input:
                        await email_input.fill(email)
                        break
                except:
                    continue
            
            await asyncio.sleep(1)
            
            # Enter password
            password_selectors = [
                "input[type='password']",
                "input[name='password']",
                "input[placeholder*='password']",
                "input[placeholder*='Password']"
            ]
            
            for selector in password_selectors:
                try:
                    password_input = await self.page.wait_for_selector(selector, timeout=3000)
                    if password_input:
                        await password_input.fill(password)
                        break
                except:
                    continue
            
            await asyncio.sleep(1)
            
            # Click login button
            login_selectors = [
                "button[type='submit']",
                "//button[contains(text(), 'Sign in')]",
                "//button[contains(text(), 'Log in')]",
                "//button[contains(text(), 'Continue')]"
            ]
            
            for selector in login_selectors:
                try:
                    login_btn = await self.page.wait_for_selector(selector, timeout=3000)
                    if login_btn:
                        await login_btn.click()
                        break
                except:
                    continue
            
            # Wait for login to complete
            await asyncio.sleep(5)
            
            # Check if login was successful
            self.is_logged_in = await self.check_login_status()
            
            if self.is_logged_in:
                logger.info("✅ Successfully logged in to Uber")
                return True
            else:
                logger.error("❌ Login failed")
                return False
                
        except Exception as e:
            logger.error(f"❌ Login error: {e}")
            return False
    
    async def book_cab(self, booking_data: Dict[str, Any]) -> Dict[str, Any]:
        """Book a cab with the provided data"""
        try:
            if not self.is_logged_in:
                logger.error("❌ Not logged in to Uber")
                return {"success": False, "error": "Not logged in"}
            
            # Navigate to Uber
            await self.page.goto("https://m.uber.com/", wait_until="networkidle")
            await asyncio.sleep(3)
            
            # Extract booking parameters
            pickup_location = booking_data.get('pickup_location', '')
            dropoff_location = booking_data.get('dropoff_location', '')
            ride_type = booking_data.get('ride_type', 'UberGo')  # Default to UberGo
            payment_method = booking_data.get('payment_method', 'Default')
            
            logger.info(f"🚗 Booking cab: {pickup_location} → {dropoff_location} ({ride_type}, {payment_method})")
            
            # Fill pickup location
            pickup_selectors = [
                "input[placeholder*='pickup']",
                "input[placeholder*='Pickup']",
                "input[placeholder*='from']",
                "input[placeholder*='From']",
                "input[data-testid*='pickup']",
                "input[name*='pickup']"
            ]
            
            pickup_filled = False
            for selector in pickup_selectors:
                try:
                    pickup_input = await self.page.wait_for_selector(selector, timeout=3000)
                    if pickup_input:
                        await pickup_input.fill(pickup_location)
                        await asyncio.sleep(2)
                        
                        # Select first suggestion
                        suggestion_selectors = [
                            "//div[contains(@class, 'suggestion')]",
                            "//div[contains(@class, 'option')]",
                            "//li[contains(@class, 'suggestion')]",
                            "//div[contains(@class, 'autocomplete')]//div"
                        ]
                        
                        for sugg_selector in suggestion_selectors:
                            try:
                                suggestion = await self.page.wait_for_selector(sugg_selector, timeout=2000)
                                if suggestion:
                                    await suggestion.click()
                                    pickup_filled = True
                                    break
                            except:
                                continue
                        
                        if pickup_filled:
                            break
                except:
                    continue
            
            if not pickup_filled:
                logger.warning("⚠️ Could not fill pickup location, continuing...")
            
            await asyncio.sleep(2)
            
            # Fill dropoff location
            dropoff_selectors = [
                "input[placeholder*='destination']",
                "input[placeholder*='Destination']",
                "input[placeholder*='to']",
                "input[placeholder*='To']",
                "input[data-testid*='destination']",
                "input[name*='destination']"
            ]
            
            dropoff_filled = False
            for selector in dropoff_selectors:
                try:
                    dropoff_input = await self.page.wait_for_selector(selector, timeout=3000)
                    if dropoff_input:
                        await dropoff_input.fill(dropoff_location)
                        await asyncio.sleep(2)
                        
                        # Select first suggestion
                        suggestion_selectors = [
                            "//div[contains(@class, 'suggestion')]",
                            "//div[contains(@class, 'option')]",
                            "//li[contains(@class, 'suggestion')]",
                            "//div[contains(@class, 'autocomplete')]//div"
                        ]
                        
                        for sugg_selector in suggestion_selectors:
                            try:
                                suggestion = await self.page.wait_for_selector(sugg_selector, timeout=2000)
                                if suggestion:
                                    await suggestion.click()
                                    dropoff_filled = True
                                    break
                            except:
                                continue
                        
                        if dropoff_filled:
                            break
                except:
                    continue
            
            if not dropoff_filled:
                logger.warning("⚠️ Could not fill dropoff location, continuing...")
            
            await asyncio.sleep(3)
            
            # Select ride type if specified
            if ride_type and ride_type != "UberGo":
                logger.info(f"🎯 Selecting ride type: {ride_type}")
                
                # Try to find and select the specified ride type
                ride_type_selectors = [
                    f"//div[contains(text(), '{ride_type}')]",
                    f"//button[contains(text(), '{ride_type}')]",
                    f"//div[contains(@class, '{ride_type.lower()}')]",
                    f"//div[contains(@data-testid, '{ride_type.lower()}')]"
                ]
                
                ride_selected = False
                for selector in ride_type_selectors:
                    try:
                        ride_element = await self.page.wait_for_selector(selector, timeout=3000)
                        if ride_element:
                            await ride_element.click()
                            ride_selected = True
                            logger.info(f"✅ Selected {ride_type}")
                            break
                    except:
                        continue
                
                if not ride_selected:
                    logger.warning(f"⚠️ Could not select {ride_type}, using default")
            
            await asyncio.sleep(2)
            
            # Click "Request" or "Book" button
            request_selectors = [
                "//button[contains(text(), 'Request')]",
                "//button[contains(text(), 'Book')]",
                "//button[contains(text(), 'Confirm')]",
                "//button[contains(text(), 'Continue')]",
                "button[data-testid*='request']",
                "button[data-testid*='book']"
            ]
            
            request_clicked = False
            for selector in request_selectors:
                try:
                    request_btn = await self.page.wait_for_selector(selector, timeout=3000)
                    if request_btn:
                        await request_btn.click()
                        request_clicked = True
                        break
                except:
                    continue
            
            if not request_clicked:
                logger.warning("⚠️ Could not find request button, trying alternative approach...")
                
                # Try pressing Enter
                await self.page.keyboard.press("Enter")
                await asyncio.sleep(2)
            
            # Wait for booking to process
            await asyncio.sleep(5)
            
            # Check if we're on payment/checkout page
            current_url = self.page.url
            logger.info(f"📍 Current URL: {current_url}")
            
            # Look for payment indicators
            payment_indicators = [
                "//div[contains(text(), 'Payment')]",
                "//div[contains(text(), 'Checkout')]",
                "//div[contains(text(), 'Confirm')]",
                "//button[contains(text(), 'Pay')]",
                "//button[contains(text(), 'Confirm')]",
                "//div[contains(text(), 'Total')]",
                "//div[contains(text(), 'Amount')]"
            ]
            
            payment_page_reached = False
            for indicator in payment_indicators:
                try:
                    element = await self.page.wait_for_selector(indicator, timeout=2000)
                    if element:
                        payment_page_reached = True
                        break
                except:
                    continue
            
            # Get page title and content for verification
            page_title = await self.page.title()
            logger.info(f"📄 Page title: {page_title}")
            
            return {
                "success": True,
                "payment_url": current_url,
                "payment_page_reached": payment_page_reached,
                "page_title": page_title,
                "booking_data": booking_data,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ Cab booking error: {e}")
            return {
                "success": False,
                "error": str(e),
                "current_url": self.page.url if self.page else None
            }
    
    async def close_browser(self):
        """Close browser session"""
        try:
            if self.browser:
                await self.browser.close()
            if hasattr(self, 'playwright'):
                await self.playwright.stop()
            logger.info("✅ Browser closed successfully")
        except Exception as e:
            logger.error(f"❌ Error closing browser: {e}")

# Global instance for persistent session
uber_booking = None

async def get_uber_booking_instance():
    """Get or create Uber booking instance"""
    global uber_booking
    if uber_booking is None:
        uber_booking = UberCabBooking()
        await uber_booking.initialize_browser()
    return uber_booking

async def book_uber_cab(booking_data: Dict[str, Any], email: str = None, password: str = None) -> Dict[str, Any]:
    """Main function to book Uber cab"""
    try:
        instance = await get_uber_booking_instance()
        
        # Login if credentials provided
        if email and password:
            login_success = await instance.login_to_uber(email, password)
            if not login_success:
                return {"success": False, "error": "Login failed"}
        
        # Book the cab
        result = await instance.book_cab(booking_data)
        return result
        
    except Exception as e:
        logger.error(f"❌ Uber booking error: {e}")
        return {"success": False, "error": str(e)}

# For testing
if __name__ == "__main__":
    async def test_booking():
        booking_data = {
            "pickup_location": "Airport Road, Bangalore",
            "dropoff_location": "MG Road, Bangalore",
            "ride_type": "UberGo"
        }
        
        result = await book_uber_cab(booking_data)
        print(json.dumps(result, indent=2))
    
    asyncio.run(test_booking())
