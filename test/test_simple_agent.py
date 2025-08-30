#!/usr/bin/env python3
"""
Quick test of SimpleIntelligentAgent to verify OpenAI Function Calling works
"""
import asyncio
import os
from dotenv import load_dotenv
from backend.services.simple_intelligent_agent import SimpleIntelligentAgent

async def test_agent():
    load_dotenv()
    
    openai_key = os.getenv('OPENAI_API_KEY')
    postgres_url = os.getenv('DATABASE_URL') or os.getenv('NEON_DATABASE_URL')
    
    if not openai_key:
        print("OPENAI_API_KEY not found")
        return
        
    if not postgres_url:
        print("DATABASE_URL not found")
        return
    
    agent = SimpleIntelligentAgent(openai_key, postgres_url)
    
    # Test cases that were failing before
    test_cases = [
        "create a group named 'TEST-FUNCTION-CALLING'",
        "add kat25 my friend to the group test-function-calling", 
        "add friend kat25 to automated test group",
        "add 500 expense for lunch"
    ]
    
    user_id = "8a0b4265-b021-44ac-a31a-c373886e261a"  # sam user
    
    for i, message in enumerate(test_cases):
        print(f"\nTest {i+1}: '{message}'")
        try:
            result = await agent.process_message(user_id, message)
            print(f"Success: {result['success']}")
            print(f"Response: {result['response']}")
            print(f"Intent: {result.get('intent', 'N/A')}")
            if 'function_called' in result:
                print(f"Function: {result['function_called']}")
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_agent())