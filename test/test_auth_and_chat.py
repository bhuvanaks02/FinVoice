#!/usr/bin/env python3
"""
Test script for authentication and chat functionality
"""

import requests
import json

# Test configuration
BASE_URL = "http://localhost:5000"

def test_user_registration():
    """Test user registration"""
    print("Testing user registration...")
    
    url = f"{BASE_URL}/api/auth/register"
    data = {
        "username": "testuser",
        "email": "test@finvoice.com",
        "password": "password123",
        "full_name": "Test User"
    }
    
    response = requests.post(url, json=data)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    
    return response.status_code == 200, response.json()

def test_user_login():
    """Test user login"""
    print("\nTesting user login...")
    
    url = f"{BASE_URL}/api/auth/login"
    data = {
        "email": "test@finvoice.com",
        "password": "password123"
    }
    
    response = requests.post(url, json=data)
    print(f"Status: {response.status_code}")
    result = response.json()
    print(f"Response: {result}")
    
    if response.status_code == 200:
        return True, result.get('access_token'), result.get('user', {}).get('user_id')
    return False, None, None

def test_chat_with_vector_storage(token, user_id):
    """Test chat functionality with vector storage"""
    print(f"\nTesting chat with vector storage (user_id: {user_id})...")
    
    url = f"{BASE_URL}/api/conversation/text"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # Test multiple messages to check vector storage
    messages = [
        "Hello, I'm testing FinVoice!",
        "Order biryani from Zomato",
        "What's my spending this month?",
        "Can you help me create a group with my friends?"
    ]
    
    for i, message in enumerate(messages, 1):
        print(f"\nSending message {i}: {message}")
        
        data = {
            "message": message,
            "conversation_id": f"test_conv_{user_id}"
        }
        
        response = requests.post(url, json=data, headers=headers)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"Response: {result.get('response', 'No response')[:100]}...")
            print(f"Actions: {result.get('actions_performed', [])}")
            print(f"Suggestions: {result.get('suggestions', [])}")
        else:
            print(f"Error: {response.text}")
            return False
    
    return True

def main():
    print("Starting FinVoice Authentication and Chat Test\n")
    
    # Step 1: Register user (might fail if exists)
    success, result = test_user_registration()
    if not success and "already exists" not in str(result.get('error', '')):
        print("Registration failed unexpectedly")
        return
    
    # Step 2: Login user
    success, token, user_id = test_user_login()
    if not success:
        print("Login failed")
        return
    
    print(f"Login successful! Token: {token[:20]}...")
    print(f"User ID: {user_id}")
    
    # Step 3: Test chat with vector storage
    success = test_chat_with_vector_storage(token, user_id)
    if success:
        print("\nAll tests passed! Authentication and vector chat working correctly.")
    else:
        print("\nChat test failed")

if __name__ == "__main__":
    main()