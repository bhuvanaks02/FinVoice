#!/usr/bin/env python3
"""
Start and maintain Uber browser session
Keeps browser open and logged in for cab booking
"""

import asyncio
import signal
import sys
from backend.services.uber_cab_booking import get_uber_booking_instance

# Global variable to track if we should keep running
keep_running = True

def signal_handler(sig, frame):
    global keep_running
    print('\nReceived shutdown signal. Closing browser...')
    keep_running = False

async def start_uber_session():
    """Start Uber session and keep it alive"""
    global keep_running
    
    print("Starting Uber Browser Session")
    print("=" * 50)
    
    try:
        # Get Uber booking instance
        print("Initializing browser...")
        uber_instance = await get_uber_booking_instance()
        
        print("SUCCESS: Browser is now open and running!")
        print(f"Browser data stored in: {uber_instance.user_data_dir}")
        print()
        
        # Navigate to Uber and check login status
        print("Loading Uber website...")
        await uber_instance.page.goto("https://m.uber.com/", wait_until="networkidle")
        await asyncio.sleep(3)
        
        print("Checking login status...")
        is_logged_in = await uber_instance.check_login_status()
        
        if is_logged_in:
            print("✓ You are already logged in to Uber!")
            print("✓ Ready for cab booking through chat interface")
        else:
            print("✗ Not logged in to Uber")
            print("Please complete these steps in the browser:")
            print("  1. Click 'Sign in' or 'Log in'")
            print("  2. Enter your email/phone and password")
            print("  3. Complete any verification steps")
            print("  4. Wait until you see the main Uber page")
            print()
            print("The session will be saved automatically.")
        
        print()
        print("BROWSER SESSION IS NOW ACTIVE!")
        print("=" * 50)
        print("✓ Browser window is open and persistent")
        print("✓ You can now use cab booking in the chat interface")
        print("✓ Type: 'Book cab from [pickup] to [destination]'")
        print()
        print("This script will keep the browser session alive.")
        print("Press Ctrl+C to stop and close the browser.")
        print()
        
        # Keep the session alive
        while keep_running:
            try:
                # Check if browser is still alive every 30 seconds
                await asyncio.sleep(30)
                if uber_instance.page:
                    # Small heartbeat to keep session active
                    current_url = uber_instance.page.url
                    if "uber.com" not in current_url:
                        print("Navigating back to Uber...")
                        await uber_instance.page.goto("https://m.uber.com/", wait_until="networkidle")
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"Session check error: {e}")
                await asyncio.sleep(10)
        
        print("Shutting down browser session...")
        await uber_instance.close_browser()
        print("Browser closed successfully.")
        
    except Exception as e:
        print(f"Error starting Uber session: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    # Set up signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    if sys.platform != "win32":
        signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        asyncio.run(start_uber_session())
    except KeyboardInterrupt:
        print("\nSession terminated by user.")