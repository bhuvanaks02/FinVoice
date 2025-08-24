#!/usr/bin/env python3
"""
Setup test users for functionality testing
"""

import requests
import json
from main import get_db_connection
from psycopg2.extras import RealDictCursor

BASE_URL = "http://localhost:5000"

def check_existing_users():
    """Check what users exist in the database"""
    print("🔍 Checking existing users...")
    
    try:
        conn = get_db_connection()
        if not conn:
            print("❌ Database connection failed")
            return
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        cursor.execute("SELECT id, username, email, full_name FROM users ORDER BY created_at")
        users = cursor.fetchall()
        
        print(f"📊 Found {len(users)} users in database:")
        for user in users:
            print(f"   - {user['username']} ({user['email']}) - {user['full_name']}")
        
        cursor.close()
        conn.close()
        
        return users
        
    except Exception as e:
        print(f"❌ Error checking users: {e}")
        return []

def create_test_user():
    """Create a test user for testing"""
    print("\n👤 Creating test user...")
    
    # Try to register a test user
    register_data = {
        "username": "testuser",
        "email": "testuser@example.com",
        "password": "password123",
        "full_name": "Test User"
    }
    
    response = requests.post(f"{BASE_URL}/api/auth/register", json=register_data)
    print(f"Register Response Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ Test user created: {result['user']['username']}")
        return result['user']['email'], "password123"
    else:
        print(f"❌ Failed to create test user: {response.text}")
        return None, None

def test_login(email, password):
    """Test login with the given credentials"""
    print(f"\n🔐 Testing login with {email}...")
    
    login_data = {
        "email": email,
        "password": password
    }
    
    response = requests.post(f"{BASE_URL}/api/auth/login", json=login_data)
    print(f"Login Response Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ Login successful! User: {result['user']['username']}")
        return result['access_token'], result['user'].get('id', result['user'].get('user_id'))
    else:
        print(f"❌ Login failed: {response.text}")
        return None, None

def main():
    """Main setup function"""
    print("🔧 Setting up test users...")
    print("=" * 50)
    
    # Check existing users
    users = check_existing_users()
    
    if not users:
        print("📝 No users found, creating test user...")
        email, password = create_test_user()
        if not email:
            print("❌ Failed to create test user")
            return
        token, user_id = test_login(email, password)
    else:
        # Try different users with correct passwords
        test_users = [
            ("sam25", "goldieee0@gmail.com", "IamIIamsam25#"),
            ("kat25", "wepapz25@gmail.com", "password123"),
            ("testuser", "test@example.com", "password123"),
            ("admin", "admin@finvoice.com", "password123"),
            ("sam", "sameerkatte@gmail.com", "password123")
        ]
        
        token, user_id = None, None
        for username, email, password in test_users:
            print(f"📝 Trying user: {username} ({email})")
            token, user_id = test_login(email, password)
            if token:
                print(f"✅ Success with user: {username}")
                break
        
        # If all fail, create a new test user
        if not token:
            print("📝 All existing users failed, creating new test user...")
            email, password = create_test_user()
            if email:
                token, user_id = test_login(email, password)
    
    if token:
        print(f"\n✅ Setup complete! Ready for testing with user: {email}")
        print(f"Token: {token[:20]}...")
        print(f"User ID: {user_id}")
    else:
        print("\n❌ Setup failed - cannot proceed with testing")

if __name__ == "__main__":
    main()
