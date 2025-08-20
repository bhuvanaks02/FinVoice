#!/usr/bin/env python3
"""
Simple test for authentication endpoints
"""
import requests
import json
import time

def test_auth():
    """Test the auth endpoints"""
    base_url = "http://localhost:5000/api/auth"
    
    # Test registration with valid data
    print("Testing registration...")
    import time
    unique_id = str(int(time.time()))
    reg_data = {
        "username": f"testuser{unique_id}",
        "email": f"test{unique_id}@example.com",
        "password": "TestPass123!",
        "firstName": "Test",
        "lastName": "User"
    }
    
    try:
        response = requests.post(f"{base_url}/register", json=reg_data, timeout=10)
        print(f"Registration Response status: {response.status_code}")
        print(f"Registration Response body: {response.text}")
        
        if response.status_code == 201:
            print("Registration successful!")
            
            # Test login
            print("\nTesting login...")
            login_data = {
                "email_or_username": f"test{unique_id}@example.com",
                "password": "TestPass123!"
            }
            
            response = requests.post(f"{base_url}/login", json=login_data, timeout=10)
            print(f"Login Response status: {response.status_code}")
            print(f"Login Response body: {response.text}")
            
            if response.status_code == 200:
                print("Login successful!")
                return True
            else:
                print("Login failed!")
                return False
        else:
            print("Registration failed!")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"Request failed: {e}")
        return False
    except Exception as e:
        print(f"Error: {e}")
        return False

if __name__ == "__main__":
    success = test_auth()
    print(f"Test result: {'PASS' if success else 'FAIL'}")