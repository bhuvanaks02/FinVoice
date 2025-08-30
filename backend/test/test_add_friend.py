#!/usr/bin/env python3
"""Test script to debug add friend to group functionality"""

import requests
import json

# Test configuration
BASE_URL = "http://localhost:5000"
TEST_EMAIL = "testuser1@example.com"
TEST_PASSWORD = "password123"

def test_add_friend_to_group():
    """Test adding a friend to a group"""
    
    # Step 1: Login to get token
    print("Step 1: Logging in...")
    login_data = {
        "email": TEST_EMAIL,
        "password": TEST_PASSWORD
    }
    
    response = requests.post(f"{BASE_URL}/api/auth/login", json=login_data)
    if response.status_code != 200:
        print(f"Login failed: {response.status_code} - {response.text}")
        return False
    
    auth_data = response.json()
    token = auth_data.get('access_token')
    user_id = auth_data.get('user', {}).get('user_id')
    
    if not token:
        print("No token received from login")
        return False
    
    print(f"Login successful. User ID: {user_id}")
    
    # Headers for authenticated requests
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    
    # Step 2: Get user's groups
    print("\nStep 2: Getting user's groups...")
    response = requests.get(f"{BASE_URL}/api/groups", headers=headers)
    if response.status_code != 200:
        print(f"Failed to get groups: {response.status_code} - {response.text}")
        return False
    
    groups_data = response.json()
    groups = groups_data.get('groups', [])
    
    if not groups:
        print("No groups found. Creating a test group first...")
        create_data = {
            "name": "Test Group for Friend Addition",
            "description": "Testing friend addition functionality"
        }
        
        response = requests.post(f"{BASE_URL}/api/groups", json=create_data, headers=headers)
        if response.status_code != 201:
            print(f"Failed to create group: {response.status_code} - {response.text}")
            return False
        
        group_data = response.json()
        test_group_id = group_data.get('group', {}).get('id')
        print(f"Created test group with ID: {test_group_id}")
    else:
        test_group_id = groups[0]['id']
        print(f"Using existing group with ID: {test_group_id}")
    
    # Step 3: Get user's friends
    print("\nStep 3: Getting user's friends...")
    response = requests.get(f"{BASE_URL}/api/friends", headers=headers)
    if response.status_code != 200:
        print(f"Failed to get friends: {response.status_code} - {response.text}")
        return False
    
    friends_data = response.json()
    friends = friends_data.get('friends', [])
    
    if not friends:
        print("No friends found. Cannot test friend addition without friends.")
        print("Suggestion: Add some friends first via the application")
        return False
    
    friend_to_add = friends[0]
    friend_id = friend_to_add['id']
    friend_username = friend_to_add.get('username', 'Unknown')
    
    print(f"Found friend to add: {friend_username} (ID: {friend_id})")
    
    # Step 4: Add friend to group
    print(f"\nStep 4: Adding friend {friend_username} to group {test_group_id}...")
    add_data = {
        "friend_id": friend_id
    }
    
    response = requests.post(f"{BASE_URL}/api/groups/{test_group_id}/add-member", 
                           json=add_data, headers=headers)
    
    print(f"Response status: {response.status_code}")
    print(f"Response body: {response.text}")
    
    if response.status_code == 200:
        print("✅ Successfully added friend to group!")
        return True
    else:
        print(f"❌ Failed to add friend to group: {response.status_code}")
        try:
            error_data = response.json()
            print(f"Error details: {error_data}")
        except:
            print(f"Error response: {response.text}")
        return False

if __name__ == "__main__":
    print("=== Testing Add Friend to Group Functionality ===")
    success = test_add_friend_to_group()
    print(f"\nTest {'PASSED' if success else 'FAILED'}")