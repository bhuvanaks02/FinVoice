#!/usr/bin/env python3
"""
Simple auth test with existing user
"""

import requests
import json

# Test configuration
BASE_URL = "http://localhost:5000"

def test_with_new_user():
    """Test with a completely new user"""
    print("Creating a new user for testing...")
    
    # Register new user
    register_url = f"{BASE_URL}/api/auth/register"
    user_data = {
        "username": "testfinvoice",
        "email": "testfinvoice@example.com", 
        "password": "testpassword123",
        "full_name": "Test FinVoice User"
    }
    
    response = requests.post(register_url, json=user_data)
    print(f"Registration Status: {response.status_code}")
    register_result = response.json()
    print(f"Registration Response: {register_result}")
    
    if response.status_code != 200:
        print("Registration failed, trying to login with existing user...")
        return test_existing_user()
    
    # Login with new user
    login_url = f"{BASE_URL}/api/auth/login"
    login_data = {
        "email": "testfinvoice@example.com",
        "password": "testpassword123"
    }
    
    response = requests.post(login_url, json=login_data)
    print(f"\nLogin Status: {response.status_code}")
    login_result = response.json()
    print(f"Login Response: {login_result}")
    
    if response.status_code == 200:
        return test_chat(login_result.get('access_token'), login_result.get('user', {}).get('user_id'))
    else:
        return False

def test_existing_user():
    """Test with the known user test@test.com"""
    print("Testing with existing user: test@test.com")
    
    # Let's try common passwords for test user
    passwords = ["password", "test", "test123", "password123", "123456"]
    
    login_url = f"{BASE_URL}/api/auth/login"
    
    for password in passwords:
        print(f"\nTrying password: {password}")
        login_data = {
            "email": "test@test.com",
            "password": password
        }
        
        response = requests.post(login_url, json=login_data)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"Success! Login Response: {result}")
            return test_chat(result.get('access_token'), result.get('user', {}).get('user_id'))
        else:
            print(f"Failed: {response.json()}")
    
    print("All password attempts failed")
    return False

def test_chat(token, user_id):
    """Test chat functionality"""
    if not token or not user_id:
        print("Missing token or user_id")
        return False
    
    print(f"\nTesting chat with user_id: {user_id}")
    
    url = f"{BASE_URL}/api/conversation/text"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # Test a simple message
    data = {
        "message": "Hello FinVoice! Test message for vector storage.",
        "conversation_id": f"test_conv_{user_id}"
    }
    
    response = requests.post(url, json=data, headers=headers)
    print(f"Chat Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"Chat Response: {result.get('response', 'No response')}")
        print(f"Actions: {result.get('actions_performed', [])}")
        print(f"Conversation ID: {result.get('conversation_id')}")
        return True
    else:
        print(f"Chat Error: {response.text}")
        return False

def main():
    print("FinVoice Simple Auth & Chat Test\n")
    
    success = test_with_new_user()
    if success:
        print("\nTest passed! Auth and chat working correctly.")
    else:
        print("\nTest failed!")

if __name__ == "__main__":
    main()