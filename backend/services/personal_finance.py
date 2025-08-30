#!/usr/bin/env python3
"""
Personal Finance Service
Handles all personal expense operations, analytics, and integration
"""

import json
import uuid
import logging
from datetime import datetime, timedelta, date
from typing import Dict, Any, List, Optional, Tuple
import psycopg2
from psycopg2.extras import RealDictCursor
from decimal import Decimal

logger = logging.getLogger(__name__)

class PersonalFinanceService:
    """Service for managing personal expenses and financial analytics"""
    
    def __init__(self, postgres_url: str):
        self.postgres_url = postgres_url
    
    async def add_manual_expense(self, user_id: str, amount: float, category: str, 
                                description: str, custom_category: str = None,
                                expense_date: date = None, payment_method: str = 'CASH',
                                tags: List[str] = None, notes: str = None) -> Dict[str, Any]:
        """Add a manual expense entry"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            expense_id = str(uuid.uuid4())
            expense_date = expense_date or date.today()
            
            cursor.execute("""
                INSERT INTO personal_expenses 
                (id, user_id, amount, category, custom_category, description, expense_date, 
                 source, payment_method, tags, notes)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING *
            """, (
                expense_id, user_id, amount, category, custom_category, description,
                expense_date, 'MANUAL', payment_method, tags or [], notes
            ))
            
            expense = cursor.fetchone()
            
            # Update budget spent amount if applicable
            await self._update_budget_spent(user_id, category, amount, cursor)
            
            conn.commit()
            cursor.close()
            conn.close()
            
            return {
                "success": True,
                "expense": dict(expense),
                "message": f"Added {category} expense of ₹{amount}"
            }
            
        except Exception as e:
            logger.error(f"❌ Add manual expense error: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def add_ai_booking_expense(self, user_id: str, amount: float, category: str,
                                   description: str, booking_id: str, booking_type: str,
                                   payment_method: str = 'UPI') -> Dict[str, Any]:
        """Add expense from AI booking (cab, food, etc.)"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            expense_id = str(uuid.uuid4())
            
            cursor.execute("""
                INSERT INTO personal_expenses 
                (id, user_id, amount, category, description, expense_date, source,
                 source_reference_id, payment_method, tags)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING *
            """, (
                expense_id, user_id, amount, category, description, date.today(),
                'AI_BOOKING', booking_id, payment_method, [booking_type, 'ai-booked']
            ))
            
            expense = cursor.fetchone()
            
            # Update budget
            await self._update_budget_spent(user_id, category, amount, cursor)
            
            conn.commit()
            cursor.close()
            conn.close()
            
            logger.info(f"✅ Added AI booking expense: {booking_type} - ₹{amount}")
            return {
                "success": True,
                "expense": dict(expense),
                "message": f"Added {booking_type} expense of ₹{amount}"
            }
            
        except Exception as e:
            logger.error(f"❌ Add AI booking expense error: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def add_group_share_expense(self, user_id: str, group_expense_id: str, 
                                    user_share: float, category: str, description: str) -> Dict[str, Any]:
        """Add user's share from group expense as personal expense"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            expense_id = str(uuid.uuid4())
            
            cursor.execute("""
                INSERT INTO personal_expenses 
                (id, user_id, amount, category, description, expense_date, source,
                 source_reference_id, payment_method, tags)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING *
            """, (
                expense_id, user_id, user_share, category, f"My share: {description}",
                date.today(), 'GROUP_SHARE', group_expense_id, 'GROUP_SPLIT',
                ['group-expense', 'shared']
            ))
            
            expense = cursor.fetchone()
            
            # Mark group expense as processed for personal finance
            cursor.execute("""
                UPDATE group_expenses 
                SET personal_expense_created = TRUE
                WHERE id = %s
            """, (group_expense_id,))
            
            # Update budget
            await self._update_budget_spent(user_id, category, user_share, cursor)
            
            conn.commit()
            cursor.close()
            conn.close()
            
            return {
                "success": True,
                "expense": dict(expense),
                "message": f"Added group share expense of ₹{user_share}"
            }
            
        except Exception as e:
            logger.error(f"❌ Add group share expense error: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_expense_summary(self, user_id: str, period: str = 'MONTHLY') -> Dict[str, Any]:
        """Get comprehensive expense summary"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Calculate date range based on period
            if period == 'WEEKLY':
                start_date = date.today() - timedelta(days=7)
            elif period == 'MONTHLY':
                start_date = date.today().replace(day=1)
            elif period == 'YEARLY':
                start_date = date.today().replace(month=1, day=1)
            else:
                start_date = date.today() - timedelta(days=30)
            
            # Get total expenses by category
            cursor.execute("""
                SELECT category, 
                       COALESCE(custom_category, category) as display_category,
                       COUNT(*) as transaction_count,
                       SUM(amount) as total_amount,
                       AVG(amount) as avg_amount,
                       MAX(amount) as max_amount
                FROM personal_expenses 
                WHERE user_id = %s AND expense_date >= %s
                GROUP BY category, custom_category
                ORDER BY total_amount DESC
            """, (user_id, start_date))
            
            category_breakdown = cursor.fetchall()
            
            # Get recent transactions
            cursor.execute("""
                SELECT *, COALESCE(custom_category, category) as display_category
                FROM personal_expenses 
                WHERE user_id = %s AND expense_date >= %s
                ORDER BY expense_date DESC, created_at DESC
                LIMIT 20
            """, (user_id, start_date))
            
            recent_transactions = cursor.fetchall()
            
            # Get expense by source
            cursor.execute("""
                SELECT source,
                       COUNT(*) as count,
                       SUM(amount) as total
                FROM personal_expenses 
                WHERE user_id = %s AND expense_date >= %s
                GROUP BY source
                ORDER BY total DESC
            """, (user_id, start_date))
            
            source_breakdown = cursor.fetchall()
            
            # Get monthly trends (last 6 months)
            cursor.execute("""
                SELECT DATE_TRUNC('month', expense_date) as month,
                       COUNT(*) as transaction_count,
                       SUM(amount) as total_amount
                FROM personal_expenses 
                WHERE user_id = %s 
                AND expense_date >= %s
                GROUP BY DATE_TRUNC('month', expense_date)
                ORDER BY month DESC
                LIMIT 6
            """, (user_id, date.today() - timedelta(days=180)))
            
            monthly_trends = cursor.fetchall()
            
            # Calculate totals
            total_expenses = sum(cat['total_amount'] for cat in category_breakdown)
            total_transactions = sum(cat['transaction_count'] for cat in category_breakdown)
            
            cursor.close()
            conn.close()
            
            return {
                "success": True,
                "period": period,
                "start_date": start_date.isoformat(),
                "end_date": date.today().isoformat(),
                "summary": {
                    "total_expenses": float(total_expenses) if total_expenses else 0,
                    "total_transactions": total_transactions,
                    "avg_transaction": float(total_expenses / total_transactions) if total_transactions else 0,
                    "categories_count": len(category_breakdown)
                },
                "category_breakdown": [dict(cat) for cat in category_breakdown],
                "source_breakdown": [dict(src) for src in source_breakdown],
                "recent_transactions": [dict(txn) for txn in recent_transactions],
                "monthly_trends": [dict(trend) for trend in monthly_trends]
            }
            
        except Exception as e:
            logger.error(f"❌ Get expense summary error: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_budget_overview(self, user_id: str) -> Dict[str, Any]:
        """Get budget vs actual spending comparison"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            current_date = date.today()
            
            # Get active budgets
            cursor.execute("""
                SELECT pb.*,
                       CASE 
                           WHEN pb.spent_amount > 0 THEN (pb.spent_amount / pb.budget_amount) * 100
                           ELSE 0
                       END as usage_percentage
                FROM personal_budgets pb
                WHERE pb.user_id = %s 
                AND pb.is_active = TRUE
                AND pb.start_date <= %s 
                AND pb.end_date >= %s
                ORDER BY usage_percentage DESC
            """, (user_id, current_date, current_date))
            
            budgets = cursor.fetchall()
            
            # Get spending by category for current period
            cursor.execute("""
                SELECT category,
                       SUM(amount) as actual_spent,
                       COUNT(*) as transaction_count
                FROM personal_expenses
                WHERE user_id = %s
                AND expense_date >= %s
                GROUP BY category
            """, (user_id, current_date.replace(day=1)))  # Current month
            
            actual_spending = {row['category']: row for row in cursor.fetchall()}
            
            # Calculate budget status
            budget_status = []
            total_budgeted = 0
            total_spent = 0
            over_budget_count = 0
            
            for budget in budgets:
                category = budget['category']
                budgeted_amount = float(budget['budget_amount'])
                spent_amount = float(budget['spent_amount'])
                
                actual_data = actual_spending.get(category, {'actual_spent': 0, 'transaction_count': 0})
                actual_spent = float(actual_data['actual_spent'] or 0)
                
                total_budgeted += budgeted_amount
                total_spent += actual_spent
                
                usage_pct = (actual_spent / budgeted_amount * 100) if budgeted_amount > 0 else 0
                remaining = budgeted_amount - actual_spent
                
                if usage_pct > 100:
                    over_budget_count += 1
                    status = "OVER_BUDGET"
                elif usage_pct > float(budget['alert_threshold']) * 100:
                    status = "NEAR_LIMIT"
                else:
                    status = "ON_TRACK"
                
                budget_status.append({
                    "category": category,
                    "budgeted": budgeted_amount,
                    "spent": actual_spent,
                    "remaining": remaining,
                    "usage_percentage": round(usage_pct, 1),
                    "transaction_count": actual_data['transaction_count'],
                    "status": status,
                    "alert_threshold": float(budget['alert_threshold']) * 100
                })
            
            cursor.close()
            conn.close()
            
            return {
                "success": True,
                "overview": {
                    "total_budgeted": total_budgeted,
                    "total_spent": total_spent,
                    "total_remaining": total_budgeted - total_spent,
                    "overall_usage": (total_spent / total_budgeted * 100) if total_budgeted > 0 else 0,
                    "categories_count": len(budgets),
                    "over_budget_count": over_budget_count
                },
                "budget_details": budget_status,
                "spending_by_category": [dict(spending) for spending in actual_spending.values()]
            }
            
        except Exception as e:
            logger.error(f"❌ Get budget overview error: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def create_budget(self, user_id: str, category: str, budget_amount: float,
                           period: str = 'MONTHLY', alert_threshold: float = 0.8) -> Dict[str, Any]:
        """Create or update budget for a category"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Calculate period dates
            current_date = date.today()
            if period == 'WEEKLY':
                start_date = current_date - timedelta(days=current_date.weekday())
                end_date = start_date + timedelta(days=6)
            elif period == 'MONTHLY':
                start_date = current_date.replace(day=1)
                if current_date.month == 12:
                    end_date = date(current_date.year + 1, 1, 1) - timedelta(days=1)
                else:
                    end_date = current_date.replace(month=current_date.month + 1, day=1) - timedelta(days=1)
            elif period == 'YEARLY':
                start_date = current_date.replace(month=1, day=1)
                end_date = current_date.replace(month=12, day=31)
            
            budget_id = str(uuid.uuid4())
            
            cursor.execute("""
                INSERT INTO personal_budgets 
                (id, user_id, category, budget_amount, budget_period, start_date, end_date, alert_threshold)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (user_id, category, start_date, end_date) DO UPDATE SET
                budget_amount = EXCLUDED.budget_amount,
                alert_threshold = EXCLUDED.alert_threshold,
                updated_at = NOW()
                RETURNING *
            """, (
                budget_id, user_id, category, budget_amount, period, 
                start_date, end_date, alert_threshold
            ))
            
            budget = cursor.fetchone()
            
            # Calculate current spent amount for this period
            cursor.execute("""
                SELECT COALESCE(SUM(amount), 0) as spent_amount
                FROM personal_expenses
                WHERE user_id = %s AND category = %s 
                AND expense_date BETWEEN %s AND %s
            """, (user_id, category, start_date, end_date))
            
            spent_amount = cursor.fetchone()['spent_amount']
            
            # Update spent amount in budget
            cursor.execute("""
                UPDATE personal_budgets
                SET spent_amount = %s
                WHERE id = %s
            """, (spent_amount, budget['id']))
            
            conn.commit()
            cursor.close()
            conn.close()
            
            return {
                "success": True,
                "budget": dict(budget),
                "current_spent": float(spent_amount),
                "message": f"Created {period.lower()} budget of ₹{budget_amount} for {category}"
            }
            
        except Exception as e:
            logger.error(f"❌ Create budget error: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _update_budget_spent(self, user_id: str, category: str, amount: float, cursor):
        """Update spent amount in budget when expense is added"""
        try:
            current_date = date.today()
            
            cursor.execute("""
                UPDATE personal_budgets
                SET spent_amount = spent_amount + %s,
                    updated_at = NOW()
                WHERE user_id = %s AND category = %s 
                AND is_active = TRUE
                AND start_date <= %s AND end_date >= %s
            """, (amount, user_id, category, current_date, current_date))
            
        except Exception as e:
            logger.error(f"❌ Update budget spent error: {e}")
    
    async def generate_spending_insights(self, user_id: str) -> Dict[str, Any]:
        """Generate AI-powered spending insights"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            insights = []
            
            # Insight 1: Top spending category this month
            cursor.execute("""
                SELECT category, SUM(amount) as total
                FROM personal_expenses
                WHERE user_id = %s 
                AND expense_date >= %s
                GROUP BY category
                ORDER BY total DESC
                LIMIT 1
            """, (user_id, date.today().replace(day=1)))
            
            top_category = cursor.fetchone()
            if top_category:
                insights.append({
                    "type": "TOP_CATEGORY",
                    "category": top_category['category'],
                    "message": f"Your highest spending this month is on {top_category['category']} (₹{top_category['total']:.0f})",
                    "amount": float(top_category['total']),
                    "severity": "INFO"
                })
            
            # Insight 2: Unusual spending (compare with previous month)
            cursor.execute("""
                WITH current_month AS (
                    SELECT category, SUM(amount) as current_total
                    FROM personal_expenses
                    WHERE user_id = %s 
                    AND expense_date >= %s
                    GROUP BY category
                ),
                previous_month AS (
                    SELECT category, SUM(amount) as previous_total
                    FROM personal_expenses
                    WHERE user_id = %s 
                    AND expense_date BETWEEN %s AND %s
                    GROUP BY category
                )
                SELECT cm.category, cm.current_total, 
                       COALESCE(pm.previous_total, 0) as previous_total,
                       CASE 
                           WHEN COALESCE(pm.previous_total, 0) > 0 
                           THEN ((cm.current_total - pm.previous_total) / pm.previous_total) * 100
                           ELSE 100
                       END as change_percent
                FROM current_month cm
                LEFT JOIN previous_month pm ON cm.category = pm.category
                WHERE cm.current_total > 0
                ORDER BY change_percent DESC
                LIMIT 3
            """, (
                user_id, date.today().replace(day=1),
                user_id, 
                (date.today().replace(day=1) - timedelta(days=1)).replace(day=1),
                date.today().replace(day=1) - timedelta(days=1)
            ))
            
            spending_changes = cursor.fetchall()
            for change in spending_changes:
                if change['change_percent'] > 50:  # More than 50% increase
                    insights.append({
                        "type": "SPENDING_SPIKE",
                        "category": change['category'],
                        "message": f"{change['category']} spending increased by {change['change_percent']:.0f}% this month",
                        "current_amount": float(change['current_total']),
                        "previous_amount": float(change['previous_total']),
                        "severity": "WARNING" if change['change_percent'] > 100 else "INFO"
                    })
            
            # Insight 3: Budget alerts
            cursor.execute("""
                SELECT category, budget_amount, spent_amount, alert_threshold
                FROM personal_budgets
                WHERE user_id = %s AND is_active = TRUE
                AND start_date <= %s AND end_date >= %s
                AND (spent_amount / budget_amount) >= alert_threshold
            """, (user_id, date.today(), date.today()))
            
            budget_alerts = cursor.fetchall()
            for alert in budget_alerts:
                usage_pct = (float(alert['spent_amount']) / float(alert['budget_amount'])) * 100
                insights.append({
                    "type": "BUDGET_ALERT",
                    "category": alert['category'],
                    "message": f"You've used {usage_pct:.0f}% of your {alert['category']} budget",
                    "budget_amount": float(alert['budget_amount']),
                    "spent_amount": float(alert['spent_amount']),
                    "severity": "ALERT" if usage_pct > 100 else "WARNING"
                })
            
            cursor.close()
            conn.close()
            
            return {
                "success": True,
                "insights": insights,
                "generated_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ Generate insights error: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_advanced_spending_analytics(self, user_id: str, period: str = 'month') -> Dict[str, Any]:
        """Get advanced spending analytics with ML-powered insights"""
        try:
            conn = await self._get_db_connection()
            cursor = conn.cursor()
            
            # Calculate date ranges
            end_date = datetime.now().date()
            if period == 'week':
                start_date = end_date - timedelta(days=7)
                comparison_start = end_date - timedelta(days=14)
            elif period == 'month':
                start_date = end_date.replace(day=1)
                comparison_start = (start_date - timedelta(days=1)).replace(day=1)
            elif period == 'quarter':
                start_date = end_date - timedelta(days=90)
                comparison_start = end_date - timedelta(days=180)
            else:  # year
                start_date = end_date.replace(month=1, day=1)
                comparison_start = datetime(end_date.year - 1, 1, 1).date()
            
            # Get current period expenses
            cursor.execute("""
                SELECT category, amount, expense_date, description, source, payment_method, tags
                FROM personal_expenses 
                WHERE user_id = %s AND expense_date >= %s AND expense_date <= %s
                ORDER BY expense_date DESC
            """, (user_id, start_date, end_date))
            
            current_expenses = cursor.fetchall()
            
            # Get comparison period expenses
            cursor.execute("""
                SELECT category, amount, expense_date, description, source, payment_method, tags
                FROM personal_expenses 
                WHERE user_id = %s AND expense_date >= %s AND expense_date < %s
                ORDER BY expense_date DESC
            """, (user_id, comparison_start, start_date))
            
            comparison_expenses = cursor.fetchall()
            
            # Advanced analytics
            analytics = {
                'spending_velocity': await self._calculate_spending_velocity(current_expenses, period),
                'category_trends': await self._analyze_category_trends(current_expenses, comparison_expenses),
                'spending_patterns': await self._detect_spending_patterns(current_expenses),
                'efficiency_metrics': await self._calculate_efficiency_metrics(current_expenses),
                'anomaly_detection': await self._detect_advanced_anomalies(current_expenses, comparison_expenses),
                'predictive_insights': await self._generate_predictive_insights(cursor, user_id, current_expenses),
                'behavioral_analysis': await self._analyze_spending_behavior(current_expenses),
                'optimization_suggestions': await self._generate_optimization_suggestions(current_expenses, comparison_expenses)
            }
            
            cursor.close()
            conn.close()
            
            return {
                'success': True,
                'analytics': analytics,
                'period': period,
                'generated_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting advanced analytics: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _calculate_spending_velocity(self, expenses: List[Dict], period: str) -> Dict[str, Any]:
        """Calculate how fast the user is spending money"""
        if not expenses:
            return {'average_daily': 0, 'peak_days': [], 'velocity_trend': 'stable'}
        
        # Group expenses by day
        daily_spending = {}
        for expense in expenses:
            day = expense['expense_date']
            daily_spending[day] = daily_spending.get(day, 0) + float(expense['amount'])
        
        # Calculate velocity metrics
        daily_amounts = list(daily_spending.values())
        average_daily = sum(daily_amounts) / len(daily_amounts) if daily_amounts else 0
        
        # Find peak spending days (top 20%)
        sorted_days = sorted(daily_spending.items(), key=lambda x: x[1], reverse=True)
        peak_count = max(1, len(sorted_days) // 5)
        peak_days = sorted_days[:peak_count]
        
        # Determine velocity trend
        if len(daily_amounts) > 7:
            recent_avg = sum(daily_amounts[-7:]) / 7
            earlier_avg = sum(daily_amounts[:-7]) / (len(daily_amounts) - 7)
            if recent_avg > earlier_avg * 1.2:
                trend = 'accelerating'
            elif recent_avg < earlier_avg * 0.8:
                trend = 'decelerating'
            else:
                trend = 'stable'
        else:
            trend = 'insufficient_data'
        
        return {
            'average_daily': round(average_daily, 2),
            'peak_days': [{'date': day.isoformat(), 'amount': amount} for day, amount in peak_days],
            'velocity_trend': trend,
            'spending_frequency': len(daily_spending),
            'max_daily': max(daily_amounts) if daily_amounts else 0
        }
    
    async def _analyze_category_trends(self, current_expenses: List[Dict], comparison_expenses: List[Dict]) -> Dict[str, Any]:
        """Analyze spending trends by category"""
        # Calculate current period totals
        current_totals = {}
        for expense in current_expenses:
            cat = expense['category']
            current_totals[cat] = current_totals.get(cat, 0) + float(expense['amount'])
        
        # Calculate comparison period totals
        comparison_totals = {}
        for expense in comparison_expenses:
            cat = expense['category']
            comparison_totals[cat] = comparison_totals.get(cat, 0) + float(expense['amount'])
        
        # Calculate trends
        trends = {}
        all_categories = set(current_totals.keys()) | set(comparison_totals.keys())
        
        for category in all_categories:
            current_amt = current_totals.get(category, 0)
            comparison_amt = comparison_totals.get(category, 0)
            
            if comparison_amt > 0:
                change_pct = ((current_amt - comparison_amt) / comparison_amt) * 100
            else:
                change_pct = 100 if current_amt > 0 else 0
            
            trend_direction = 'increasing' if change_pct > 10 else 'decreasing' if change_pct < -10 else 'stable'
            
            trends[category] = {
                'current_amount': current_amt,
                'previous_amount': comparison_amt,
                'change_percent': round(change_pct, 1),
                'trend': trend_direction,
                'significance': 'high' if abs(change_pct) > 50 else 'medium' if abs(change_pct) > 20 else 'low'
            }
        
        return trends
    
    async def _detect_spending_patterns(self, expenses: List[Dict]) -> Dict[str, Any]:
        """Detect spending patterns and habits"""
        if not expenses:
            return {}
        
        patterns = {}
        
        # Day of week patterns
        weekday_spending = {i: 0 for i in range(7)}  # 0=Monday, 6=Sunday
        for expense in expenses:
            weekday = expense['expense_date'].weekday()
            weekday_spending[weekday] += float(expense['amount'])
        
        peak_weekday = max(weekday_spending.items(), key=lambda x: x[1])
        weekday_names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        
        patterns['weekday_pattern'] = {
            'peak_day': weekday_names[peak_weekday[0]],
            'peak_amount': peak_weekday[1],
            'distribution': {weekday_names[i]: amt for i, amt in weekday_spending.items()}
        }
        
        # Source patterns
        source_spending = {}
        for expense in expenses:
            source = expense.get('source', 'MANUAL')
            source_spending[source] = source_spending.get(source, 0) + float(expense['amount'])
        
        patterns['source_pattern'] = source_spending
        
        # Payment method patterns
        payment_spending = {}
        for expense in expenses:
            payment = expense.get('payment_method', 'OTHER')
            payment_spending[payment] = payment_spending.get(payment, 0) + float(expense['amount'])
        
        patterns['payment_pattern'] = payment_spending
        
        return patterns
    
    async def _calculate_efficiency_metrics(self, expenses: List[Dict]) -> Dict[str, Any]:
        """Calculate spending efficiency metrics"""
        if not expenses:
            return {}
        
        total_amount = sum(float(exp['amount']) for exp in expenses)
        
        # Digital vs manual expense ratio
        digital_amount = sum(float(exp['amount']) for exp in expenses if exp.get('source') in ['AI_BOOKING', 'BANK_SYNC'])
        manual_amount = total_amount - digital_amount
        
        # Categorization efficiency (how many expenses are properly categorized)
        categorized_count = len([exp for exp in expenses if exp['category'] != 'OTHER'])
        categorization_rate = (categorized_count / len(expenses)) * 100 if expenses else 0
        
        # Average transaction size
        avg_transaction = total_amount / len(expenses) if expenses else 0
        
        return {
            'digital_expense_ratio': round((digital_amount / total_amount) * 100, 1) if total_amount > 0 else 0,
            'categorization_rate': round(categorization_rate, 1),
            'average_transaction_size': round(avg_transaction, 2),
            'expense_frequency': len(expenses),
            'efficiency_score': round((categorization_rate + (digital_amount / total_amount * 100)) / 2, 1) if total_amount > 0 else 0
        }
    
    async def _detect_advanced_anomalies(self, current_expenses: List[Dict], comparison_expenses: List[Dict]) -> List[Dict[str, Any]]:
        """Detect spending anomalies using statistical analysis"""
        anomalies = []
        
        if not current_expenses:
            return anomalies
        
        # Calculate average expense amounts
        current_amounts = [float(exp['amount']) for exp in current_expenses]
        comparison_amounts = [float(exp['amount']) for exp in comparison_expenses] if comparison_expenses else []
        
        # Find unusually large transactions
        if current_amounts:
            avg_amount = sum(current_amounts) / len(current_amounts)
            std_dev = (sum((x - avg_amount) ** 2 for x in current_amounts) / len(current_amounts)) ** 0.5
            threshold = avg_amount + (2 * std_dev)  # 2 standard deviations
            
            large_transactions = [exp for exp in current_expenses if float(exp['amount']) > threshold]
            for transaction in large_transactions:
                anomalies.append({
                    'type': 'LARGE_TRANSACTION',
                    'amount': float(transaction['amount']),
                    'category': transaction['category'],
                    'description': transaction['description'],
                    'date': transaction['expense_date'].isoformat(),
                    'severity': 'HIGH' if float(transaction['amount']) > threshold * 2 else 'MEDIUM'
                })
        
        # Detect unusual category spending
        current_category_totals = {}
        for expense in current_expenses:
            cat = expense['category']
            current_category_totals[cat] = current_category_totals.get(cat, 0) + float(expense['amount'])
        
        comparison_category_totals = {}
        for expense in comparison_expenses:
            cat = expense['category']
            comparison_category_totals[cat] = comparison_category_totals.get(cat, 0) + float(expense['amount'])
        
        for category, current_total in current_category_totals.items():
            comparison_total = comparison_category_totals.get(category, 0)
            if comparison_total > 0 and current_total > comparison_total * 3:  # 300% increase
                anomalies.append({
                    'type': 'CATEGORY_SPIKE',
                    'category': category,
                    'current_amount': current_total,
                    'previous_amount': comparison_total,
                    'increase_factor': round(current_total / comparison_total, 1),
                    'severity': 'HIGH'
                })
        
        return anomalies
    
    async def _generate_predictive_insights(self, cursor, user_id: str, current_expenses: List[Dict]) -> Dict[str, Any]:
        """Generate predictive insights based on spending patterns"""
        predictions = {}
        
        if not current_expenses:
            return predictions
        
        # Predict month-end spending based on current velocity
        current_date = datetime.now().date()
        days_passed = current_date.day
        days_in_month = 31  # Approximate
        
        current_month_total = sum(float(exp['amount']) for exp in current_expenses)
        daily_average = current_month_total / days_passed if days_passed > 0 else 0
        predicted_month_end = daily_average * days_in_month
        
        predictions['month_end_projection'] = {
            'predicted_total': round(predicted_month_end, 2),
            'current_total': round(current_month_total, 2),
            'confidence': 'HIGH' if days_passed > 10 else 'MEDIUM' if days_passed > 5 else 'LOW'
        }
        
        # Category-wise predictions
        category_totals = {}
        for expense in current_expenses:
            cat = expense['category']
            category_totals[cat] = category_totals.get(cat, 0) + float(expense['amount'])
        
        category_predictions = {}
        for category, total in category_totals.items():
            predicted = (total / days_passed) * days_in_month if days_passed > 0 else total
            category_predictions[category] = round(predicted, 2)
        
        predictions['category_projections'] = category_predictions
        
        return predictions
    
    async def _analyze_spending_behavior(self, expenses: List[Dict]) -> Dict[str, Any]:
        """Analyze user's spending behavior patterns"""
        if not expenses:
            return {}
        
        behavior = {}
        
        # Impulse vs planned spending analysis
        ai_booked = len([exp for exp in expenses if exp.get('source') == 'AI_BOOKING'])
        manual_entries = len([exp for exp in expenses if exp.get('source') == 'MANUAL'])
        
        behavior['spending_style'] = {
            'ai_assisted_ratio': round((ai_booked / len(expenses)) * 100, 1),
            'manual_tracking_ratio': round((manual_entries / len(expenses)) * 100, 1),
            'style_indicator': 'tech_savvy' if ai_booked > manual_entries else 'traditional' if manual_entries > ai_booked else 'balanced'
        }
        
        # Time-based behavior
        expenses_by_hour = {}
        for expense in expenses:
            # If we had time data, we'd analyze it here
            pass
        
        # Amount distribution behavior
        amounts = [float(exp['amount']) for exp in expenses]
        small_transactions = len([amt for amt in amounts if amt < 500])
        medium_transactions = len([amt for amt in amounts if 500 <= amt < 2000])
        large_transactions = len([amt for amt in amounts if amt >= 2000])
        
        behavior['transaction_size_preference'] = {
            'small_transactions_pct': round((small_transactions / len(amounts)) * 100, 1),
            'medium_transactions_pct': round((medium_transactions / len(amounts)) * 100, 1),
            'large_transactions_pct': round((large_transactions / len(amounts)) * 100, 1),
            'spending_pattern': 'frequent_small' if small_transactions > len(amounts) * 0.6 else 'occasional_large' if large_transactions > len(amounts) * 0.3 else 'mixed'
        }
        
        return behavior
    
    async def _generate_optimization_suggestions(self, current_expenses: List[Dict], comparison_expenses: List[Dict]) -> List[Dict[str, Any]]:
        """Generate personalized optimization suggestions"""
        suggestions = []
        
        if not current_expenses:
            return suggestions
        
        # Calculate category totals
        current_totals = {}
        for expense in current_expenses:
            cat = expense['category']
            current_totals[cat] = current_totals.get(cat, 0) + float(expense['amount'])
        
        total_spending = sum(current_totals.values())
        
        # Suggest optimizations for top spending categories
        top_categories = sorted(current_totals.items(), key=lambda x: x[1], reverse=True)[:3]
        
        optimization_tips = {
            'FOOD': "Consider meal planning and cooking at home more often to reduce food delivery costs.",
            'TRANSPORTATION': "Explore public transport options or carpooling to reduce ride booking expenses.",
            'SHOPPING': "Create a shopping list and wait 24 hours before making non-essential purchases.",
            'ENTERTAINMENT': "Look for free or discounted entertainment options in your area.",
            'UTILITIES': "Review your utility bills and consider energy-saving measures.",
            'GROCERIES': "Plan meals weekly and buy generic brands to save on grocery costs.",
            'HEALTHCARE': "Consider preventive care to avoid larger medical expenses later.",
            'TRAVEL': "Book travel in advance and look for deals and discounts."
        }
        
        for category, amount in top_categories:
            percentage = (amount / total_spending) * 100
            if percentage > 30:  # If category is more than 30% of total spending
                suggestions.append({
                    'type': 'CATEGORY_OPTIMIZATION',
                    'category': category,
                    'current_spending': amount,
                    'percentage_of_total': round(percentage, 1),
                    'suggestion': optimization_tips.get(category, f"Review your {category.lower()} expenses for potential savings."),
                    'potential_savings': round(amount * 0.15, 2),  # Suggest 15% savings
                    'priority': 'HIGH'
                })
        
        # Digital payment optimization
        digital_expenses = [exp for exp in current_expenses if exp.get('payment_method') == 'DIGITAL']
        if len(digital_expenses) / len(current_expenses) < 0.7:
            suggestions.append({
                'type': 'PAYMENT_OPTIMIZATION',
                'suggestion': "Use digital payments more often to earn rewards and track expenses automatically.",
                'current_digital_ratio': round((len(digital_expenses) / len(current_expenses)) * 100, 1),
                'priority': 'MEDIUM'
            })
        
        return suggestions

# Factory function
def get_personal_finance_service(postgres_url: str) -> PersonalFinanceService:
    """Get personal finance service instance"""
    return PersonalFinanceService(postgres_url)