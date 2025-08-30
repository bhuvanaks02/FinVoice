#!/usr/bin/env python3
"""
Simple script to open browser once for Uber login
Just opens browser, waits for you to login, keeps session alive
"""

import asyncio
import os
from playwright.async_api import async_playwright

async def open_uber_once():
    print("Opening Uber browser for login...")
    print("=" * 40)
    
    try:
        playwright = await async_playwright().start()
        
        # Create user data directory
        user_data_dir = "./uber_browser_data"
        os.makedirs(user_data_dir, exist_ok=True)
        
        print("Launching browser...")
        browser = await playwright.chromium.launch_persistent_context(
            user_data_dir=user_data_dir,
            headless=False,  # Visible browser
            args=[
                '--no-sandbox',
                '--disable-dev-shm-usage'
            ]
        )
        
        # Get or create page
        if browser.pages:
            page = browser.pages[0]
        else:
            page = await browser.new_page()
        
        print("Browser opened successfully!")
        print("Now trying to navigate to Uber...")
        
        # Try to go to Uber (with simpler approach)
        try:
            await page.goto("https://uber.com/", timeout=60000)  # 60 second timeout
            print("SUCCESS: Uber.com loaded!")
        except:
            print("Uber.com failed, trying mobile version...")
            try:
                await page.goto("https://m.uber.com/", timeout=60000)
                print("SUCCESS: m.uber.com loaded!")
            except:
                print("Both failed. You can manually navigate to Uber in the browser.")
                print("Just type 'uber.com' in the address bar.")
        
        print()
        print("INSTRUCTIONS:")
        print("1. Login to your Uber account in the browser window")
        print("2. Complete any verification steps")
        print("3. Make sure you can see the main Uber booking page")
        print("4. Keep this script running (don't close)")
        print()
        print("Once logged in, you can test cab booking in the chat!")
        print("Type: 'Book cab from HSR Layout to Airport'")
        print()
        print("Press Ctrl+C when you want to close the browser.")
        
        # Keep browser alive indefinitely
        try:
            while True:
                await asyncio.sleep(30)  # Check every 30 seconds
                try:
                    # Just check if page is still alive
                    url = page.url
                    print(f"Session alive - Current: {url[:50]}...")
                except:
                    print("Session check - browser still running")
                    
        except KeyboardInterrupt:
            print("\nShutting down...")
            
        await browser.close()
        await playwright.stop()
        print("Browser closed.")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(open_uber_once())