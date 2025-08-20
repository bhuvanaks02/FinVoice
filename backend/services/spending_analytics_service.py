"""
Advanced Spending Analytics Service for FinVoice
AI-powered financial insights with OpenAI integration
"""

import os
import json
import logging
import asyncio
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
import openai
from openai import OpenAI
from dataclasses import dataclass
import numpy as np
from collections import defaultdict
import calendar

from models.database import get_db_manager

logger = logging.getLogger(__name__)

@dataclass
class SpendingInsight:
    type: str  # 'warning', 'info', 'success', 'tip'
    severity: str  # 'low', 'medium', 'high'
    message: str
    category: Optional[str] = None
    amount_impact: Optional[float] = None
    confidence: float = 1.0

@dataclass
class BudgetAlert:
    category: str
    spent: float
    budget: float
    percentage: float
    trend: str  # 'increasing', 'decreasing', 'stable'
    prediction: str  # predicted outcome

class SpendingAnalyticsService:
    """AI-powered spending analytics with intelligent insights"""
    
    def __init__(self):
        self.db_manager = get_db_manager()
        self.openai_client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
        
        # Spending categories mapping
        self.category_mapping = {
            'food': ['restaurant', 'food', 'dining', 'zomato', 'swiggy', 'uber eats'],
            'transport': ['uber', 'ola', 'taxi', 'metro', 'bus', 'fuel', 'petrol'],
            'shopping': ['amazon', 'flipkart', 'mall', 'clothing', 'electronics'],
            'entertainment': ['movie', 'netflix', 'spotify', 'gaming', 'concert'],
            'utilities': ['electricity', 'water', 'gas', 'internet', 'mobile'],
            'healthcare': ['doctor', 'medicine', 'hospital', 'pharmacy'],
            'other': []
        }
        
        # AI insight prompts
        self.insight_prompts = {
            'spending_pattern': """Analyze this user's spending data and provide 3 key insights about their spending patterns. 
            Focus on trends, unusual spikes, and actionable recommendations. Be specific and helpful.""",
            
            'budget_optimization': """Based on this spending data and budget information, suggest 3 specific ways 
            this user can optimize their budget. Include practical, actionable advice.""",
            
            'savings_opportunities': """Identify 2-3 specific opportunities where this user could save money 
            based on their spending patterns. Be concrete and realistic."""
        }
        
        logger.info("Spending Analytics Service initialized with AI insights")
    
    async def get_spending_analytics(self, user_id: str, period: str = 'current_month') -> Dict[str, Any]:
        """Get comprehensive spending analytics for user"""
        try:
            # Get date range for period
            start_date, end_date = self._get_period_dates(period)
            
            # Fetch spending data
            transactions = self.db_manager.get_user_transactions(user_id, start_date, end_date)
            budgets = self.db_manager.get_user_budgets(user_id)
            goals = self.db_manager.get_user_financial_goals(user_id)
            
            # Process spending data
            analytics = {
                'monthly_spending': await self._calculate_monthly_spending(transactions),
                'daily_spending': await self._calculate_daily_spending(transactions),
                'category_breakdown': await self._calculate_category_breakdown(transactions),
                'budget_status': await self._calculate_budget_status(transactions, budgets, period),
                'trends': await self._calculate_spending_trends(user_id, transactions),
                'goals': await self._process_financial_goals(goals, transactions),
                'insights': await self._generate_ai_insights(user_id, transactions, budgets, period)
            }
            
            return analytics
            
        except Exception as e:
            logger.error(f"Spending analytics generation failed: {e}")
            return {
                'monthly_spending': {},
                'daily_spending': [],
                'category_breakdown': [],
                'budget_status': [],
                'trends': {'total_trend': 0, 'category_trends': {}},
                'goals': [],
                'insights': [SpendingInsight(
                    type='error',
                    severity='low',
                    message='Unable to generate spending analytics at this time.'
                ).__dict__]
            }
    
    def _get_period_dates(self, period: str) -> Tuple[datetime, datetime]:
        """Get start and end dates for the specified period"""
        now = datetime.now()
        
        if period == 'current_month':
            start_date = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            end_date = now
        elif period == 'last_month':
            # Last month
            last_month = now.replace(day=1) - timedelta(days=1)
            start_date = last_month.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            end_date = last_month.replace(day=calendar.monthrange(last_month.year, last_month.month)[1], 
                                        hour=23, minute=59, second=59)
        elif period == 'last_3_months':
            start_date = (now - timedelta(days=90)).replace(hour=0, minute=0, second=0, microsecond=0)
            end_date = now
        elif period == 'last_6_months':
            start_date = (now - timedelta(days=180)).replace(hour=0, minute=0, second=0, microsecond=0)
            end_date = now
        elif period == 'current_year':
            start_date = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
            end_date = now
        else:
            # Default to current month
            start_date = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            end_date = now
        
        return start_date, end_date
    
    async def _calculate_monthly_spending(self, transactions: List[Dict[str, Any]]) -> Dict[str, float]:
        """Calculate spending by category for the month"""
        monthly_spending = defaultdict(float)
        
        for transaction in transactions:
            category = self._categorize_transaction(transaction)
            amount = float(transaction.get('amount', 0))
            monthly_spending[category] += amount
        
        return dict(monthly_spending)
    
    async def _calculate_daily_spending(self, transactions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Calculate daily spending breakdown"""
        daily_spending = defaultdict(lambda: defaultdict(float))
        
        for transaction in transactions:
            transaction_date = transaction.get('created_at')
            if isinstance(transaction_date, str):
                transaction_date = datetime.fromisoformat(transaction_date.replace('Z', '+00:00'))
            
            date_str = transaction_date.strftime('%Y-%m-%d')
            category = self._categorize_transaction(transaction)
            amount = float(transaction.get('amount', 0))
            
            daily_spending[date_str]['total'] += amount
            daily_spending[date_str][category] += amount
        
        # Convert to list format expected by frontend
        result = []
        for date_str, data in sorted(daily_spending.items()):
            result.append({
                'date': date_str,
                'amount': data['total'],
                'category': 'mixed'  # You could add logic to determine primary category
            })
        
        return result
    
    async def _calculate_category_breakdown(self, transactions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Calculate category breakdown with percentages"""
        category_totals = defaultdict(float)
        total_spent = 0
        
        for transaction in transactions:
            category = self._categorize_transaction(transaction)
            amount = float(transaction.get('amount', 0))
            category_totals[category] += amount
            total_spent += amount
        
        if total_spent == 0:
            return []
        
        result = []
        for category, amount in category_totals.items():
            percentage = round((amount / total_spent) * 100, 1)
            result.append({
                'category': category,
                'amount': amount,
                'percentage': percentage
            })
        
        return sorted(result, key=lambda x: x['amount'], reverse=True)
    
    async def _calculate_budget_status(self, transactions: List[Dict[str, Any]], 
                                     budgets: List[Dict[str, Any]], period: str) -> List[Dict[str, Any]]:
        """Calculate budget status for each category"""
        if not budgets:
            return []
        
        # Calculate spending by category
        category_spending = defaultdict(float)
        for transaction in transactions:
            category = self._categorize_transaction(transaction)
            amount = float(transaction.get('amount', 0))
            category_spending[category] += amount
        
        result = []
        for budget in budgets:
            category = budget['category']
            budget_amount = float(budget['amount'])
            spent = category_spending.get(category, 0)
            percentage = (spent / budget_amount * 100) if budget_amount > 0 else 0
            
            result.append({
                'category': category,
                'spent': spent,
                'budget': budget_amount,
                'percentage': round(percentage, 1)
            })
        
        return result
    
    async def _calculate_spending_trends(self, user_id: str, current_transactions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate spending trends compared to previous period"""
        try:
            # Get current period total
            current_total = sum(float(t.get('amount', 0)) for t in current_transactions)
            
            # Get previous period for comparison (simplified - would need more complex logic)
            # For now, return mock trend data
            trends = {
                'total_trend': 5.2,  # Mock: 5.2% increase
                'category_trends': {
                    'food': -2.1,      # Mock: 2.1% decrease in food spending
                    'transport': 15.3,  # Mock: 15.3% increase in transport
                    'shopping': -8.7   # Mock: 8.7% decrease in shopping
                }
            }
            
            return trends
            
        except Exception as e:
            logger.error(f"Trend calculation failed: {e}")
            return {'total_trend': 0, 'category_trends': {}}
    
    async def _process_financial_goals(self, goals: List[Dict[str, Any]], 
                                     transactions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Process financial goals and calculate progress"""
        if not goals:
            return []
        
        result = []
        for goal in goals:
            # Calculate current progress (this would be more complex in reality)
            target = float(goal.get('target_amount', 0))
            # Mock current progress
            current = target * 0.3  # Mock: 30% progress
            
            result.append({
                'id': goal.get('id', ''),
                'category': goal.get('category', ''),
                'target': target,
                'current': current,
                'deadline': goal.get('deadline', '').split('T')[0] if goal.get('deadline') else ''
            })
        
        return result
    
    async def _generate_ai_insights(self, user_id: str, transactions: List[Dict[str, Any]], 
                                  budgets: List[Dict[str, Any]], period: str) -> List[Dict[str, Any]]:
        """Generate AI-powered spending insights using OpenAI"""
        try:
            if not transactions:
                return [SpendingInsight(
                    type='info',
                    severity='low',
                    message='Start tracking your expenses to get personalized insights!'
                ).__dict__]
            
            # Prepare spending summary for AI analysis
            spending_summary = await self._prepare_spending_summary(transactions, budgets)
            
            # Generate insights using OpenAI
            insights = []
            
            # Pattern analysis insight
            pattern_insight = await self._get_ai_insight(
                self.insight_prompts['spending_pattern'],
                spending_summary
            )
            if pattern_insight:
                insights.append(SpendingInsight(
                    type='info',
                    severity='medium',
                    message=pattern_insight,
                    confidence=0.85
                ).__dict__)
            
            # Budget optimization insight
            if budgets:
                budget_insight = await self._get_ai_insight(
                    self.insight_prompts['budget_optimization'],
                    spending_summary
                )
                if budget_insight:
                    insights.append(SpendingInsight(
                        type='tip',
                        severity='medium',
                        message=budget_insight,
                        confidence=0.8
                    ).__dict__)
            
            # High spending alerts
            high_spending_categories = await self._detect_high_spending(transactions)
            for category, amount in high_spending_categories:
                insights.append(SpendingInsight(
                    type='warning',
                    severity='high',
                    message=f"High {category} spending detected: ₹{amount:,.0f}. Consider reviewing your {category} expenses.",
                    category=category,
                    amount_impact=amount,
                    confidence=0.9
                ).__dict__)
            
            # Savings opportunities
            savings_insight = await self._identify_savings_opportunities(transactions)
            if savings_insight:
                insights.append(SpendingInsight(
                    type='success',
                    severity='low',
                    message=savings_insight,
                    confidence=0.75
                ).__dict__)
            
            return insights[:3]  # Return top 3 insights
            
        except Exception as e:
            logger.error(f"AI insight generation failed: {e}")
            return [SpendingInsight(
                type='info',
                severity='low',
                message='Keep tracking your spending to unlock AI-powered insights!'
            ).__dict__]
    
    async def _prepare_spending_summary(self, transactions: List[Dict[str, Any]], 
                                      budgets: List[Dict[str, Any]]) -> str:
        """Prepare spending summary for AI analysis"""
        try:
            total_spent = sum(float(t.get('amount', 0)) for t in transactions)
            transaction_count = len(transactions)
            
            # Category breakdown
            category_spending = defaultdict(float)
            for transaction in transactions:
                category = self._categorize_transaction(transaction)
                amount = float(transaction.get('amount', 0))
                category_spending[category] += amount
            
            # Budget analysis
            budget_info = ""
            if budgets:
                budget_info = "Budgets: "
                for budget in budgets:
                    category = budget['category']
                    budget_amount = float(budget['amount'])
                    spent = category_spending.get(category, 0)
                    percentage = (spent / budget_amount * 100) if budget_amount > 0 else 0
                    budget_info += f"{category}: ₹{spent:,.0f}/₹{budget_amount:,.0f} ({percentage:.0f}%); "
            
            summary = f"""
            User spending analysis:
            - Total spent: ₹{total_spent:,.0f}
            - Transactions: {transaction_count}
            - Top categories: {dict(sorted(category_spending.items(), key=lambda x: x[1], reverse=True)[:3])}
            {budget_info}
            """
            
            return summary.strip()
            
        except Exception as e:
            logger.error(f"Spending summary preparation failed: {e}")
            return "Limited spending data available"
    
    async def _get_ai_insight(self, prompt: str, spending_data: str) -> Optional[str]:
        """Get AI insight using OpenAI"""
        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {
                        "role": "system", 
                        "content": "You are a helpful financial advisor. Provide practical, specific advice in 1-2 sentences. Be encouraging and actionable."
                    },
                    {
                        "role": "user", 
                        "content": f"{prompt}\n\nSpending data:\n{spending_data}"
                    }
                ],
                max_tokens=150,
                temperature=0.7
            )
            
            insight = response.choices[0].message.content.strip()
            return insight if len(insight) > 10 else None
            
        except Exception as e:
            logger.error(f"AI insight generation failed: {e}")
            return None
    
    async def _detect_high_spending(self, transactions: List[Dict[str, Any]]) -> List[Tuple[str, float]]:
        """Detect categories with unusually high spending"""
        try:
            category_spending = defaultdict(float)
            for transaction in transactions:
                category = self._categorize_transaction(transaction)
                amount = float(transaction.get('amount', 0))
                category_spending[category] += amount
            
            total_spent = sum(category_spending.values())
            if total_spent == 0:
                return []
            
            # Detect categories that are more than 40% of total spending
            high_spending = []
            for category, amount in category_spending.items():
                percentage = (amount / total_spent) * 100
                if percentage > 40 and amount > 5000:  # More than 40% and above ₹5000
                    high_spending.append((category, amount))
            
            return high_spending
            
        except Exception as e:
            logger.error(f"High spending detection failed: {e}")
            return []
    
    async def _identify_savings_opportunities(self, transactions: List[Dict[str, Any]]) -> Optional[str]:
        """Identify specific savings opportunities"""
        try:
            category_spending = defaultdict(float)
            category_counts = defaultdict(int)
            
            for transaction in transactions:
                category = self._categorize_transaction(transaction)
                amount = float(transaction.get('amount', 0))
                category_spending[category] += amount
                category_counts[category] += 1
            
            # Look for frequent small transactions that could be optimized
            frequent_categories = [(cat, count, amount) for cat, count, amount in 
                                 [(c, category_counts[c], category_spending[c]) for c in category_counts]
                                 if count >= 5 and amount / count < 500]  # Frequent small transactions
            
            if frequent_categories:
                cat, count, total = max(frequent_categories, key=lambda x: x[2])
                avg_amount = total / count
                potential_savings = total * 0.15  # Assume 15% savings potential
                
                return f"You made {count} {cat} transactions averaging ₹{avg_amount:.0f}. Consider bulk purchases or subscriptions to save up to ₹{potential_savings:.0f}."
            
            return None
            
        except Exception as e:
            logger.error(f"Savings opportunity identification failed: {e}")
            return None
    
    def _categorize_transaction(self, transaction: Dict[str, Any]) -> str:
        """Categorize transaction based on description"""
        description = transaction.get('description', '').lower()
        merchant = transaction.get('merchant', '').lower()
        combined_text = f"{description} {merchant}"
        
        for category, keywords in self.category_mapping.items():
            if any(keyword in combined_text for keyword in keywords):
                return category
        
        return 'other'
    
    async def set_user_budget(self, user_id: str, category: str, amount: float) -> Dict[str, Any]:
        """Set or update user budget for a category"""
        try:
            success = self.db_manager.set_user_budget(user_id, category, amount)
            
            if success:
                return {
                    'success': True,
                    'message': f'Budget set for {category}: ₹{amount:,.0f}'
                }
            else:
                return {
                    'success': False,
                    'error': 'Failed to set budget'
                }
                
        except Exception as e:
            logger.error(f"Budget setting failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def get_spending_predictions(self, user_id: str) -> Dict[str, Any]:
        """Get AI-powered spending predictions"""
        try:
            # Get historical data
            end_date = datetime.now()
            start_date = end_date - timedelta(days=90)  # 3 months of data
            
            transactions = self.db_manager.get_user_transactions(user_id, start_date, end_date)
            
            if len(transactions) < 10:
                return {
                    'success': False,
                    'message': 'Need more transaction history for predictions'
                }
            
            # Simple trend-based prediction (in production, use more sophisticated ML)
            monthly_totals = defaultdict(float)
            for transaction in transactions:
                transaction_date = transaction.get('created_at')
                if isinstance(transaction_date, str):
                    transaction_date = datetime.fromisoformat(transaction_date.replace('Z', '+00:00'))
                
                month_key = transaction_date.strftime('%Y-%m')
                amount = float(transaction.get('amount', 0))
                monthly_totals[month_key] += amount
            
            # Calculate trend
            monthly_values = list(monthly_totals.values())
            if len(monthly_values) >= 2:
                trend = (monthly_values[-1] - monthly_values[-2]) / monthly_values[-2] * 100
            else:
                trend = 0
            
            # Predict next month
            current_avg = sum(monthly_values) / len(monthly_values)
            predicted_next_month = current_avg * (1 + trend / 100)
            
            return {
                'success': True,
                'predictions': {
                    'next_month_spending': round(predicted_next_month, 2),
                    'trend_percentage': round(trend, 1),
                    'confidence': min(len(transactions) / 50, 1.0)  # Higher confidence with more data
                }
            }
            
        except Exception as e:
            logger.error(f"Spending prediction failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }

# Global service instance
spending_analytics_service: Optional[SpendingAnalyticsService] = None

def get_spending_analytics_service() -> SpendingAnalyticsService:
    """Get global spending analytics service instance"""
    global spending_analytics_service
    if spending_analytics_service is None:
        spending_analytics_service = SpendingAnalyticsService()
    return spending_analytics_service