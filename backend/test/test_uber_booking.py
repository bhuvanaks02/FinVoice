#!/usr/bin/env python3
"""
Test script for Uber Cab Booking Service
"""

import asyncio
import json
from services.uber_cab_booking import book_uber_cab

async def test_uber_booking():
    """Test the Uber booking service"""
    print("🚗 Testing Uber Cab Booking Service...")
    
    # Test booking data
    booking_data = {
        "pickup_location": "Airport Road, Bangalore",
        "dropoff_location": "MG Road, Bangalore",
        "ride_type": "UberGo"
    }
    
    print(f"📋 Booking Data: {json.dumps(booking_data, indent=2)}")
    print("\n🔄 Starting booking process...")
    
    try:
        # Test the booking
        result = await book_uber_cab(booking_data)
        
        print("\n📊 Booking Result:")
        print(json.dumps(result, indent=2))
        
        if result.get('success'):
            print("\n✅ Booking successful!")
            print(f"🔗 Payment URL: {result.get('payment_url', 'N/A')}")
            print(f"📄 Page Title: {result.get('page_title', 'N/A')}")
            print(f"💳 Payment Page Reached: {result.get('payment_page_reached', False)}")
        else:
            print(f"\n❌ Booking failed: {result.get('error', 'Unknown error')}")
            
    except Exception as e:
        print(f"\n❌ Test failed with exception: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_uber_booking())
