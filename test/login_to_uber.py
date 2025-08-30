#!/usr/bin/env python3
"""
Simple Uber Login Helper - For Real Booking System
"""

import asyncio
from backend.services.uber_cab_booking_fixed import get_uber_instance

async def login_to_uber():
    print("Uber Login Helper - Real System")
    print("=" * 40)
    
    try:
        # Get the singleton Uber instance
        uber = await get_uber_instance()
        
        print("Browser opened!")
        print("Navigating to Uber...")
        
        # Navigate to Uber
        if await uber.navigate_to_uber():
            print("Uber website loaded successfully!")
            print()
            print("PLEASE LOGIN NOW:")
            print("1. Click 'Sign in' or 'Log in' in the browser")
            print("2. Enter your email/phone and password")
            print("3. Complete any verification steps")
            print("4. Wait until you see the main Uber booking page")
            print()
            
            # Wait for user to login
            input("Press Enter after you have logged in: ")
            
            # Check login status
            print("\nChecking login status...")
            
            if await uber.check_login_status():
                print("SUCCESS! You are now logged in to Uber!")
                print("The session is saved and ready for booking!")
                print()
                print("You can now test cab booking in the chat interface!")
                print("   Type: 'Book cab from HSR Layout to Airport'")
                print()
                print("Press Enter to close browser or Ctrl+C to keep it open for testing:")
                
                try:
                    input()
                    await uber.close()
                    print("Browser closed. Session is saved for next time!")
                except KeyboardInterrupt:
                    print("\nKeeping browser open for testing...")
                    print("Press Ctrl+C again to close")
                    try:
                        while True:
                            await asyncio.sleep(10)
                    except KeyboardInterrupt:
                        await uber.close()
                        print("\nBrowser closed.")
                        
            else:
                print("Login not detected. Please try again.")
                print("Make sure you complete the login process in the browser.")
                await uber.close()
        else:
            print("Failed to load Uber website.")
            print("Please check your internet connection and try again.")
            
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(login_to_uber())