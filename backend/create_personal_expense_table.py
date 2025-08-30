#!/usr/bin/env python3
"""
Script to create the personal_expenses table
"""

import os
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()

def create_personal_expenses_table():
    """Create the personal_expenses table"""
    
    postgres_url = os.getenv('DATABASE_URL')
    if not postgres_url:
        print("ERROR: DATABASE_URL not found")
        return
    
    try:
        conn = psycopg2.connect(postgres_url, cursor_factory=RealDictCursor)
        cursor = conn.cursor()
        
        print("Creating personal_expenses table...")
        
        # Drop existing table if it exists (for clean setup)
        cursor.execute("DROP TABLE IF EXISTS personal_expenses CASCADE;")
        
        # Create comprehensive personal_expense table
        cursor.execute("""
            CREATE TABLE personal_expenses (
                id SERIAL PRIMARY KEY,
                expense_id VARCHAR(255) UNIQUE NOT NULL,
                user_id VARCHAR(255) NOT NULL,
                
                -- Basic expense info
                commerce_type VARCHAR(50) NOT NULL CHECK (commerce_type IN ('ride', 'food', 'ecommerce', 'qcommerce', 'other')),
                platform VARCHAR(100) NOT NULL,
                amount DECIMAL(12,2) NOT NULL,
                description TEXT NOT NULL,
                category VARCHAR(100) DEFAULT 'Other',
                status VARCHAR(50) DEFAULT 'pending' CHECK (status IN ('pending', 'completed', 'cancelled', 'refunded')),
                
                -- Commerce-specific details
                vendor_name VARCHAR(200),
                pickup_location TEXT,
                destination TEXT,
                delivery_address TEXT,
                items TEXT[], -- Array of items
                quantities INTEGER[], -- Array of quantities
                
                -- Timing details
                estimated_time INTEGER, -- minutes
                order_placed_at TIMESTAMP,
                delivered_at TIMESTAMP,
                
                -- Financial breakdown
                base_amount DECIMAL(12,2),
                taxes DECIMAL(12,2) DEFAULT 0,
                delivery_fee DECIMAL(12,2) DEFAULT 0,
                discount_amount DECIMAL(12,2) DEFAULT 0,
                tip_amount DECIMAL(12,2) DEFAULT 0,
                
                -- Additional tracking
                payment_method VARCHAR(100),
                order_id VARCHAR(255),
                tracking_id VARCHAR(255),
                notes TEXT,
                metadata JSONB,
                
                -- Timestamps
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create indexes for better performance
        cursor.execute("CREATE INDEX idx_personal_expenses_user_id ON personal_expenses(user_id);")
        cursor.execute("CREATE INDEX idx_personal_expenses_commerce_type ON personal_expenses(commerce_type);")
        cursor.execute("CREATE INDEX idx_personal_expenses_platform ON personal_expenses(platform);")
        cursor.execute("CREATE INDEX idx_personal_expenses_created_at ON personal_expenses(created_at);")
        
        conn.commit()
        cursor.close()
        conn.close()
        
        print("SUCCESS: personal_expenses table created successfully!")
        
    except Exception as e:
        print(f"ERROR: Failed to create table: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    create_personal_expenses_table()