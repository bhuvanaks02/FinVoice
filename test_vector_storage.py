#!/usr/bin/env python3
"""
Test vector storage directly
"""

import requests
import json
import time

# Test configuration
BASE_URL = "http://localhost:5000"

def test_multiple_conversations():
    """Test multiple conversations to verify vector storage and retrieval"""
    print("Testing vector storage with multiple conversations...")
    
    # Login first
    login_url = f"{BASE_URL}/api/auth/login"
    login_data = {
        "email": "testfinvoice@example.com",
        "password": "testpassword123"
    }
    
    response = requests.post(login_url, json=login_data)
    if response.status_code != 200:
        print(f"Login failed: {response.json()}")
        return False
    
    result = response.json()
    token = result.get('access_token')
    user_id = result.get('user', {}).get('user_id')
    
    print(f"Logged in as user: {user_id}")
    
    url = f"{BASE_URL}/api/conversation/text"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # Test conversation flow that should build context
    conversation_flow = [
        {
            "message": "Hi! I want to order biryani from Zomato",
            "expected_in_response": ["biryani", "zomato", "order"]
        },
        {
            "message": "Make it for 2 people",
            "expected_in_response": ["2", "people", "biryani"]
        },
        {
            "message": "What was I ordering earlier?",
            "expected_in_response": ["biryani", "earlier", "order"]
        }
    ]
    
    for i, turn in enumerate(conversation_flow, 1):
        print(f"\n--- Conversation Turn {i} ---")
        print(f"User: {turn['message']}")
        
        data = {
            "message": turn['message'],
            "conversation_id": f"vector_test_{user_id}"
        }
        
        response = requests.post(url, json=data, headers=headers)
        
        if response.status_code == 200:
            result = response.json()
            ai_response = result.get('response', '')
            print(f"AI: {ai_response}")
            
            # Check if response shows context awareness
            context_aware = any(keyword.lower() in ai_response.lower() 
                              for keyword in turn.get('expected_in_response', []))
            
            print(f"Context Awareness: {'✓' if context_aware else '✗'}")
            print(f"Actions: {result.get('actions_performed', [])}")
            
            # Small delay to allow vector storage to complete
            time.sleep(1)
        else:
            print(f"Error: {response.text}")
            return False
    
    return True

def main():
    print("Vector Storage Test\n")
    success = test_multiple_conversations()
    if success:
        print("\nVector storage test completed!")
    else:
        print("\nVector storage test failed!")

if __name__ == "__main__":
    main()