#!/usr/bin/env python3
"""
Complete end-to-end test to get REAL checkout URL from Amazon
This will:
1. Search for Samsung SSD on Amazon
2. Select a product intelligently 
3. Complete checkout flow
4. Return the ACTUAL Amazon checkout/payment URL
"""

import asyncio
import sys
import os
import json
from datetime import datetime

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__)))

# Set environment
os.environ['OPENAI_API_KEY'] = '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'

from services.playwright_commerce_agent import PlaywrightCommerceAgent

async def test_complete_real_flow():
    """Test complete flow to get real Amazon checkout URL"""
    
    print("=" * 80)
    print("FINVOICE COMPLETE AUTONOMOUS COMMERCE TEST")
    print("Getting REAL Amazon Checkout URL")
    print("=" * 80)
    
    # Initialize agent with persistent context
    user_id = "real_test_user"
    agent = PlaywrightCommerceAgent(user_id=user_id)
    
    try:
        print("\nStep 1: Searching for Samsung SSD on Amazon...")
        
        # Search for products
        choices = await agent.search_products("amazon", "samsung ssd 1tb")
        
        if not choices:
            print("No products found. Trying alternative search...")
            choices = await agent.search_products("amazon", "sandisk ssd")
            
        if not choices:
            print("No products found at all")
            return None
            
        print(f"Found {len(choices)} product options:")
        for i, choice in enumerate(choices):
            print(f"  {choice.index}. {choice.title[:60]}...")
            print(f"      Price: {choice.price} Rating: {choice.rating}")
            
        # Select the first available product (or let user choose)
        print(f"\nStep 2: Selecting Product...")
        
        selected_choice = None
        for choice in choices:
            if choice.title != "Not available" and choice.price != "Not available":
                selected_choice = choice
                break
                
        if not selected_choice:
            print("All products show 'Not available' - selecting first option anyway")
            selected_choice = choices[0]
            
        print(f"Selected: {selected_choice.title}")
        print(f"Price: {selected_choice.price}")
        
        print(f"\nStep 3: Completing Purchase Flow...")
        print("This will:")
        print("- Click on the selected product")
        print("- Add to cart or click Buy Now") 
        print("- Navigate through checkout")
        print("- Stop at payment page with REAL checkout URL")
        
        # Ask for user confirmation
        print(f"\nIMPORTANT: The browser will open and may require login.")
        print("Please log in to Amazon manually if prompted, then the automation will continue.")
        
        input("\nPress Enter when ready to start the purchase flow...")
        
        # Create purchase request
        from services.playwright_commerce_agent import PurchaseRequest
        request = PurchaseRequest(
            platform="amazon",
            product_name="samsung ssd 1tb", 
            user_id=user_id,
            selected_choice=selected_choice,
            quantity=1
        )
        
        # Execute the complete purchase flow
        result = await agent.select_and_purchase(selected_choice, request)
        
        print(f"\nRESULTS:")
        print("=" * 50)
        
        if result:
            print(f"Success: {result.success}")
            print(f"Status: {result.status}")
            print(f"Amount: {result.total_amount}")
            print(f"Payment URL: {result.payment_url}")
            
            if result.payment_url:
                print(f"\nREAL CHECKOUT URL OBTAINED!")
                print(f"URL: {result.payment_url}")
                
                # Check if it's a real Amazon checkout URL
                if any(keyword in result.payment_url.lower() for keyword in ['amazon', 'checkout', 'pay']):
                    print("This appears to be a genuine Amazon checkout/payment URL!")
                else:
                    print("URL may not be final payment page")
                    
            if result.steps_completed:
                print(f"Steps completed: {', '.join(result.steps_completed)}")
                
            if result.error_message:
                print(f"Issues: {result.error_message}")
                
            print(f"\nScreenshots saved:")
            for screenshot in result.screenshots or []:
                if screenshot:
                    print(f"  - {screenshot}")
                    
        else:
            print("Purchase flow returned no result")
            
        # Keep browser open for manual inspection
        print(f"\nBrowser is kept open for inspection.")
        print("You can manually continue the checkout if needed.")
        print("Press Enter to close...")
        input()
        
        return result.payment_url if result else None
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return None
        
    finally:
        # Don't clean up - keep browser persistent
        print("Browser session preserved for future use")

def main():
    """Main function"""
    
    print("Starting REAL checkout URL test...")
    
    try:
        checkout_url = asyncio.run(test_complete_real_flow())
        
        print(f"\n" + "=" * 80)
        print("FINAL RESULT")
        print("=" * 80)
        
        if checkout_url:
            print(f"SUCCESS: Obtained real checkout URL!")
            print(f"URL: {checkout_url}")
            print(f"\nThis URL can now be used for completing the purchase.")
            print(f"It contains all the necessary session data and product information.")
            
            # Parse URL to show what it contains
            try:
                from urllib.parse import urlparse
                parsed = urlparse(checkout_url)
                print(f"\nURL Analysis:")
                print(f"  Domain: {parsed.netloc}")
                print(f"  Path: {parsed.path}")
                if parsed.query:
                    print(f"  Parameters: {len(parsed.query.split('&'))} query parameters")
            except:
                pass
                
        else:
            print("Could not obtain checkout URL")
            print("Possible reasons:")
            print("- Product selection failed")
            print("- Login required but not completed")
            print("- Checkout flow encountered issues")
            print("- Site protection mechanisms")
            
        return checkout_url is not None
        
    except Exception as e:
        print(f"Test failed: {e}")
        return False

if __name__ == "__main__":
    success = main()
    print(f"\nTest {'PASSED' if success else 'FAILED'}")
    sys.exit(0 if success else 1)