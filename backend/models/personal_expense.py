#!/usr/bin/env python3
"""
Personal Expense Management System
Comprehensive tracking for all commerce activities
"""

import os
import json
import logging
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class PersonalExpense:
    expense_id: str
    user_id: str
    commerce_type: str  # 'ride', 'food', 'ecommerce', 'qcommerce'
    platform: str  # 'uber', 'ola', 'zomato', 'swiggy', 'amazon', 'flipkart', etc.
    amount: float
    description: str
    category: str
    status: str  # 'pending', 'completed', 'cancelled'
    
    # Commerce-specific details
    vendor_name: Optional[str] = None
    pickup_location: Optional[str] = None
    destination: Optional[str] = None
    delivery_address: Optional[str] = None
    items: Optional[List[str]] = None
    quantities: Optional[List[int]] = None
    
    # Timing details
    estimated_time: Optional[int] = None  # minutes
    order_placed_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    
    # Financial tracking
    base_amount: Optional[float] = None
    taxes: Optional[float] = None
    delivery_fee: Optional[float] = None
    discount_amount: Optional[float] = None
    tip_amount: Optional[float] = None
    
    # Additional metadata
    payment_method: Optional[str] = None
    order_id: Optional[str] = None
    tracking_id: Optional[str] = None
    notes: Optional[str] = None
    metadata: Optional[Dict] = None
    
    created_at: datetime = datetime.now()
    updated_at: datetime = datetime.now()

class PersonalExpenseManager:
    """Comprehensive personal expense management"""
    
    def __init__(self, postgres_url: str):
        self.postgres_url = postgres_url
        self._init_tables()
    
    def _get_connection(self):
        """Get database connection"""
        return psycopg2.connect(
            self.postgres_url,
            cursor_factory=RealDictCursor
        )
    
    def _init_tables(self):
        """Initialize personal expense table with comprehensive schema"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                # Create comprehensive personal_expense table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS personal_expenses (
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
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        
                        -- Foreign key references
                        FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
                    )
                """)
                
                # Create indexes for better performance
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_personal_expenses_user_id ON personal_expenses(user_id);
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_personal_expenses_commerce_type ON personal_expenses(commerce_type);
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_personal_expenses_platform ON personal_expenses(platform);
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_personal_expenses_created_at ON personal_expenses(created_at);
                """)
                
                conn.commit()
                logger.info("Personal expense tables initialized successfully")
                
        except Exception as e:
            logger.error(f"Failed to initialize personal expense tables: {e}")
            raise
    
    def add_expense(self, expense: PersonalExpense) -> bool:
        """Add a new personal expense"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    INSERT INTO personal_expenses (
                        expense_id, user_id, commerce_type, platform, amount, description,
                        category, status, vendor_name, pickup_location, destination,
                        delivery_address, items, quantities, estimated_time, order_placed_at,
                        delivered_at, base_amount, taxes, delivery_fee, discount_amount,
                        tip_amount, payment_method, order_id, tracking_id, notes, metadata
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                    )
                """, (
                    expense.expense_id, expense.user_id, expense.commerce_type,
                    expense.platform, expense.amount, expense.description,
                    expense.category, expense.status, expense.vendor_name,
                    expense.pickup_location, expense.destination, expense.delivery_address,
                    expense.items, expense.quantities, expense.estimated_time,
                    expense.order_placed_at, expense.delivered_at, expense.base_amount,
                    expense.taxes, expense.delivery_fee, expense.discount_amount,
                    expense.tip_amount, expense.payment_method, expense.order_id,
                    expense.tracking_id, expense.notes, json.dumps(expense.metadata) if expense.metadata else None
                ))
                
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"Failed to add personal expense: {e}")
            return False
    
    def get_user_expenses(self, user_id: str, limit: int = 50) -> List[Dict]:
        """Get user's personal expenses"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT * FROM personal_expenses 
                    WHERE user_id = %s 
                    ORDER BY created_at DESC 
                    LIMIT %s
                """, (user_id, limit))
                
                return [dict(row) for row in cursor.fetchall()]
                
        except Exception as e:
            logger.error(f"Failed to get user expenses: {e}")
            return []
    
    def get_analytics_data(self, user_id: str, days: int = 30) -> Dict[str, Any]:
        """Get comprehensive analytics data for the user including all expense types"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                date_filter = datetime.now() - timedelta(days=days)
                
                # === PERSONAL EXPENSES ANALYTICS ===
                # Total spending by commerce type
                cursor.execute("""
                    SELECT 
                        commerce_type,
                        COUNT(*) as transaction_count,
                        SUM(amount) as total_spent,
                        AVG(amount) as avg_spent,
                        MAX(amount) as max_spent,
                        MIN(amount) as min_spent
                    FROM personal_expenses 
                    WHERE user_id = %s AND created_at >= %s
                    GROUP BY commerce_type
                    ORDER BY total_spent DESC
                """, (user_id, date_filter))
                
                commerce_analytics = [dict(row) for row in cursor.fetchall()]
                
                # Platform-wise spending
                cursor.execute("""
                    SELECT 
                        platform,
                        commerce_type,
                        COUNT(*) as transaction_count,
                        SUM(amount) as total_spent,
                        AVG(amount) as avg_spent
                    FROM personal_expenses 
                    WHERE user_id = %s AND created_at >= %s
                    GROUP BY platform, commerce_type
                    ORDER BY total_spent DESC
                    LIMIT 20
                """, (user_id, date_filter))
                
                platform_analytics = [dict(row) for row in cursor.fetchall()]
                
                # Detailed personal expenses with all info
                cursor.execute("""
                    SELECT 
                        expense_id,
                        description,
                        amount,
                        category,
                        commerce_type,
                        platform,
                        vendor_name,
                        created_at,
                        status,
                        payment_method
                    FROM personal_expenses 
                    WHERE user_id = %s AND created_at >= %s
                    ORDER BY created_at DESC
                    LIMIT 50
                """, (user_id, date_filter))
                
                personal_expenses = []
                for row in cursor.fetchall():
                    personal_expenses.append({
                        'expense_id': row[0],
                        'description': row[1],
                        'amount': row[2],
                        'category': row[3],
                        'commerce_type': row[4],
                        'platform': row[5],
                        'vendor_name': row[6],
                        'created_at': row[7],
                        'status': row[8],
                        'payment_method': row[9],
                        'expense_type': 'personal'
                    })
                
                # === BUDGET EXPENSES ===
                # Check for budget expenses from various budget tables
                budget_expenses = []
                try:
                    # Try personal_budgets table first
                    cursor.execute("""
                        SELECT 
                            id,
                            category,
                            amount,
                            description,
                            created_at,
                            'Budget' as expense_type
                        FROM personal_budgets 
                        WHERE user_id = %s AND created_at >= %s
                        ORDER BY created_at DESC
                        LIMIT 25
                    """, (user_id, date_filter))
                    
                    for row in cursor.fetchall():
                        budget_expenses.append({
                            'expense_id': f"budget_{row[0]}",
                            'description': row[3] or f"Budget for {row[1]}",
                            'amount': row[2],
                            'category': row[1],
                            'commerce_type': None,
                            'platform': 'Budget',
                            'vendor_name': None,
                            'created_at': row[4],
                            'status': 'active',
                            'payment_method': None,
                            'expense_type': 'budget'
                        })
                except Exception as e:
                    logger.warning(f"No budget expenses found: {e}")
                
                # === GROUP EXPENSES ===
                group_expenses = []
                try:
                    cursor.execute("""
                        SELECT 
                            id,
                            description,
                            total_amount,
                            category,
                            created_at,
                            status
                        FROM group_expenses 
                        WHERE created_by = %s AND created_at >= %s
                        ORDER BY created_at DESC
                        LIMIT 25
                    """, (user_id, date_filter))
                    
                    for row in cursor.fetchall():
                        group_expenses.append({
                            'expense_id': f"group_{row[0]}",
                            'description': row[1],
                            'amount': row[2],
                            'category': row[3],
                            'commerce_type': None,
                            'platform': 'Group',
                            'vendor_name': None,
                            'created_at': row[4],
                            'status': row[5],
                            'payment_method': None,
                            'expense_type': 'group'
                        })
                except Exception as e:
                    logger.warning(f"No group expenses found: {e}")
                
                # === COMBINED ANALYTICS ===
                all_expenses = personal_expenses + budget_expenses + group_expenses
                
                # Daily spending trend (all expense types)
                cursor.execute("""
                    SELECT 
                        DATE(created_at) as date,
                        COUNT(*) as transaction_count,
                        SUM(amount) as total_spent
                    FROM personal_expenses 
                    WHERE user_id = %s AND created_at >= %s
                    GROUP BY DATE(created_at)
                    ORDER BY date DESC
                    LIMIT 30
                """, (user_id, date_filter))
                
                daily_trends = [dict(row) for row in cursor.fetchall()]
                
                # Category-wise breakdown (personal expenses)
                cursor.execute("""
                    SELECT 
                        category,
                        COUNT(*) as transaction_count,
                        SUM(amount) as total_spent,
                        AVG(amount) as avg_spent
                    FROM personal_expenses 
                    WHERE user_id = %s AND created_at >= %s
                    GROUP BY category
                    ORDER BY total_spent DESC
                """, (user_id, date_filter))
                
                category_analytics = [dict(row) for row in cursor.fetchall()]
                
                # Overall summary (personal expenses only for now)
                cursor.execute("""
                    SELECT 
                        COUNT(*) as total_transactions,
                        SUM(amount) as total_spent,
                        AVG(amount) as avg_transaction,
                        COUNT(DISTINCT platform) as platforms_used,
                        COUNT(DISTINCT commerce_type) as commerce_types_used
                    FROM personal_expenses 
                    WHERE user_id = %s AND created_at >= %s
                """, (user_id, date_filter))
                
                summary = dict(cursor.fetchone())
                
                # Add counts for different expense types
                expense_type_breakdown = {
                    'personal_count': len(personal_expenses),
                    'budget_count': len(budget_expenses),
                    'group_count': len(group_expenses),
                    'total_all_expenses': len(all_expenses)
                }
                
                return {
                    'summary': summary,
                    'commerce_analytics': commerce_analytics,
                    'platform_analytics': platform_analytics,
                    'daily_trends': daily_trends,
                    'category_analytics': category_analytics,
                    'personal_expenses': personal_expenses,
                    'budget_expenses': budget_expenses,
                    'group_expenses': group_expenses,
                    'all_expenses': all_expenses,
                    'expense_type_breakdown': expense_type_breakdown,
                    'period_days': days
                }
                
        except Exception as e:
            logger.error(f"Failed to get analytics data: {e}")
            return {
                'summary': {},
                'commerce_analytics': [],
                'platform_analytics': [],
                'daily_trends': [],
                'category_analytics': [],
                'period_days': days
            }
    
    def update_expense_status(self, expense_id: str, status: str, additional_data: Dict = None) -> bool:
        """Update expense status and additional data"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                update_fields = ["status = %s", "updated_at = CURRENT_TIMESTAMP"]
                values = [status]
                
                if additional_data:
                    for key, value in additional_data.items():
                        if key in ['delivered_at', 'tracking_id', 'notes']:
                            update_fields.append(f"{key} = %s")
                            values.append(value)
                
                update_fields.append("expense_id = %s")
                values.append(expense_id)
                
                cursor.execute(f"""
                    UPDATE personal_expenses 
                    SET {', '.join(update_fields)}
                    WHERE expense_id = %s
                """, values)
                
                conn.commit()
                return cursor.rowcount > 0
                
        except Exception as e:
            logger.error(f"Failed to update expense status: {e}")
            return False

def get_personal_expense_manager(postgres_url: str) -> PersonalExpenseManager:
    """Factory function to get personal expense manager"""
    return PersonalExpenseManager(postgres_url)