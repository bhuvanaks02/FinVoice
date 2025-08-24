#!/usr/bin/env python3
"""
Check group_members table structure
"""

from main import get_db_connection
from psycopg2.extras import RealDictCursor

def check_group_members():
    """Check the group_members table structure"""
    print("🔍 Checking group_members table...")
    
    try:
        conn = get_db_connection()
        if not conn:
            print("❌ Database connection failed")
            return
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Check group_members table structure
        cursor.execute("""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns 
            WHERE table_name = 'group_members'
            ORDER BY ordinal_position
        """)
        group_members_columns = cursor.fetchall()
        
        print("📋 group_members table columns:")
        for col in group_members_columns:
            print(f"   - {col['column_name']} ({col['data_type']}) {'NULL' if col['is_nullable'] == 'YES' else 'NOT NULL'}")
        
        # Check some sample data
        cursor.execute("SELECT * FROM group_members LIMIT 3")
        sample_data = cursor.fetchall()
        
        print(f"\n📋 Sample group_members data ({len(sample_data)} rows):")
        for row in sample_data:
            print(f"   - {row}")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"❌ Schema check failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    check_group_members()
