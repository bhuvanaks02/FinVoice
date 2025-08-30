#!/usr/bin/env python3
"""
Script to completely reset the database and recreate all tables with VARCHAR schema
"""

import os
import sys
import psycopg2
from psycopg2.extras import RealDictCursor

# Add the backend directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def reset_database():
    try:
        # Get connection using environment variables
        database_url = os.getenv('DATABASE_URL')
        if database_url:
            conn = psycopg2.connect(database_url)
        else:
            conn = psycopg2.connect(
                host=os.getenv('DB_HOST', 'localhost'),
                database=os.getenv('DB_NAME', 'finvoice'),
                user=os.getenv('DB_USER', 'postgres'),
                password=os.getenv('DB_PASSWORD', 'password'),
                port=os.getenv('DB_PORT', '5432')
            )
        
        conn.autocommit = True
        cursor = conn.cursor()
        
        print("Dropping all existing tables...")
        
        # Drop all tables in the correct order (due to foreign key constraints)
        cursor.execute("""
            DROP TABLE IF EXISTS 
                user_dashboard_budgets,
                user_dashboard_summary,
                group_expenses,
                expenses,
                group_members,
                expense_groups,
                budget_categories,
                conversations,
                orders,
                friendships,
                users
            CASCADE;
        """)
        
        # Drop any functions
        cursor.execute("DROP FUNCTION IF EXISTS update_dashboard_summary() CASCADE;")
        
        print("All tables and functions dropped successfully!")
        
        # Now run the database initialization
        print("Recreating tables with VARCHAR schema...")
        from init_database import create_tables
        
        if create_tables():
            print("Database reset completed successfully!")
        else:
            print("Database reset failed!")
            
    except Exception as e:
        print(f"ERROR resetting database: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("Resetting FinVoice database...")
    reset_database()
