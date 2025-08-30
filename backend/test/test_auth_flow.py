#!/usr/bin/env python3
import requests
import json

# Test the authentication and friend requests flow
BASE_URL = "http://localhost:5000"

def test_auth_flow():
    print("🔐 Testing Authentication Flow...")
    
    # Step 1: Try to register a test user first
    print("\n1. Trying to register test user...")
    register_data = {
        "username": "testuser",
        "email": "testuser@example.com",
        "password": "password123",
        "full_name": "Test User"
    }
    
    response = requests.post(f"{BASE_URL}/api/auth/register", json=register_data)
    print(f"Register Response Status: {response.status_code}")
    print(f"Register Response: {response.text}")
    
    # Step 2: Try different login credentials
    test_credentials = [
        {"email": "kat25@example.com", "password": "password123"},
        {"email": "sam25@example.com", "password": "password123"},
        {"username": "kat25", "password": "password123"},
        {"username": "sam25", "password": "password123"},
        {"email": "testuser@example.com", "password": "password123"},
        {"username": "testuser", "password": "password123"}
    ]
    
    for i, creds in enumerate(test_credentials, 1):
        print(f"\n{i}. Trying login with: {creds}")
        response = requests.post(f"{BASE_URL}/api/auth/login", json=creds)
        print(f"   Login Response Status: {response.status_code}")
        
        if response.status_code == 200:
            login_result = response.json()
            print("   ✅ Login successful!")
            print(f"   User: {login_result['user']['username']}")
            print(f"   Token: {login_result['access_token'][:20]}...")
            
            # Step 3: Get friend requests with token
            print("\n3. Getting friend requests...")
            headers = {
                "Authorization": f"Bearer {login_result['access_token']}",
                "Content-Type": "application/json"
            }
            
            response = requests.get(f"{BASE_URL}/api/friends/requests", headers=headers)
            print(f"Friend Requests Response Status: {response.status_code}")
            
            if response.status_code == 200:
                requests_result = response.json()
                print("✅ Friend requests retrieved successfully!")
                print(f"Number of requests: {requests_result['count']}")
                if requests_result['requests']:
                    for req in requests_result['requests']:
                        print(f"  - Request from: {req['requester_username']} ({req['requester_email']})")
                else:
                    print("  - No pending requests")
            else:
                print(f"❌ Failed to get friend requests: {response.text}")
                
            # Step 4: Get friends list
            print("\n4. Getting friends list...")
            response = requests.get(f"{BASE_URL}/api/friends", headers=headers)
            print(f"Friends Response Status: {response.status_code}")
            
            if response.status_code == 200:
                friends_result = response.json()
                print("✅ Friends list retrieved successfully!")
                print(f"Number of friends: {friends_result.get('total_friends', 0)}")
                print(f"Pending requests: {friends_result.get('pending_requests_count', 0)}")
            else:
                print(f"❌ Failed to get friends: {response.text}")
            
            break
        else:
            print(f"   ❌ Login failed: {response.text}")

if __name__ == "__main__":
    test_auth_flow()
