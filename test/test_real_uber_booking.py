#!/usr/bin/env python3
"""
Test real Uber booking with improved login detection
"""

import asyncio
from backend.services.uber_cab_booking_fixed import get_uber_instance

async def test_real_uber_booking():
    print("Testing Real Uber Booking")
    print("=" * 40)
    
    try:
        # Get Uber instance
        uber = await get_uber_instance()
        print("Browser initialized!")
        
        # Navigate and check login
        print("Navigating to Uber and checking login status...")
        login_status = await uber.check_login_status()
        
        print(f"Login status: {'LOGGED IN' if login_status else 'NOT LOGGED IN'}")
        
        if login_status:
            print("Great! You're logged in. Testing booking...")
            
            # Test booking
            result = await uber.book_ride("HSR Layout", "Airport", "UberGo")
            
            print("\nBooking Result:")
            print(f"Success: {result['success']}")
            if result['success']:
                print(f"Pickup: {result['pickup_location']}")
                print(f"Destination: {result['destination']}")
                print(f"Ride Type: {result['ride_type']}")
                print(f"Payment URL: {result['payment_url']}")
                print(f"Page Title: {result['page_title']}")
                print(f"Pickup Filled: {result.get('pickup_filled', 'Unknown')}")
                print(f"Destination Filled: {result.get('destination_filled', 'Unknown')}")
                print(f"Booking Clicked: {result.get('booking_clicked', 'Unknown')}")
            else:
                print(f"Error: {result.get('error', 'Unknown error')}")
        else:
            print("Please login in the browser window first, then run this test again.")
        
        print("\nPress Enter to close browser:")
        input()
        await uber.close()
        print("Browser closed.")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_real_uber_booking())