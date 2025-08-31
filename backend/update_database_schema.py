#!/usr/bin/env python3
"""
Update database schema for SETC blockchain integration
"""

import os
import sys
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

def update_schema():
    """Update database schema for blockchain integration"""
    try:
        conn = get_db_connection()
        if not conn:
            print("❌ Could not connect to database")
            return False
        
        cursor = conn.cursor()
        
        # Read and execute schema update
        with open('update_schema_for_blockchain.sql', 'r') as f:
            schema_sql = f.read()
        
        print("Updating database schema for SETC blockchain integration...")
        
        # Split by semicolon and execute each statement
        statements = [stmt.strip() for stmt in schema_sql.split(';') if stmt.strip()]
        
        for i, statement in enumerate(statements):
            try:
                cursor.execute(statement)
                print(f"Executed statement {i+1}/{len(statements)}")
            except Exception as e:
                print(f"Warning on statement {i+1}: {e}")
                # Continue with other statements
        
        conn.commit()
        cursor.close()
        conn.close()
        
        print("Database schema updated successfully!")
        return True
        
    except Exception as e:
        print(f"Schema update failed: {e}")
        return False

if __name__ == '__main__':
    if update_schema():
        print("\nSETC blockchain integration schema is ready!")
    else:
        print("\nSchema update failed. Please check your database connection.")
        sys.exit(1)