#!/usr/bin/env python3
"""
Debug script to check agent initialization
"""

import os
from dotenv import load_dotenv

load_dotenv()

def debug_agent_init():
    """Debug agent initialization"""
    
    print("Debugging agent initialization...")
    print("=" * 50)
    
    # Check environment variables
    openai_key = os.getenv('OPENAI_API_KEY')
    postgres_url = os.getenv('DATABASE_URL') or os.getenv('NEON_DATABASE_URL')
    
    print(f"OpenAI Key available: {bool(openai_key)}")
    print(f"Postgres URL available: {bool(postgres_url)}")
    
    if not openai_key:
        print("ERROR: OPENAI_API_KEY not found")
        return
        
    if not postgres_url:
        print("ERROR: DATABASE_URL not found")
        return
    
    # Try importing intelligent agent
    print("\n1. Testing intelligent agent import...")
    try:
        from services.intelligent_agent import get_intelligent_agent
        print("✓ Intelligent agent import successful")
    except Exception as e:
        print(f"✗ Intelligent agent import failed: {e}")
        return
    
    # Try initializing intelligent agent
    print("\n2. Testing intelligent agent initialization...")
    try:
        intelligent_agent = get_intelligent_agent(openai_key, postgres_url)
        print("✓ Intelligent agent initialized successfully")
        print(f"Available functions: {len(intelligent_agent.available_functions)}")
        
        # Check for commerce functions
        function_names = [f['name'] for f in intelligent_agent.available_functions]
        print(f"Function names: {function_names}")
        
        commerce_functions = ['book_ride', 'order_food', 'purchase_product', 'order_groceries']
        for func in commerce_functions:
            if func in function_names:
                print(f"✓ {func} function found")
            else:
                print(f"✗ {func} function missing")
                
    except Exception as e:
        print(f"✗ Intelligent agent initialization failed: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Try world class agent
    print("\n3. Testing world class agent...")
    try:
        from services.world_class_agent import get_world_class_agent
        world_class_agent = get_world_class_agent(
            openai_key=openai_key,
            postgres_url=postgres_url,
            neo4j_uri="neo4j://localhost:7687",  # dummy
            neo4j_user="neo4j",  # dummy  
            neo4j_password="password"  # dummy
        )
        print("✓ World class agent initialized successfully")
    except Exception as e:
        print(f"✗ World class agent initialization failed: {e}")
    
    print("\n" + "=" * 50)
    print("Debug completed!")

if __name__ == "__main__":
    debug_agent_init()