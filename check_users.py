#!/usr/bin/env python3
"""
Check users in database
"""

import os
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()

def get_db_connection():
    """Get PostgreSQL database connection"""
    try:
        database_url = os.getenv('DATABASE_URL')
        if database_url:
            conn = psycopg2.connect(database_url)
        else:
            conn = psycopg2.connect(
                host=os.getenv('DB_HOST', 'localhost'),
                database=os.getenv('DB_NAME', 'finvoice'),
                user=os.getenv('DB_USER', 'postgres'),
                password=os.getenv('DB_PASSWORD', 'password'),
                port=os.getenv('DB_PORT', '5432'),
                sslmode='require'
            )
        conn.cursor_factory = RealDictCursor
        return conn
    except Exception as e:
        print(f"Database connection failed: {e}")
        return None

def check_users():
    """Check existing users"""
    conn = get_db_connection()
    if not conn:
        return
    
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, email, full_name, created_at FROM users ORDER BY created_at DESC LIMIT 10")
    users = cursor.fetchall()
    
    print("Existing users in database:")
    for user in users:
        print(f"- ID: {user['id']}, Username: {user['username']}, Email: {user['email']}, Full Name: {user['full_name']}, Created: {user['created_at']}")
    
    conn.close()

if __name__ == "__main__":
    check_users()