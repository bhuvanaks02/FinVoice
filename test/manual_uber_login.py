#!/usr/bin/env python3
"""
Manual Uber Login Helper
Opens browser, navigates to Uber, lets you login manually, then keeps session persistent
"""

import asyncio
from backend.services.uber_cab_booking import get_uber_booking_instance

async def manual_uber_login():
    """Open browser and let user login to Uber manually"""
    print("Manual Uber Login Helper")
    print("=" * 40)
    
    try:
        # Get the Uber booking instance
        uber_instance = await get_uber_booking_instance()
        
        print("Browser opened successfully!")
        print()
        print("INSTRUCTIONS:")
        print("1. The browser window should now be open")
        print("2. I'll navigate to Uber's login page...")
        
        # Navigate to Uber
        print("\nNavigating to m.uber.com...")
        await uber_instance.page.goto("https://m.uber.com/", wait_until="networkidle")
        await asyncio.sleep(3)
        
        print("Successfully loaded Uber page!")
        print()
        print("Please complete the following steps in the browser:")
        print("   1. Click 'Sign in' or 'Log in' button")
        print("   2. Enter your email/phone and password")
        print("   3. Complete any 2FA if required")
        print("   4. Wait until you see the main Uber booking page")
        print()
        print("I'll wait for you to complete the login...")
        print("   Press Enter here when you're successfully logged in")
        
        # Wait for user to complete login
        input("Press Enter when you've completed login in the browser: ")
        
        # Check login status
        print("\nChecking login status...")
        is_logged_in = await uber_instance.check_login_status()
        
        if is_logged_in:
            print("SUCCESS! You are now logged in to Uber!")
            print("The browser session will persist for future bookings")
            print("You can now close this script and use cab booking in the chat")
        else:
            print("Login not detected. You might need to:")
            print("   - Complete the login process")
            print("   - Make sure you're on the main Uber page")
            print("   - Try running this script again")
        
        print("\nKeeping browser open for testing...")
        print("   The browser will stay open so you can test booking")
        print("   Press Ctrl+C when you want to close")
        
        # Keep alive
        try:
            while True:
                await asyncio.sleep(10)
        except KeyboardInterrupt:
            print("\nClosing browser...")
            await uber_instance.close_browser()
            
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(manual_uber_login())