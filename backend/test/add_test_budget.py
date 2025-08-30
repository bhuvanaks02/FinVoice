#!/usr/bin/env python3
"""
Test script to add sample budget data for the dashboard
"""

import os
import sys
import psycopg2
from datetime import datetime

# Add the backend directory to path to import from main
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import the database connection function from main
from main import get_db_connection

def add_test_budget():
    try:
        # Get connection using same method as main.py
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
        
        if not conn:
            print("ERROR: Could not connect to database")
            return
        cursor = conn.cursor()
        
        # Use the specific user ID for sam25 (logged in user)
        user_id = "56998dc0-41b2-4e12-9238-6514242cdfa8"
        print(f"Adding test budget data for user: {user_id}")
        
        # Add sample budget categories
        budget_data = [
            ('food', 800.00, 650.00),
            ('transportation', 500.00, 425.00),
            ('entertainment', 300.00, 225.00),
            ('shopping', 400.00, 380.00),
            ('bills', 600.00, 600.00)
        ]
        
        for category, budget_amount, spent_amount in budget_data:
            cursor.execute("""
                INSERT INTO budget_categories (user_id, category, budget_amount, spent_amount, period)
                VALUES (%s, %s, %s, %s, 'month')
                ON CONFLICT (user_id, category, period)
                DO UPDATE SET
                    budget_amount = EXCLUDED.budget_amount,
                    spent_amount = EXCLUDED.spent_amount,
                    updated_at = CURRENT_TIMESTAMP
            """, (user_id, category, budget_amount, spent_amount))
            
            print(f"Added {category}: Budget Rs.{budget_amount}, Spent Rs.{spent_amount}")
        
        # Create a sample group for the user
        cursor.execute("""
            INSERT INTO expense_groups (id, name, description, creator_id)
            VALUES (gen_random_uuid(), 'Weekend Trip', 'Group expenses for weekend getaway', %s)
            ON CONFLICT DO NOTHING
        """, (user_id,))
        
        # Add user to the group as admin
        cursor.execute("""
            INSERT INTO group_members (group_id, user_id, role)
            SELECT eg.id, %s, 'admin'
            FROM expense_groups eg 
            WHERE eg.creator_id = %s
            ON CONFLICT (group_id, user_id) DO NOTHING
        """, (user_id, user_id))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        print("SUCCESS: Test budget data added successfully!")
        print("Dashboard should now show real data from the database.")
        
    except Exception as e:
        print(f"ERROR adding test data: {e}")

if __name__ == "__main__":
    add_test_budget()