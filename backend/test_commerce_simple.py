#!/usr/bin/env python3
"""
Simple test script for commerce functionality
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

async def test_commerce_system():
    """Test the complete commerce system"""
    
    # Get environment variables
    openai_key = os.getenv('OPENAI_API_KEY')
    postgres_url = os.getenv('DATABASE_URL')
    
    if not openai_key:
        print("ERROR: OPENAI_API_KEY not found in environment variables")
        return
        
    if not postgres_url:
        print("ERROR: DATABASE_URL not found in environment variables")
        return
    
    print("Testing FinVoice Commerce System...")
    print("=" * 50)
    
    try:
        # Test direct commerce service first
        print("1. Testing direct commerce services...")
        commerce_services = get_commerce_services(postgres_url)
        
        # Test Uber service directly
        uber_service = commerce_services['uber']
        test_user_id = "test_user_123"
        
        result = uber_service.book_ride(
            user_id=test_user_id,
            pickup="MG Road",
            destination="Airport",
            ride_type="UberX"
        )
        
        print(f"Uber booking result: {result['success']}")
        if result['success']:
            print(f"Booking ID: {result['booking_id']}")
            print(f"Estimated Fare: Rs.{result['estimated_fare']}")
        
        # Test intelligent agent
        print("\n2. Testing intelligent agent...")
        agent = get_intelligent_agent(openai_key, postgres_url)
        
        response = await agent.process_conversation(
            user_id=test_user_id,
            message="book a ride from Koramangala to Indiranagar"
        )
        
        print(f"Agent response success: {response.get('success', False)}")
        print(f"Function called: {response.get('function_called', 'none')}")
        print(f"Response message: {response.get('response', 'No response')[:100]}...")
        
        print("\nTEST COMPLETED SUCCESSFULLY!")
        
    except Exception as e:
        print(f"TEST FAILED: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_commerce_system())