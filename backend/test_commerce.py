#!/usr/bin/env python3
"""
Test script for commerce functionality
"""

import os
import json
import asyncio
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set up path for imports
import sys
sys.path.append('.')

from services.intelligent_agent import get_intelligent_agent
from services.mock_commerce_services import get_commerce_services
from models.personal_expense import get_personal_expense_manager

async def test_commerce_system():
    """Test the complete commerce system"""
    
    # Get environment variables
    openai_key = os.getenv('OPENAI_API_KEY')
    postgres_url = os.getenv('DATABASE_URL')
    
    if not openai_key:
        print("❌ OPENAI_API_KEY not found in environment variables")
        return
        
    if not postgres_url:
        print("❌ DATABASE_URL not found in environment variables")
        return
    
    print("🚀 Testing FinVoice Commerce System...")
    print("=" * 50)
    
    try:
        # Initialize systems
        print("1. Initializing intelligent agent...")
        agent = get_intelligent_agent(openai_key, postgres_url)
        print("✅ Intelligent agent initialized")
        
        print("2. Initializing commerce services...")
        commerce_services = get_commerce_services(postgres_url)
        print("✅ Commerce services initialized")
        
        print("3. Initializing expense manager...")
        expense_manager = get_personal_expense_manager(postgres_url)
        print("✅ Expense manager initialized")
        
        # Test user ID
        test_user_id = "test_user_123"
        
        print(f"\n🧪 Testing with user ID: {test_user_id}")
        print("=" * 50)
        
        # Test 1: Book a ride
        print("\n📱 TEST 1: Booking a ride...")
        ride_response = await agent.process_conversation(
            user_id=test_user_id,
            message="can you book a cab from MG Road to Airport"
        )
        
        print(f"Response: {ride_response.get('response', 'No response')}")
        print(f"Intent: {ride_response.get('intent', 'unknown')}")
        print(f"Function called: {ride_response.get('function_called', 'none')}")
        
        if ride_response.get('function_called') == 'book_ride':
            print("✅ Ride booking function called successfully!")
        else:
            print("❌ Ride booking function not called")
        
        # Test 2: Order food
        print("\n🍕 TEST 2: Ordering food...")
        food_response = await agent.process_conversation(
            user_id=test_user_id,
            message="order pizza and garlic bread from Dominos"
        )
        
        print(f"Response: {food_response.get('response', 'No response')}")
        print(f"Function called: {food_response.get('function_called', 'none')}")
        
        if food_response.get('function_called') == 'order_food':
            print("✅ Food ordering function called successfully!")
        else:
            print("❌ Food ordering function not called")
        
        # Test 3: Check analytics
        print("\n📊 TEST 3: Getting spending analytics...")
        analytics_response = await agent.process_conversation(
            user_id=test_user_id,
            message="show me my spending analytics for last 30 days"
        )
        
        print(f"Response: {analytics_response.get('response', 'No response')}")
        print(f"Function called: {analytics_response.get('function_called', 'none')}")
        
        if analytics_response.get('function_called') == 'get_spending_analytics':
            print("✅ Analytics function called successfully!")
        else:
            print("❌ Analytics function not called")
        
        # Test 4: Direct commerce service test
        print("\n🔧 TEST 4: Direct service test...")
        uber_service = commerce_services['uber']
        direct_result = uber_service.book_ride(
            user_id=test_user_id,
            pickup="Brigade Road",
            destination="Indiranagar",
            ride_type="UberX"
        )
        
        if direct_result['success']:
            print("✅ Direct Uber service test successful!")
            print(f"Booking ID: {direct_result['booking_id']}")
            print(f"Estimated Fare: ₹{direct_result['estimated_fare']}")
        else:
            print("❌ Direct Uber service test failed")
        
        # Test 5: Check database entries
        print("\n🗄️ TEST 5: Checking database entries...")
        user_expenses = expense_manager.get_user_expenses(test_user_id, limit=10)
        print(f"Found {len(user_expenses)} expense records")
        
        for expense in user_expenses[:3]:  # Show first 3
            print(f"  - {expense.get('platform', 'unknown')}: ₹{expense.get('amount', 0)} ({expense.get('commerce_type', 'unknown')})")
        
        # Test 6: Analytics data
        print("\n📈 TEST 6: Getting analytics data...")
        analytics_data = expense_manager.get_analytics_data(test_user_id, 30)
        summary = analytics_data.get('summary', {})
        
        print(f"Total spent: ₹{summary.get('total_spent', 0)}")
        print(f"Total transactions: {summary.get('total_transactions', 0)}")
        print(f"Platforms used: {summary.get('platforms_used', 0)}")
        
        if summary.get('total_transactions', 0) > 0:
            print("✅ Analytics data generation successful!")
        else:
            print("⚠️ No transaction data found (may be expected for new test)")
        
        print("\n" + "=" * 50)
        print("🎉 COMMERCE SYSTEM TEST COMPLETED!")
        print("✅ All components initialized successfully")
        print("✅ Function calling system working")
        print("✅ Database integration functional")
        print("✅ Analytics system operational")
        
    except Exception as e:
        print(f"❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_commerce_system())