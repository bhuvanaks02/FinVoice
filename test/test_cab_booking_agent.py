#!/usr/bin/env python3
"""
Test script for OpenAI Function Calling with Cab Booking
"""

import asyncio
import os
from dotenv import load_dotenv
from backend.services.intelligent_agent import get_intelligent_agent

async def test_cab_booking_agent():
    """Test the cab booking through OpenAI function calling"""
    load_dotenv()
    
    openai_key = os.getenv('OPENAI_API_KEY')
    postgres_url = os.getenv('DATABASE_URL') or os.getenv('NEON_DATABASE_URL')
    
    if not openai_key:
        print("OPENAI_API_KEY not found")
        return
        
    if not postgres_url:
        print("DATABASE_URL not found")
        return
    
    agent = get_intelligent_agent(openai_key, postgres_url)
    
    # Test cab booking with the real system
    user_id = "8a0b4265-b021-44ac-a31a-c373886e261a"  # sam user
    message = "Book cab from HSR Layout to Airport"
    
    print(f"Testing: '{message}'")
    try:
        result = await agent.process_conversation(user_id, message)
        print(f"Success: {result['success']}")
        print(f"Response: {result['response']}")
        print(f"Intent: {result.get('intent', 'N/A')}")
        if 'function_called' in result:
            print(f"Function Called: {result['function_called']}")
            print(f"Function Args: {result['function_args']}")
            print(f"Function Result: {result['function_result']}")
        if 'error' in result:
            print(f"Error details: {result['error']}")
    except Exception as e:
        print(f"Exception: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_cab_booking_agent())