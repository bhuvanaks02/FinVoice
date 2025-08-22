#!/usr/bin/env python3
"""
Initialize database tables for FinVoice Phase 1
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

def create_tables():
    """Create all necessary tables"""
    conn = get_db_connection()
    if not conn:
        print("Failed to connect to database")
        return False
    
    cursor = conn.cursor()
    
    try:
        # Friendships table (without foreign key constraints for now)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS friendships (
                id SERIAL PRIMARY KEY,
                requester_id VARCHAR(255) NOT NULL,
                addressee_id VARCHAR(255) NOT NULL,
                status VARCHAR(20) DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(requester_id, addressee_id)
            )
        """)
        
        # Groups table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS groups (
                id SERIAL PRIMARY KEY,
                group_id VARCHAR(255) UNIQUE NOT NULL,
                name VARCHAR(255) NOT NULL,
                description TEXT,
                created_by VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Group members table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS group_members (
                id SERIAL PRIMARY KEY,
                group_id VARCHAR(255) NOT NULL,
                user_id VARCHAR(255) NOT NULL,
                role VARCHAR(20) DEFAULT 'member',
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(group_id, user_id)
            )
        """)
        
        # Orders table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id SERIAL PRIMARY KEY,
                order_id VARCHAR(255) UNIQUE NOT NULL,
                user_id VARCHAR(255) NOT NULL,
                platform VARCHAR(100) NOT NULL,
                status VARCHAR(50) DEFAULT 'pending',
                amount DECIMAL(10,2),
                items TEXT[],
                eta TIMESTAMP,
                placed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP,
                tracking_data JSONB
            )
        """)
        
        # Expenses table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id SERIAL PRIMARY KEY,
                expense_id VARCHAR(255) UNIQUE NOT NULL,
                user_id VARCHAR(255) NOT NULL,
                group_id VARCHAR(255),
                order_id VARCHAR(255),
                amount DECIMAL(10,2) NOT NULL,
                category VARCHAR(100),
                description TEXT,
                date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                split_data JSONB
            )
        """)
        
        # Budget categories table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS budget_categories (
                id SERIAL PRIMARY KEY,
                user_id VARCHAR(255) NOT NULL,
                category VARCHAR(100) NOT NULL,
                budget_amount DECIMAL(10,2) NOT NULL,
                spent_amount DECIMAL(10,2) DEFAULT 0,
                period VARCHAR(20) DEFAULT 'month',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, category, period)
            )
        """)
        
        # Voice conversations table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id SERIAL PRIMARY KEY,
                conversation_id VARCHAR(255) UNIQUE NOT NULL,
                user_id VARCHAR(255) NOT NULL,
                messages JSONB[] DEFAULT '{}',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        print("All tables created successfully!")
        
        # Create some indexes for better performance
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_friendships_requester ON friendships(requester_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_friendships_addressee ON friendships(addressee_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_user ON orders(user_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_expenses_user ON expenses(user_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_expenses_amount ON expenses(amount)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_budget_user ON budget_categories(user_id)")
        
        conn.commit()
        print("All indexes created successfully!")
        
        return True
        
    except Exception as e:
        print(f"Error creating tables: {e}")
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    print("Initializing FinVoice database tables...")
    if create_tables():
        print("Database initialization completed successfully!")
    else:
        print("Database initialization failed!")