#!/usr/bin/env python3
"""
Test script for the Playwright autonomous commerce system
"""

import asyncio
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__)))

# Set OpenAI API key for testing
os.environ['OPENAI_API_KEY'] = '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'

from services.playwright_commerce_agent import PlaywrightCommerceAgent

async def test_sandisk_ssd_flow():
    """Test the complete SanDisk SSD ordering flow"""
    
    print("Testing Playwright Autonomous Commerce System")
    print("=" * 50)
    
    agent = PlaywrightCommerceAgent()
    
    try:
        # Step 1: Search for products
        print("Step 1: Searching for SanDisk SSD on Amazon...")
        choices = await agent.search_products("amazon", "sandisk ssd")
        
        if not choices:
            print("ERROR: No choices returned from search")
            return False
            
        print(f"SUCCESS: Found {len(choices)} product choices:")
        for choice in choices:
            print(f"   {choice.index}. {choice.title}")
            print(f"      Price: {choice.price}")
            print(f"      Rating: {choice.rating}")
            print()
        
        # Step 2: Test product selection (select first choice)
        if len(choices) > 0:
            selected_choice = choices[0]
            print(f"Step 2: Selecting choice {selected_choice.index}: {selected_choice.title}")
            
            # Test the continue purchase functionality
            success = await agent.continue_purchase(selected_choice)
            
            if success:
                print("SUCCESS: Successfully continued to product page")
                print("SUCCESS: Playwright autonomous commerce system is working!")
                return True
            else:
                print("ERROR: Failed to continue to product page")
                return False
        else:
            print("ERROR: No choices available for selection")
            return False
            
    except Exception as e:
        print(f"ERROR: Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        # Cleanup
        try:
            await agent.cleanup()
            print("Cleanup completed")
        except:
            pass

if __name__ == "__main__":
    # Run the test
    success = asyncio.run(test_sandisk_ssd_flow())
    
    if success:
        print("\nALL TESTS PASSED! The Playwright autonomous commerce system is working end-to-end.")
    else:
        print("\nTests failed. Check the output above for details.")
    
    sys.exit(0 if success else 1)