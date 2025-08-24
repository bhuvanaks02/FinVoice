#!/usr/bin/env python3
"""
Check actual database schema
"""

from main import get_db_connection
from psycopg2.extras import RealDictCursor

def check_schema():
    """Check the actual database schema"""
    print("🔍 Checking Database Schema...")
    
    try:
        conn = get_db_connection()
        if not conn:
            print("❌ Database connection failed")
            return
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Check what tables exist
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_name LIKE '%group%'
            ORDER BY table_name
        """)
        group_tables = cursor.fetchall()
        
        print("📋 Group-related tables found:")
        for table in group_tables:
            print(f"   - {table['table_name']}")
        
        # Check expense_groups table structure
        cursor.execute("""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns 
            WHERE table_name = 'expense_groups'
            ORDER BY ordinal_position
        """)
        expense_groups_columns = cursor.fetchall()
        
        print("\n📋 expense_groups table columns:")
        for col in expense_groups_columns:
            print(f"   - {col['column_name']} ({col['data_type']}) {'NULL' if col['is_nullable'] == 'YES' else 'NOT NULL'}")
        
        # Check groups table structure (if it exists)
        cursor.execute("""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns 
            WHERE table_name = 'groups'
            ORDER BY ordinal_position
        """)
        groups_columns = cursor.fetchall()
        
        if groups_columns:
            print("\n📋 groups table columns:")
            for col in groups_columns:
                print(f"   - {col['column_name']} ({col['data_type']}) {'NULL' if col['is_nullable'] == 'YES' else 'NOT NULL'}")
        else:
            print("\n❌ groups table does not exist")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"❌ Schema check failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    check_schema()
