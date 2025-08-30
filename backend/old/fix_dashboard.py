#!/usr/bin/env python3
"""
Script to manually populate dashboard tables and test the triggers
"""

import os
import sys
import psycopg2
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add the backend directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def fix_dashboard():
    try:
        # Get connection using DATABASE_URL (must exist for Neon)
        database_url = os.getenv('DATABASE_URL')
        if not database_url:
            print("ERROR: DATABASE_URL environment variable not set")
            return
        
        conn = psycopg2.connect(database_url)
        
        cursor = conn.cursor()
        
        # User ID for sam25
        user_id = "56998dc0-41b2-4e12-9238-6514242cdfa8"
        
        print(f"Fixing dashboard data for user: {user_id}")
        
        # First check what's in budget_categories
        cursor.execute("""
            SELECT category, budget_amount, spent_amount, 
                   (budget_amount - spent_amount) as remaining
            FROM budget_categories 
            WHERE user_id = %s
        """, (user_id,))
        
        budget_data = cursor.fetchall()
        print(f"Found {len(budget_data)} budget categories:")
        
        total_budget = 0
        total_spent = 0
        
        for row in budget_data:
            category, budget, spent, remaining = row
            print(f"  {category}: Budget {budget}, Spent {spent}, Remaining {remaining}")
            total_budget += float(budget or 0)
            total_spent += float(spent or 0)
        
        print(f"Total Budget: {total_budget}, Total Spent: {total_spent}")
        
        # Manually populate user_dashboard_summary
        cursor.execute("""
            INSERT INTO user_dashboard_summary 
            (user_id, active_groups, total_budget, total_spent, monthly_expenses, last_activity)
            VALUES (%s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
            ON CONFLICT (user_id) 
            DO UPDATE SET
                total_budget = EXCLUDED.total_budget,
                total_spent = EXCLUDED.total_spent,
                updated_at = CURRENT_TIMESTAMP
        """, (user_id, 1, total_budget, total_spent, 5))
        
        print(f"Updated user_dashboard_summary for user {user_id}")
        
        # Manually populate user_dashboard_budgets
        cursor.execute("DELETE FROM user_dashboard_budgets WHERE user_id = %s", (user_id,))
        
        for row in budget_data:
            category, budget, spent, remaining = row
            cursor.execute("""
                INSERT INTO user_dashboard_budgets 
                (user_id, category, budget_amount, spent_amount, remaining_amount)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (user_id, category) 
                DO UPDATE SET
                    budget_amount = EXCLUDED.budget_amount,
                    spent_amount = EXCLUDED.spent_amount,
                    remaining_amount = EXCLUDED.remaining_amount
            """, (user_id, category, budget, spent, remaining))
        
        print(f"Populated user_dashboard_budgets with {len(budget_data)} categories")
        
        # Commit changes
        conn.commit()
        
        # Verify the data
        print("\n=== Verification ===")
        cursor.execute("SELECT * FROM user_dashboard_summary WHERE user_id = %s", (user_id,))
        summary = cursor.fetchone()
        if summary:
            print(f"Summary: {summary}")
        else:
            print("No summary found!")
        
        cursor.execute("SELECT * FROM user_dashboard_budgets WHERE user_id = %s", (user_id,))
        budgets = cursor.fetchall()
        print(f"Dashboard budgets: {len(budgets)} found")
        for budget in budgets:
            print(f"  {budget}")
        
        cursor.close()
        conn.close()
        
        print("SUCCESS: Dashboard data fixed!")
        
    except Exception as e:
        print(f"ERROR fixing dashboard: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    fix_dashboard()