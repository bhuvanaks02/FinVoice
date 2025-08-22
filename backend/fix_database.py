#!/usr/bin/env python3
"""
Fix database schema to match expectations
"""

import os
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()

def get_db_connection():
    """Get PostgreSQL database connection"""
    try:
        # Try DATABASE_URL first (for Neon/Heroku style), then individual params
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

def fix_database():
    """Fix database schema issues"""
    conn = get_db_connection()
    if not conn:
        print("Failed to connect to database")
        return False
    
    cursor = conn.cursor()
    
    try:
        # Add user_id column to users table if it doesn't exist
        cursor.execute("""
            ALTER TABLE users 
            ADD COLUMN IF NOT EXISTS user_id VARCHAR(255) UNIQUE
        """)
        
        # Update existing users to have user_id values 
        cursor.execute("""
            UPDATE users 
            SET user_id = id::text 
            WHERE user_id IS NULL
        """)
        
        # Now let's check what we have
        cursor.execute("SELECT * FROM users LIMIT 5")
        users = cursor.fetchall()
        print(f"Found {len(users)} users:")
        for user in users:
            print(f"  - {user['username']} ({user.get('user_id', 'no user_id')})")
        
        conn.commit()
        print("Database schema fixed successfully!")
        
        return True
        
    except Exception as e:
        print(f"Error fixing database: {e}")
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    print("Fixing FinVoice database schema...")
    if fix_database():
        print("Database fix completed successfully!")
    else:
        print("Database fix failed!")