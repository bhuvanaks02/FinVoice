#!/usr/bin/env python3
"""
Debug and fix browser initialization issues
"""

import asyncio
import os
from pathlib import Path
from playwright.async_api import async_playwright

async def test_browser_init():
    """Test basic browser initialization"""
    
    print("Testing browser initialization...")
    
    try:
        # Create user data directory
        user_data_dir = "./browser_data/debug_user"
        Path(user_data_dir).mkdir(parents=True, exist_ok=True)
        
        playwright = await async_playwright().start()
        
        print(f"User data directory: {user_data_dir}")
        
        # Launch persistent context
        context = await playwright.chromium.launch_persistent_context(
            user_data_dir=user_data_dir,
            headless=False,
            args=[
                '--start-maximized',
                '--no-sandbox',
                '--disable-blink-features=AutomationControlled'
            ],
            viewport={'width': 1920, 'height': 1080}
        )
        
        print("Browser launched successfully")
        
        # Get or create page
        pages = context.pages
        if pages:
            page = pages[0]
            print("Using existing page")
        else:
            page = await context.new_page()
            print("Created new page")
        
        # Test navigation to Amazon
        print("Navigating to Amazon...")
        await page.goto("https://www.amazon.in", timeout=30000)
        await page.wait_for_load_state('domcontentloaded')
        
        # Take screenshot
        await page.screenshot(path="debug_amazon_loaded.png")
        print("Screenshot saved: debug_amazon_loaded.png")
        
        # Check if search box exists
        search_selectors = [
            '#twotabsearchtextbox',
            'input[data-action-type="SEARCH"]',
            'input[name="field-keywords"]'
        ]
        
        search_element = None
        for selector in search_selectors:
            try:
                search_element = await page.wait_for_selector(selector, timeout=5000)
                if search_element:
                    print(f"Found search box with selector: {selector}")
                    break
            except:
                continue
        
        if search_element:
            # Test search
            print("Testing search functionality...")
            await search_element.fill("samsung ssd")
            await search_element.press("Enter")
            await page.wait_for_load_state('domcontentloaded')
            await asyncio.sleep(3)
            
            # Take screenshot of results
            await page.screenshot(path="debug_search_results.png")
            print("Search results screenshot: debug_search_results.png")
            
            # Check if products are visible
            product_selectors = [
                '[data-component-type="s-search-result"]',
                '.s-result-item',
                '.sg-col-inner'
            ]
            
            for selector in product_selectors:
                products = await page.query_selector_all(selector)
                if products:
                    print(f"Found {len(products)} products with selector: {selector}")
                    break
            
        # Keep browser open for inspection
        print("\nBrowser is open for manual inspection...")
        print("You can now manually log in or interact with the page")
        print("Press Enter to close the browser...")
        input()
        
        await context.close()
        await playwright.stop()
        
        return True
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_browser_init())
    print(f"\nTest {'PASSED' if success else 'FAILED'}")