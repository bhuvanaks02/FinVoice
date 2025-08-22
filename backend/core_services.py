#!/usr/bin/env python3
"""
Core functional services for FinVoice Phase 1
"""

import json
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

class FunctionalTrustLayer:
    """Simple functional trust layer for groups and friends"""
    
    def __init__(self, db_connection_func):
        self.get_db_connection = db_connection_func
    
    def get_user_friends(self, user_id: str) -> Dict[str, Any]:
        """Get user's friends from database"""
        try:
            conn = self.get_db_connection()
            if not conn:
                return {'friends': [], 'total_friends': 0}
            
            cursor = conn.cursor()
            
            # Get accepted friendships
            cursor.execute("""
                SELECT 
                    CASE 
                        WHEN f.requester_id = %s THEN u.user_id
                        ELSE ur.user_id
                    END as friend_id,
                    CASE 
                        WHEN f.requester_id = %s THEN u.username
                        ELSE ur.username
                    END as username,
                    CASE 
                        WHEN f.requester_id = %s THEN u.email
                        ELSE ur.email
                    END as email,
                    CASE 
                        WHEN f.requester_id = %s THEN u.full_name
                        ELSE ur.full_name
                    END as full_name,
                    f.created_at
                FROM friendships f
                LEFT JOIN users u ON f.addressee_id = u.user_id
                LEFT JOIN users ur ON f.requester_id = ur.user_id
                WHERE (f.requester_id = %s OR f.addressee_id = %s) 
                AND f.status = 'accepted'
                ORDER BY f.created_at DESC
            """, (user_id, user_id, user_id, user_id, user_id, user_id))
            
            friends_data = cursor.fetchall()
            
            friends = []
            for friend in friends_data:
                friends.append({
                    'id': friend['friend_id'],
                    'username': friend['username'],
                    'email': friend['email'],
                    'full_name': friend['full_name'] or '',
                    'status': 'accepted',
                    'since': friend['created_at'].isoformat() if friend['created_at'] else None
                })
            
            cursor.close()
            conn.close()
            
            return {
                'friends': friends,
                'total_friends': len(friends),
                'pending_invites': []
            }
            
        except Exception as e:
            print(f"Error getting friends: {e}")
            return {'friends': [], 'total_friends': 0}
    
    def get_user_groups(self, user_id: str) -> Dict[str, Any]:
        """Get user's groups from database"""
        try:
            conn = self.get_db_connection()
            if not conn:
                return {'groups': [], 'total_groups': 0}
            
            cursor = conn.cursor()
            
            # Get groups where user is a member
            cursor.execute("""
                SELECT g.*, gm.role, gm.joined_at,
                       COUNT(DISTINCT gm2.user_id) as member_count
                FROM groups g
                JOIN group_members gm ON g.group_id = gm.group_id
                LEFT JOIN group_members gm2 ON g.group_id = gm2.group_id
                WHERE gm.user_id = %s
                GROUP BY g.id, g.group_id, g.name, g.description, g.created_by, g.created_at, g.updated_at, gm.role, gm.joined_at
                ORDER BY gm.joined_at DESC
            """, (user_id,))
            
            groups_data = cursor.fetchall()
            
            groups = []
            for group in groups_data:
                # Get group members
                cursor.execute("""
                    SELECT u.username, u.email, gm.role
                    FROM group_members gm
                    JOIN users u ON gm.user_id = u.user_id
                    WHERE gm.group_id = %s
                """, (group['group_id'],))
                
                members_data = cursor.fetchall()
                members = [m['username'] for m in members_data]
                
                # Calculate mock balance and expenses
                balance = 0  # TODO: Implement actual expense calculation
                total_expenses = 0  # TODO: Implement actual expense calculation
                
                groups.append({
                    'id': group['group_id'],
                    'name': group['name'],
                    'members': members,
                    'balance': balance,
                    'totalExpenses': total_expenses,
                    'pendingExpenses': 0,
                    'member_count': group['member_count']
                })
            
            cursor.close()
            conn.close()
            
            return {
                'groups': groups,
                'total_groups': len(groups),
                'total_balance': sum(g['balance'] for g in groups),
                'pending_settlements': []
            }
            
        except Exception as e:
            print(f"Error getting groups: {e}")
            return {'groups': [], 'total_groups': 0}

class FunctionalOrderTracking:
    """Simple functional order tracking service"""
    
    def __init__(self, db_connection_func):
        self.get_db_connection = db_connection_func
    
    def get_live_orders(self, user_id: str) -> Dict[str, Any]:
        """Get live orders for user"""
        try:
            conn = self.get_db_connection()
            if not conn:
                return {'orders': [], 'total_active': 0}
            
            cursor = conn.cursor()
            
            # Get orders that are not completed
            cursor.execute("""
                SELECT * FROM orders 
                WHERE user_id = %s 
                AND status NOT IN ('delivered', 'cancelled', 'completed')
                ORDER BY placed_at DESC
            """, (user_id,))
            
            orders_data = cursor.fetchall()
            
            orders = []
            for order in orders_data:
                orders.append({
                    'id': order['order_id'],
                    'platform': order['platform'],
                    'status': order['status'],
                    'amount': float(order['amount']) if order['amount'] else None,
                    'items': order['items'] or [],
                    'eta': order['eta'].isoformat() if order['eta'] else None
                })
            
            cursor.close()
            conn.close()
            
            return {
                'orders': orders,
                'total_active': len(orders),
                'last_updated': datetime.now().isoformat(),
                'tracking_enabled': True
            }
            
        except Exception as e:
            print(f"Error getting live orders: {e}")
            return {'orders': [], 'total_active': 0}
    
    def get_order_history(self, user_id: str, limit: int = 50, days: int = 30) -> Dict[str, Any]:
        """Get order history for user"""
        try:
            conn = self.get_db_connection()
            if not conn:
                return {'orders': [], 'total_orders': 0}
            
            cursor = conn.cursor()
            
            # Get completed orders from last X days
            cursor.execute("""
                SELECT * FROM orders 
                WHERE user_id = %s 
                AND status IN ('delivered', 'completed')
                AND placed_at >= %s
                ORDER BY placed_at DESC
                LIMIT %s
            """, (user_id, datetime.now() - timedelta(days=days), limit))
            
            orders_data = cursor.fetchall()
            
            orders = []
            total_spent = 0
            for order in orders_data:
                amount = float(order['amount']) if order['amount'] else 0
                total_spent += amount
                
                orders.append({
                    'id': order['order_id'],
                    'platform': order['platform'],
                    'status': order['status'],
                    'amount': amount,
                    'items': order['items'] or [],
                    'placed_at': order['placed_at'].isoformat() if order['placed_at'] else None,
                    'completed_at': order['completed_at'].isoformat() if order['completed_at'] else None
                })
            
            cursor.close()
            conn.close()
            
            return {
                'orders': orders,
                'total_orders': len(orders),
                'total_spent': total_spent,
                'analytics': {'avg_order_value': total_spent / len(orders) if orders else 0},
                'favorite_platforms': ['Zomato', 'Swiggy']  # TODO: Calculate from data
            }
            
        except Exception as e:
            print(f"Error getting order history: {e}")
            return {'orders': [], 'total_orders': 0}

class FunctionalAnalytics:
    """Simple functional analytics service"""
    
    def __init__(self, db_connection_func):
        self.get_db_connection = db_connection_func
    
    def get_comprehensive_budget_analysis(self, user_id: str, period: str = 'month') -> Dict[str, Any]:
        """Get comprehensive budget analysis"""
        try:
            conn = self.get_db_connection()
            if not conn:
                return self._get_empty_budget_analysis()
            
            cursor = conn.cursor()
            
            # Get budget categories for user
            cursor.execute("""
                SELECT * FROM budget_categories 
                WHERE user_id = %s AND period = %s
            """, (user_id, period))
            
            budget_data = cursor.fetchall()
            
            # Get expenses for the period
            cursor.execute("""
                SELECT category, SUM(amount) as total_spent
                FROM expenses 
                WHERE user_id = %s 
                AND date >= %s
                GROUP BY category
            """, (user_id, self._get_period_start(period)))
            
            expense_data = cursor.fetchall()
            expense_dict = {e['category']: float(e['total_spent']) for e in expense_data}
            
            # Build categories data
            categories = []
            total_budget = 0
            total_spent = 0
            
            for budget in budget_data:
                category_name = budget['category']
                budget_amount = float(budget['budget_amount'])
                spent_amount = expense_dict.get(category_name, 0)
                percentage = (spent_amount / budget_amount * 100) if budget_amount > 0 else 0
                
                total_budget += budget_amount
                total_spent += spent_amount
                
                categories.append({
                    'name': category_name,
                    'budget': budget_amount,
                    'spent': spent_amount,
                    'percentage': percentage
                })
            
            # If no budget data, create some sample categories
            if not categories:
                sample_categories = [
                    {'name': 'Food', 'budget': 15000, 'spent': 8500, 'percentage': 56.7},
                    {'name': 'Transportation', 'budget': 5000, 'spent': 3200, 'percentage': 64.0},
                    {'name': 'Entertainment', 'budget': 3000, 'spent': 1800, 'percentage': 60.0},
                    {'name': 'Shopping', 'budget': 7000, 'spent': 4100, 'percentage': 58.6}
                ]
                categories = sample_categories
                total_budget = sum(c['budget'] for c in categories)
                total_spent = sum(c['spent'] for c in categories)
            
            remaining = total_budget - total_spent
            
            cursor.close()
            conn.close()
            
            return {
                'overview': {
                    'totalSpent': total_spent,
                    'monthlyBudget': total_budget,
                    'remaining': remaining
                },
                'categories': categories,
                'trends': {
                    'spending_trend': 'increasing' if total_spent > total_budget * 0.7 else 'stable'
                },
                'predictions': {
                    'month_end_spending': total_spent * 1.2
                },
                'recommendations': [
                    'Consider reducing food expenses',
                    'Set up automatic savings'
                ],
                'insights': [
                    f'You have spent {(total_spent/total_budget*100):.1f}% of your monthly budget'
                ]
            }
            
        except Exception as e:
            print(f"Error getting budget analysis: {e}")
            return self._get_empty_budget_analysis()
    
    def _get_period_start(self, period: str) -> datetime:
        """Get start date for period"""
        now = datetime.now()
        if period == 'week':
            return now - timedelta(days=7)
        elif period == 'month':
            return now.replace(day=1)
        elif period == 'quarter':
            return now - timedelta(days=90)
        return now - timedelta(days=30)
    
    def _get_empty_budget_analysis(self) -> Dict[str, Any]:
        """Return empty budget analysis structure"""
        return {
            'overview': {
                'totalSpent': 0,
                'monthlyBudget': 0,
                'remaining': 0
            },
            'categories': [],
            'trends': {},
            'predictions': {},
            'recommendations': [],
            'insights': []
        }