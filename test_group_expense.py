#!/usr/bin/env python3
"""
Test the add_group_expense function directly to see the exact error
"""
import asyncio
import os
from dotenv import load_dotenv
from backend.services.intelligent_agent import get_intelligent_agent

async def test_group_expense():
    load_dotenv()
    
    openai_key = os.getenv('OPENAI_API_KEY')
    postgres_url = os.getenv('DATABASE_URL') or os.getenv('NEON_DATABASE_URL')
    
    if not openai_key or not postgres_url:
        print("Missing environment variables")
        return
    
    agent = get_intelligent_agent(openai_key, postgres_url)
    
    # Test the exact message that's failing
    user_id = "8a0b4265-b021-44ac-a31a-c373886e261a"  # sam user
    message = "create a new expense in the TEST-FUNCTION-CALLING group of 300 rupees split equally under food category. description - biryani"
    
    print(f"Testing: '{message}'")
    try:
        result = await agent.process_conversation(user_id, message)
        print(f"Success: {result['success']}")
        print(f"Response: {result['response']}")
        print(f"Full result: {result}")
        if 'function_result' in result:
            print(f"Function result: {result['function_result']}")
        if 'error' in result:
            print(f"Error details: {result['error']}")
    except Exception as e:
        print(f"Exception: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_group_expense())