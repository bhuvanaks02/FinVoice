#!/usr/bin/env python3
"""
Quick test to verify group creation functionality
"""

import requests
import json

BASE_URL = "http://localhost:5000"

def test_group_creation():
    print("Testing Group Creation Functionality")
    print("=" * 50)
    
    # Test 1: Health Check
    print("\n1. Testing backend health...")
    try:
        response = requests.get(f"{BASE_URL}/api/health", timeout=5)
        if response.status_code == 200:
            print("SUCCESS: Backend is running and healthy")
            print(f"   Response: {response.json()}")
        else:
            print(f"ERROR: Backend health check failed: {response.status_code}")
            return False
    except requests.ConnectionError:
        print("ERROR: Cannot connect to backend. Is the server running on port 8000?")
        return False
    except Exception as e:
        print(f"ERROR: Health check error: {e}")
        return False
    
    # Test 2: Create a test user and login
    print("\n2. Creating test user and logging in...")
    
    import time
    test_username = f"testuser_{int(time.time())}"
    test_password = "testpass123"
    
    # Register
    register_data = {
        'username': test_username,
        'email': f'{test_username}@example.com',
        'password': test_password,
        'name': 'Test User'
    }
    
    try:
        register_response = requests.post(f"{BASE_URL}/api/auth/register", json=register_data)
        if register_response.status_code == 201:
            print("✅ Test user registered successfully")
        else:
            print(f"❌ User registration failed: {register_response.status_code}")
            print(f"   Error: {register_response.text}")
            return False
    except Exception as e:
        print(f"❌ Registration error: {e}")
        return False
    
    # Login
    login_data = {
        'username': test_username,
        'password': test_password
    }
    
    try:
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json=login_data)
        if login_response.status_code == 200:
            login_result = login_response.json()
            access_token = login_result['access_token']
            user_id = login_result['user']['user_id']
            print("✅ Login successful")
            print(f"   User ID: {user_id}")
            print(f"   Token: {access_token[:20]}...")
        else:
            print(f"❌ Login failed: {login_response.status_code}")
            print(f"   Error: {login_response.text}")
            return False
    except Exception as e:
        print(f"❌ Login error: {e}")
        return False
    
    # Test 3: Create Group
    print("\n3. Testing group creation...")
    
    group_data = {
        'name': f'Test Group {int(time.time())}',
        'description': 'A test group created by automated test'
    }
    
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {access_token}'
    }
    
    try:
        group_response = requests.post(f"{BASE_URL}/api/groups/create", json=group_data, headers=headers)
        
        print(f"   Response status: {group_response.status_code}")
        print(f"   Response headers: {dict(group_response.headers)}")
        
        response_text = group_response.text
        print(f"   Raw response: {response_text}")
        
        if group_response.status_code == 200:
            group_result = group_response.json()
            if group_result.get('success'):
                print("✅ Group created successfully!")
                print(f"   Group ID: {group_result['group']['id']}")
                print(f"   Group Name: {group_result['group']['name']}")
                print(f"   Created By: {group_result['group']['members']}")
                return True
            else:
                print(f"❌ Group creation failed: {group_result.get('error', 'Unknown error')}")
                return False
        else:
            print(f"❌ Group creation HTTP error: {group_response.status_code}")
            print(f"   Error response: {response_text}")
            return False
    except Exception as e:
        print(f"❌ Group creation error: {e}")
        return False

def main():
    print("Starting Group Creation Test...")
    success = test_group_creation()
    
    print("\n" + "=" * 50)
    if success:
        print("🎉 ALL TESTS PASSED!")
        print("✅ Backend is working correctly")
        print("✅ Authentication is working")
        print("✅ Group creation is functional")
        print("\nThe issue might be:")
        print("1. Frontend not connecting to the right URL")
        print("2. CORS issues")
        print("3. Token storage problems in the browser")
    else:
        print("❌ TESTS FAILED!")
        print("The backend has issues that need to be fixed.")
    
    return 0 if success else 1

if __name__ == "__main__":
    exit(main())