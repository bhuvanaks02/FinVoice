"""
SettleCoin Trust Layer System
Implements trust-based expense group eligibility and penalty mechanisms
"""

import os
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import asyncio
from dataclasses import dataclass
import uuid

logger = logging.getLogger(__name__)

@dataclass
class TrustLevel:
    """Trust level configuration"""
    name: str
    min_setl_tokens: int
    max_group_expense: float
    max_groups: int
    settlement_deadline_hours: int
    penalty_rate: float  # Percentage of tokens burnt on delay
    benefits: List[str]

@dataclass
class ExpenseGroupEligibility:
    """User eligibility for expense groups"""
    user_id: str
    current_setl_balance: int
    trust_level: TrustLevel
    eligible_group_amount: float
    active_commitments: float
    available_commitment_capacity: float
    pending_settlements: List[Dict]
    overdue_settlements: List[Dict]

class SettleCoinTrustLayer:
    """Manages trust-based system using SettleCoin (SETL) tokens"""
    
    def __init__(self, db_connection_func):
        self.get_db_connection = db_connection_func
        
        # Define trust levels with escalating requirements and benefits
        self.trust_levels = {
            "Bronze": TrustLevel(
                name="Bronze",
                min_setl_tokens=0,
                max_group_expense=1000.0,  # ₹1,000 max group expense
                max_groups=3,
                settlement_deadline_hours=48,
                penalty_rate=0.10,  # 10% token burn
                benefits=["Basic group expenses", "Standard settlement time"]
            ),
            "Silver": TrustLevel(
                name="Silver", 
                min_setl_tokens=100,
                max_group_expense=5000.0,  # ₹5,000 max group expense
                max_groups=5,
                settlement_deadline_hours=48,
                penalty_rate=0.15,  # 15% token burn
                benefits=["Enhanced group limits", "Priority support", "Lower transaction fees"]
            ),
            "Gold": TrustLevel(
                name="Gold",
                min_setl_tokens=500,
                max_group_expense=20000.0,  # ₹20,000 max group expense
                max_groups=10,
                settlement_deadline_hours=72,  # Longer deadline for Gold
                penalty_rate=0.20,  # 20% token burn
                benefits=["Premium group limits", "Extended deadlines", "Advanced analytics", "VIP support"]
            ),
            "Diamond": TrustLevel(
                name="Diamond",
                min_setl_tokens=2000,
                max_group_expense=100000.0,  # ₹1,00,000 max group expense
                max_groups=25,
                settlement_deadline_hours=96,  # Extended deadline for Diamond
                penalty_rate=0.25,  # 25% token burn  
                benefits=["Unlimited groups", "Corporate features", "Custom settlement terms", "Dedicated support"]
            )
        }
    
    async def get_user_setl_balance(self, user_id: str) -> int:
        """Get user's current SETL token balance"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT SUM(CASE 
                    WHEN transaction_type = 'mint' THEN amount 
                    WHEN transaction_type = 'reward' THEN amount
                    WHEN transaction_type = 'burn' THEN -amount
                    WHEN transaction_type = 'penalty' THEN -amount
                    ELSE 0 
                END) as balance
                FROM setl_balances
                WHERE user_id = %s
            """, (user_id,))
            
            result = cursor.fetchone()
            balance = result['balance'] if result and result['balance'] else 0
            
            conn.close()
            return int(balance)
            
        except Exception as e:
            logger.error(f"Error getting SETL balance for user {user_id}: {e}")
            return 0
    
    async def determine_trust_level(self, user_id: str) -> TrustLevel:
        """Determine user's current trust level based on SETL balance"""
        balance = await self.get_user_setl_balance(user_id)
        
        # Determine trust level based on balance
        if balance >= self.trust_levels["Diamond"].min_setl_tokens:
            return self.trust_levels["Diamond"]
        elif balance >= self.trust_levels["Gold"].min_setl_tokens:
            return self.trust_levels["Gold"]
        elif balance >= self.trust_levels["Silver"].min_setl_tokens:
            return self.trust_levels["Silver"]
        else:
            return self.trust_levels["Bronze"]
    
    async def check_group_expense_eligibility(self, user_id: str, expense_amount: float) -> ExpenseGroupEligibility:
        """Check if user is eligible for a group expense of given amount"""
        try:
            trust_level = await self.determine_trust_level(user_id)
            setl_balance = await self.get_user_setl_balance(user_id)
            
            # Get active commitments (pending settlements where user owes money)
            active_commitments = await self._get_active_commitments(user_id)
            
            # Get pending and overdue settlements
            pending_settlements = await self._get_pending_settlements(user_id)
            overdue_settlements = await self._get_overdue_settlements(user_id)
            
            # Calculate available commitment capacity
            used_capacity = active_commitments
            available_capacity = max(0, trust_level.max_group_expense - used_capacity)
            
            # Determine eligible amount for this specific expense
            eligible_amount = min(available_capacity, expense_amount)
            
            return ExpenseGroupEligibility(
                user_id=user_id,
                current_setl_balance=setl_balance,
                trust_level=trust_level,
                eligible_group_amount=eligible_amount,
                active_commitments=active_commitments,
                available_commitment_capacity=available_capacity,
                pending_settlements=pending_settlements,
                overdue_settlements=overdue_settlements
            )
            
        except Exception as e:
            logger.error(f"Error checking eligibility for user {user_id}: {e}")
            # Return Bronze level as fallback
            return ExpenseGroupEligibility(
                user_id=user_id,
                current_setl_balance=0,
                trust_level=self.trust_levels["Bronze"],
                eligible_group_amount=0,
                active_commitments=0,
                available_commitment_capacity=0,
                pending_settlements=[],
                overdue_settlements=[]
            )
    
    async def _get_active_commitments(self, user_id: str) -> float:
        """Get total amount user currently owes in pending settlements"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT SUM(amount) as total_commitments
                FROM settlements
                WHERE payer_id = %s AND status = 'pending'
            """, (user_id,))
            
            result = cursor.fetchone()
            commitments = float(result['total_commitments']) if result and result['total_commitments'] else 0.0
            
            conn.close()
            return commitments
            
        except Exception as e:
            logger.error(f"Error getting active commitments for user {user_id}: {e}")
            return 0.0
    
    async def _get_pending_settlements(self, user_id: str) -> List[Dict]:
        """Get user's pending settlements"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT id, amount, description, created_at, payee
                FROM settlements
                WHERE payer_id = %s AND status = 'pending'
                ORDER BY created_at ASC
            """, (user_id,))
            
            settlements = []
            for row in cursor.fetchall():
                settlements.append({
                    'id': row['id'],
                    'amount': float(row['amount']),
                    'description': row['description'],
                    'created_at': row['created_at'],
                    'payee': row['payee'],
                    'hours_pending': (datetime.now() - row['created_at']).total_seconds() / 3600
                })
            
            conn.close()
            return settlements
            
        except Exception as e:
            logger.error(f"Error getting pending settlements for user {user_id}: {e}")
            return []
    
    async def _get_overdue_settlements(self, user_id: str) -> List[Dict]:
        """Get user's overdue settlements (>48 hours)"""
        try:
            trust_level = await self.determine_trust_level(user_id)
            deadline_hours = trust_level.settlement_deadline_hours
            
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT id, amount, description, created_at, payee
                FROM settlements
                WHERE payer_id = %s 
                AND status = 'pending'
                AND created_at < %s
                ORDER BY created_at ASC
            """, (user_id, datetime.now() - timedelta(hours=deadline_hours)))
            
            overdue_settlements = []
            for row in cursor.fetchall():
                hours_overdue = (datetime.now() - row['created_at']).total_seconds() / 3600 - deadline_hours
                overdue_settlements.append({
                    'id': row['id'],
                    'amount': float(row['amount']),
                    'description': row['description'],
                    'created_at': row['created_at'],
                    'payee': row['payee'],
                    'hours_overdue': max(0, hours_overdue)
                })
            
            conn.close()
            return overdue_settlements
            
        except Exception as e:
            logger.error(f"Error getting overdue settlements for user {user_id}: {e}")
            return []
    
    async def process_overdue_penalties(self, user_id: str) -> Dict[str, Any]:
        """Process penalties for overdue settlements (burn SETL tokens)"""
        try:
            trust_level = await self.determine_trust_level(user_id)
            overdue_settlements = await self._get_overdue_settlements(user_id)
            
            if not overdue_settlements:
                return {
                    'success': True,
                    'penalties_applied': 0,
                    'tokens_burnt': 0,
                    'message': 'No overdue settlements found'
                }
            
            total_penalties = 0
            total_tokens_burnt = 0
            processed_settlements = []
            
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            for settlement in overdue_settlements:
                # Calculate penalty based on amount and trust level
                settlement_amount = settlement['amount']
                penalty_tokens = int(settlement_amount * trust_level.penalty_rate)
                
                # Check if user has enough tokens for penalty
                current_balance = await self.get_user_setl_balance(user_id)
                
                if current_balance >= penalty_tokens:
                    # Burn tokens as penalty
                    cursor.execute("""
                        INSERT INTO setl_balances (user_id, amount, transaction_type, created_at, metadata)
                        VALUES (%s, %s, %s, %s, %s)
                    """, (
                        user_id, 
                        penalty_tokens, 
                        'penalty', 
                        datetime.now(),
                        f"Penalty for overdue settlement {settlement['id']}"
                    ))
                    
                    # Mark settlement as penalized
                    cursor.execute("""
                        UPDATE settlements 
                        SET penalty_applied = %s, penalty_amount = %s, updated_at = %s
                        WHERE id = %s
                    """, (True, penalty_tokens, datetime.now(), settlement['id']))
                    
                    total_penalties += 1
                    total_tokens_burnt += penalty_tokens
                    processed_settlements.append({
                        'settlement_id': settlement['id'],
                        'amount': settlement_amount,
                        'tokens_burnt': penalty_tokens,
                        'hours_overdue': settlement['hours_overdue']
                    })
                
                else:
                    # Not enough tokens - could implement additional consequences
                    logger.warning(f"User {user_id} has insufficient SETL tokens for penalty on settlement {settlement['id']}")
            
            conn.commit()
            conn.close()
            
            logger.info(f"Processed {total_penalties} penalties for user {user_id}, burnt {total_tokens_burnt} SETL tokens")
            
            return {
                'success': True,
                'penalties_applied': total_penalties,
                'tokens_burnt': total_tokens_burnt,
                'processed_settlements': processed_settlements,
                'message': f'Applied {total_penalties} penalties, burnt {total_tokens_burnt} SETL tokens'
            }
            
        except Exception as e:
            logger.error(f"Error processing penalties for user {user_id}: {e}")
            return {
                'success': False,
                'error': str(e),
                'penalties_applied': 0,
                'tokens_burnt': 0
            }
    
    async def reward_early_settlement(self, user_id: str, settlement_id: str) -> Dict[str, Any]:
        """Reward users for settling early with bonus SETL tokens"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Get settlement details
            cursor.execute("""
                SELECT amount, created_at FROM settlements 
                WHERE id = %s AND payer_id = %s
            """, (settlement_id, user_id))
            
            settlement = cursor.fetchone()
            if not settlement:
                return {'success': False, 'error': 'Settlement not found'}
            
            # Calculate time taken to settle
            hours_taken = (datetime.now() - settlement['created_at']).total_seconds() / 3600
            
            # Reward for settling within 24 hours
            if hours_taken <= 24:
                bonus_tokens = int(settlement['amount'] * 0.05)  # 5% bonus
                reward_type = "early_settlement_24h"
            elif hours_taken <= 12:
                bonus_tokens = int(settlement['amount'] * 0.10)  # 10% bonus for super fast
                reward_type = "early_settlement_12h"
            else:
                return {'success': True, 'bonus_tokens': 0, 'message': 'No early settlement bonus applicable'}
            
            # Mint bonus tokens
            cursor.execute("""
                INSERT INTO setl_balances (user_id, amount, transaction_type, created_at, metadata)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                user_id,
                bonus_tokens,
                'reward',
                datetime.now(),
                f"Early settlement bonus for {settlement_id}"
            ))
            
            conn.commit()
            conn.close()
            
            logger.info(f"Rewarded {bonus_tokens} SETL tokens to user {user_id} for early settlement")
            
            return {
                'success': True,
                'bonus_tokens': bonus_tokens,
                'reward_type': reward_type,
                'hours_taken': round(hours_taken, 2),
                'message': f'Earned {bonus_tokens} SETL tokens for early settlement!'
            }
            
        except Exception as e:
            logger.error(f"Error processing early settlement reward: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_trust_metrics(self, user_id: str) -> Dict[str, Any]:
        """Get comprehensive trust metrics for user"""
        try:
            eligibility = await self.check_group_expense_eligibility(user_id, 0)
            
            # Calculate trust score (0-100)
            trust_score = min(100, (eligibility.current_setl_balance / 2000) * 100)
            
            # Get settlement history stats
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Settlement reliability metrics
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_settlements,
                    COUNT(CASE WHEN status = 'completed' THEN 1 END) as completed_settlements,
                    COUNT(CASE WHEN penalty_applied = true THEN 1 END) as penalized_settlements,
                    AVG(EXTRACT(EPOCH FROM (completed_at - created_at))/3600) as avg_settlement_hours
                FROM settlements
                WHERE payer_id = %s
            """, (user_id,))
            
            stats = cursor.fetchone()
            conn.close()
            
            total_settlements = stats['total_settlements'] if stats else 0
            reliability_rate = (stats['completed_settlements'] / total_settlements * 100) if total_settlements > 0 else 100
            
            return {
                'user_id': user_id,
                'trust_level': eligibility.trust_level.name,
                'setl_balance': eligibility.current_setl_balance,
                'trust_score': round(trust_score, 1),
                'max_group_expense': eligibility.trust_level.max_group_expense,
                'available_capacity': eligibility.available_commitment_capacity,
                'active_commitments': eligibility.active_commitments,
                'pending_settlements_count': len(eligibility.pending_settlements),
                'overdue_settlements_count': len(eligibility.overdue_settlements),
                'settlement_reliability_rate': round(reliability_rate, 1),
                'avg_settlement_time_hours': round(stats['avg_settlement_hours'], 1) if stats and stats['avg_settlement_hours'] else 0,
                'benefits': eligibility.trust_level.benefits,
                'next_level_requirement': self._get_next_level_requirement(eligibility.trust_level.name)
            }
            
        except Exception as e:
            logger.error(f"Error getting trust metrics for user {user_id}: {e}")
            return {'error': str(e)}
    
    def _get_next_level_requirement(self, current_level: str) -> Dict[str, Any]:
        """Get requirement for next trust level"""
        level_order = ["Bronze", "Silver", "Gold", "Diamond"]
        
        try:
            current_index = level_order.index(current_level)
            if current_index < len(level_order) - 1:
                next_level = level_order[current_index + 1]
                next_level_config = self.trust_levels[next_level]
                return {
                    'level': next_level,
                    'tokens_needed': next_level_config.min_setl_tokens,
                    'benefits': next_level_config.benefits
                }
            else:
                return {'level': 'Maximum level reached', 'tokens_needed': 0, 'benefits': []}
        except ValueError:
            return {'level': 'Unknown', 'tokens_needed': 0, 'benefits': []}

# Factory function
def create_trust_layer(db_connection_func) -> SettleCoinTrustLayer:
    """Create trust layer service instance"""
    return SettleCoinTrustLayer(db_connection_func)