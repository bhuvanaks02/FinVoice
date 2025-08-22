#!/usr/bin/env python3
"""
Simple test for registration functionality
"""
import requests
import json
import time
import subprocess
import sys
import os

def start_server():
    """Start the server"""
    os.chdir("C:/Users/JARVIS/Desktop/FinVoice/backend")
    return subprocess.Popen([sys.executable, "main.py"], 
                          stdout=subprocess.PIPE, 
                          stderr=subprocess.PIPE)

def test_registration():
    """Test the registration endpoint"""
    # Start server
    print("Starting server...")
    server_process = start_server()
    
    # Wait for server to start
    time.sleep(15)
    
    try:
        # Test registration
        print("Testing registration...")
        url = "http://localhost:5000/api/auth/register"
        data = {
            "username": "testuser123",
            "email": "test123@example.com",
            "password": "TestPass123!",
            "firstName": "Test",
            "lastName": "User"
        }
        
        response = requests.post(url, json=data, timeout=10)
        print(f"Response status: {response.status_code}")
        print(f"Response body: {response.text}")
        
        if response.status_code == 201:
            print("✅ Registration successful!")
            return True
        else:
            print("❌ Registration failed!")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False
    finally:
        # Stop server
        print("Stopping server...")
        server_process.terminate()
        try:
            server_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server_process.kill()

if __name__ == "__main__":
    success = test_registration()
    sys.exit(0 if success else 1)