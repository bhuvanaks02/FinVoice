#!/usr/bin/env python3
"""
Quick Uber Login - Simple approach
Opens browser, navigates to Uber, waits for manual login
"""

import asyncio
from playwright.async_api import async_playwright

async def quick_uber_login():
    print("Quick Uber Login")
    print("===============")
    
    playwright = await async_playwright().start()
    
    # Launch browser with persistence
    browser = await playwright.chromium.launch_persistent_context(
        user_data_dir="./uber_browser_data",
        headless=False,
        args=['--no-sandbox', '--disable-dev-shm-usage']
    )
    
    # Get or create page
    if browser.pages:
        page = browser.pages[0]
    else:
        page = await browser.new_page()
    
    print("Browser opened! Navigating to Uber...")
    
    # Go to Uber
    await page.goto("https://m.uber.com/", wait_until="networkidle")
    
    print("SUCCESS: Uber loaded!")
    print("Please login in the browser window.")
    print("After login, keep this script running.")
    print("You can now test cab booking in the chat interface.")
    print()
    print("Press Ctrl+C to close browser and exit.")
    
    try:
        # Keep browser alive
        while True:
            await asyncio.sleep(10)
            # Keep session active
            try:
                current_url = page.url
                print(f"Session alive - Current URL: {current_url[:50]}...")
            except:
                print("Session check - browser still running")
                
    except KeyboardInterrupt:
        print("\nClosing browser...")
        await browser.close()
        await playwright.stop()
        print("Done!")

if __name__ == "__main__":
    asyncio.run(quick_uber_login())