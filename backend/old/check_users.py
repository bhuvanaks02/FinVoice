#!/usr/bin/env python3
"""Check what users exist in the database"""

import psycopg2
from psycopg2.extras import RealDictCursor
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def get_db_connection():
    """Get database connection"""
    try:
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST"),
            database=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            port=os.getenv("DB_PORT", 5432),
            cursor_factory=RealDictCursor
        )
        return conn
    except Exception as e:
        print(f"Database connection failed: {e}")
        return None

def check_users():
    """Check what users exist"""
    conn = get_db_connection()
    if not conn:
        print("Failed to connect to database")
        return
    
    cursor = conn.cursor()
    
    # Get all users
    cursor.execute("SELECT id, username, email, full_name, created_at FROM users ORDER BY created_at DESC LIMIT 10")
    users = cursor.fetchall()
    
    print("=== Existing Users ===")
    if users:
        for user in users:
            print(f"ID: {user[\"id\"]}")
            print(f"Username: {user[\"username\"]}")
            print(f"Email: {user[\"email\"]}")
            print(f"Full Name: {user[\"full_name\"]}")
            print(f"Created: {user[\"created_at\"]}")
            print("-" * 40)
    else:
        print("No users found in database")
    
    cursor.close()
    conn.close()

if __name__ == "__main__":
    check_users()
