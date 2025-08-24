#!/usr/bin/env python3
"""
Comprehensive Test Script for All Functionality
Tests friends, groups, and Uber booking without restarting server
"""

import requests
import json
import asyncio
from services.uber_cab_booking import book_uber_cab

BASE_URL = "http://localhost:5000"

def test_auth_and_get_token():
    """Test authentication and get a valid token"""
    print("🔐 Testing Authentication...")
    
    # Try to login with existing user
    login_data = {
        "email": "goldieee0@gmail.com",
        "password": "IamIIamsam25#"
    }
    
    response = requests.post(f"{BASE_URL}/api/auth/login", json=login_data)
    print(f"Login Response Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        token = result['access_token']
        user_id = result['user'].get('id', result['user'].get('user_id'))
        print(f"✅ Login successful! User: {result['user']['username']}")
        return token, user_id
    else:
        print(f"❌ Login failed: {response.text}")
        return None, None

def test_friends_functionality(token):
    """Test friends functionality"""
    print("\n👥 Testing Friends Functionality...")
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # Test get friends
    print("1. Testing get friends...")
    response = requests.get(f"{BASE_URL}/api/friends", headers=headers)
    print(f"   Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"   ✅ Friends retrieved: {result.get('total_friends', 0)} friends")
        if result.get('friends'):
            for friend in result['friends']:
                print(f"      - {friend.get('full_name', 'Unknown')} (@{friend.get('username', 'unknown')})")
    else:
        print(f"   ❌ Failed: {response.text}")
    
    # Test get friend requests
    print("\n2. Testing get friend requests...")
    response = requests.get(f"{BASE_URL}/api/friends/requests", headers=headers)
    print(f"   Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"   ✅ Friend requests: {result.get('count', 0)} pending")
    else:
        print(f"   ❌ Failed: {response.text}")
    
    # Test search users
    print("\n3. Testing search users...")
    response = requests.get(f"{BASE_URL}/api/friends/search?q=sam25", headers=headers)
    print(f"   Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"   ✅ Search results: {len(result.get('users', []))} users found")
    else:
        print(f"   ❌ Failed: {response.text}")

def test_groups_functionality(token):
    """Test groups functionality"""
    print("\n👥 Testing Groups Functionality...")
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # Test get groups
    print("1. Testing get groups...")
    response = requests.get(f"{BASE_URL}/api/groups", headers=headers)
    print(f"   Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"   ✅ Groups retrieved: {result.get('total_groups', 0)} groups")
        if result.get('groups'):
            for group in result['groups']:
                print(f"      - {group.get('name', 'Unknown')} ({group.get('member_count', 0)} members)")
                if group.get('members'):
                    for member in group['members']:
                        print(f"        • {member.get('full_name', 'Unknown')} ({member.get('role', 'member')})")
    else:
        print(f"   ❌ Failed: {response.text}")
    
    # Test create group
    print("\n2. Testing create group...")
    group_data = {
        "name": "Test Group",
        "description": "Test group for functionality testing"
    }
    
    response = requests.post(f"{BASE_URL}/api/groups/create", json=group_data, headers=headers)
    print(f"   Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        group_id = result['group']['id']
        print(f"   ✅ Group created: {result['group']['name']} (ID: {group_id})")
        
        # Test get group members
        print("\n3. Testing get group members...")
        response = requests.get(f"{BASE_URL}/api/groups/{group_id}/members", headers=headers)
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"   ✅ Group members: {len(result.get('members', []))} members")
            for member in result.get('members', []):
                print(f"      - {member.get('full_name', 'Unknown')} ({member.get('role', 'member')})")
        else:
            print(f"   ❌ Failed: {response.text}")
            
    else:
        print(f"   ❌ Failed: {response.text}")

def test_uber_booking():
    """Test Uber booking functionality"""
    print("\n🚗 Testing Uber Booking Functionality...")
    
    # Test booking data
    booking_data = {
        "pickup_location": "Airport Road, Bangalore",
        "dropoff_location": "MG Road, Bangalore",
        "ride_type": "UberGo",
        "payment_method": "Default"
    }
    
    print(f"📋 Booking Data: {json.dumps(booking_data, indent=2)}")
    print("🔄 Starting Uber booking test...")
    
    try:
        # Run async function
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(book_uber_cab(booking_data))
            print(f"📊 Booking Result Status: {result.get('success', False)}")
            
            if result.get('success'):
                print("✅ Uber booking test successful!")
                print(f"🔗 Payment URL: {result.get('payment_url', 'N/A')}")
                print(f"📄 Page Title: {result.get('page_title', 'N/A')}")
                print(f"💳 Payment Page Reached: {result.get('payment_page_reached', False)}")
            else:
                print(f"❌ Uber booking failed: {result.get('error', 'Unknown error')}")
                
        finally:
            loop.close()
            
    except Exception as e:
        print(f"❌ Uber booking test failed with exception: {e}")
        import traceback
        traceback.print_exc()

def test_database_queries():
    """Test direct database queries to verify schema"""
    print("\n🗄️ Testing Database Queries...")
    
    try:
        from main import get_db_connection
        from psycopg2.extras import RealDictCursor
        
        conn = get_db_connection()
        if not conn:
            print("❌ Database connection failed")
            return
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Test users table
        print("1. Testing users table...")
        cursor.execute("SELECT id, username, email, full_name FROM users LIMIT 3")
        users = cursor.fetchall()
        print(f"   ✅ Found {len(users)} users")
        for user in users:
            print(f"      - {user['username']} ({user['full_name']})")
        
        # Test friendships table
        print("\n2. Testing friendships table...")
        cursor.execute("SELECT id, requester_id, addressee_id, status FROM friendships LIMIT 3")
        friendships = cursor.fetchall()
        print(f"   ✅ Found {len(friendships)} friendships")
        for friendship in friendships:
            print(f"      - {friendship['requester_id']} → {friendship['addressee_id']} ({friendship['status']})")
        
        # Test expense_groups table
        print("\n3. Testing expense_groups table...")
        cursor.execute("SELECT id, name, description, created_by FROM expense_groups LIMIT 3")
        groups = cursor.fetchall()
        print(f"   ✅ Found {len(groups)} groups")
        for group in groups:
            print(f"      - {group['name']} (ID: {group['id']})")
        
        # Test group_members table
        print("\n4. Testing group_members table...")
        cursor.execute("SELECT group_id, user_id, role FROM group_members LIMIT 3")
        members = cursor.fetchall()
        print(f"   ✅ Found {len(members)} group members")
        for member in members:
            print(f"      - Group: {member['group_id']}, User: {member['user_id']}, Role: {member['role']}")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        import traceback
        traceback.print_exc()

def main():
    """Run all tests"""
    print("🧪 Starting Comprehensive Functionality Tests...")
    print("=" * 60)
    
    # Test authentication
    token, user_id = test_auth_and_get_token()
    if not token:
        print("❌ Authentication failed, cannot proceed with other tests")
        return
    
    # Test database queries
    test_database_queries()
    
    # Test friends functionality
    test_friends_functionality(token)
    
    # Test groups functionality
    test_groups_functionality(token)
    
    # Test Uber booking (this will open a browser)
    print("\n⚠️ Uber booking test will open a browser window...")
    user_input = input("Continue with Uber booking test? (y/n): ")
    if user_input.lower() == 'y':
        test_uber_booking()
    else:
        print("⏭️ Skipping Uber booking test")
    
    print("\n" + "=" * 60)
    print("✅ All tests completed!")

if __name__ == "__main__":
    main()
