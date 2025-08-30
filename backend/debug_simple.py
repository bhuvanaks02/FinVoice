#!/usr/bin/env python3
"""
Simple debug script to check agent initialization
"""

import os
from dotenv import load_dotenv

load_dotenv()

def debug_agents():
    print("Debugging agents...")
    
    openai_key = os.getenv('OPENAI_API_KEY')
    postgres_url = os.getenv('DATABASE_URL') or os.getenv('NEON_DATABASE_URL')
    
    print(f"OpenAI Key available: {bool(openai_key)}")
    print(f"Postgres URL available: {bool(postgres_url)}")
    
    # Test intelligent agent
    try:
        from services.intelligent_agent import get_intelligent_agent
        print("SUCCESS: Intelligent agent import")
        
        agent = get_intelligent_agent(openai_key, postgres_url)
        print("SUCCESS: Intelligent agent initialized")
        
        function_names = [f['name'] for f in agent.available_functions]
        print(f"Functions available: {len(function_names)}")
        
        commerce_functions = ['book_ride', 'order_food', 'purchase_product']
        for func in commerce_functions:
            if func in function_names:
                print(f"FOUND: {func}")
            else:
                print(f"MISSING: {func}")
        
        print("All functions:", function_names)
                
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_agents()