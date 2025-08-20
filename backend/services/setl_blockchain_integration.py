"""
SETL Blockchain Integration Service for FinVoice
Complete Base chain integration with commerce transactions and group expenses
"""

import os
import json
import logging
import time
import asyncio
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from decimal import Decimal
from web3 import Web3
from web3.middleware import geth_poa_middleware
from eth_account import Account
import requests

from models.database import get_db_manager

logger = logging.getLogger(__name__)

# SETL Token Contract ABI (simplified)
SETL_TOKEN_ABI = [
    {
        "constant": True,
        "inputs": [{"name": "_owner", "type": "address"}],
        "name": "balanceOf",
        "outputs": [{"name": "balance", "type": "uint256"}],
        "type": "function"
    },
    {
        "constant": False,
        "inputs": [
            {"name": "_to", "type": "address"},
            {"name": "_value", "type": "uint256"}
        ],
        "name": "transfer",
        "outputs": [{"name": "", "type": "bool"}],
        "type": "function"
    },
    {
        "constant": False,
        "inputs": [
            {"name": "_spender", "type": "address"},
            {"name": "_value", "type": "uint256"}
        ],
        "name": "approve",
        "outputs": [{"name": "", "type": "bool"}],
        "type": "function"
    },
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "name": "from", "type": "address"},
            {"indexed": True, "name": "to", "type": "address"},
            {"indexed": False, "name": "value", "type": "uint256"}
        ],
        "name": "Transfer",
        "type": "event"
    }
]

# Group Settlement Contract ABI
GROUP_SETTLEMENT_ABI = [
    {
        "constant": False,
        "inputs": [
            {"name": "_expenseId", "type": "uint256"},
            {"name": "_members", "type": "address[]"},
            {"name": "_amounts", "type": "uint256[]"},
            {"name": "_description", "type": "string"}
        ],
        "name": "createGroupExpense",
        "outputs": [{"name": "", "type": "bool"}],
        "type": "function"
    },
    {
        "constant": False,
        "inputs": [
            {"name": "_expenseId", "type": "uint256"}
        ],
        "name": "settleExpense",
        "outputs": [{"name": "", "type": "bool"}],
        "type": "function"
    },
    {
        "constant": True,
        "inputs": [
            {"name": "_expenseId", "type": "uint256"}
        ],
        "name": "getExpenseStatus",
        "outputs": [
            {"name": "settled", "type": "bool"},
            {"name": "totalAmount", "type": "uint256"},
            {"name": "memberCount", "type": "uint256"}
        ],
        "type": "function"
    }
]

@dataclass
class BlockchainTransaction:
    tx_hash: str
    from_address: str
    to_address: str
    amount: Decimal
    gas_used: int
    gas_price: int
    status: str
    block_number: int
    timestamp: datetime

@dataclass
class SETLReward:
    user_id: str
    transaction_type: str
    amount: Decimal
    multiplier: float
    base_amount: Decimal
    reason: str
    tx_hash: Optional[str] = None

class SETLBlockchainService:
    """Complete SETL blockchain integration service"""
    
    def __init__(self):
        self.db_manager = get_db_manager()
        
        # Base chain configuration
        self.base_rpc_url = os.getenv('BASE_RPC_URL', 'https://mainnet.base.org')
        self.base_chain_id = 8453  # Base Mainnet
        self.testnet_rpc_url = os.getenv('BASE_TESTNET_RPC_URL', 'https://goerli.base.org')
        self.testnet_chain_id = 84531  # Base Goerli Testnet
        
        # Use testnet for development
        self.use_testnet = os.getenv('USE_TESTNET', 'true').lower() == 'true'
        self.rpc_url = self.testnet_rpc_url if self.use_testnet else self.base_rpc_url
        self.chain_id = self.testnet_chain_id if self.use_testnet else self.base_chain_id
        
        # Initialize Web3
        self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))
        self.w3.middleware_onion.inject(geth_poa_middleware, layer=0)
        
        # Contract addresses (would be deployed contracts)
        self.setl_token_address = os.getenv('SETL_TOKEN_ADDRESS', '0x1234567890123456789012345678901234567890')
        self.group_settlement_address = os.getenv('GROUP_SETTLEMENT_ADDRESS', '0x0987654321098765432109876543210987654321')
        
        # FinVoice treasury wallet
        self.treasury_private_key = os.getenv('TREASURY_PRIVATE_KEY', '')
        self.treasury_address = Account.from_key(self.treasury_private_key).address if self.treasury_private_key else None
        
        # Initialize contracts
        self.setl_contract = self.w3.eth.contract(
            address=self.setl_token_address,
            abi=SETL_TOKEN_ABI
        )
        
        self.settlement_contract = self.w3.eth.contract(
            address=self.group_settlement_address,
            abi=GROUP_SETTLEMENT_ABI
        )
        
        # Reward multipliers
        self.reward_multipliers = {
            'food_order': 1.0,
            'ride_booking': 0.8,
            'shopping': 1.2,
            'group_expense_creation': 2.0,
            'group_expense_settlement': 1.5,
            'referral': 3.0,
            'trust_level_bonus': {
                'Bronze': 1.0,
                'Silver': 1.2,
                'Gold': 1.5,
                'Platinum': 2.0
            }
        }
        
        logger.info(f"SETL Blockchain Service initialized on {'testnet' if self.use_testnet else 'mainnet'}")
    
    async def process_commerce_transaction(self, user_id: str, order_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process SETL rewards for commerce transactions"""
        try:
            # Calculate SETL reward based on transaction
            reward = self._calculate_commerce_reward(user_id, order_data)
            
            # Check if user has wallet connected
            user_wallet = self.db_manager.get_user_wallet_address(user_id)
            if not user_wallet:
                # Store pending reward for when user connects wallet
                self.db_manager.store_pending_setl_reward(user_id, asdict(reward))
                return {
                    'success': True,
                    'reward_earned': float(reward.amount),
                    'status': 'pending_wallet_connection',
                    'message': f'Earned {reward.amount} SETL! Connect wallet to claim rewards.'
                }
            
            # Execute blockchain transaction
            tx_result = await self._mint_setl_tokens(user_wallet, reward.amount, reward.reason)
            
            if tx_result['success']:
                # Update user's SETL balance in database
                self.db_manager.update_user_setl_balance(user_id, float(reward.amount))
                
                # Store transaction record
                blockchain_tx = BlockchainTransaction(
                    tx_hash=tx_result['tx_hash'],
                    from_address=self.treasury_address,
                    to_address=user_wallet,
                    amount=reward.amount,
                    gas_used=tx_result.get('gas_used', 0),
                    gas_price=tx_result.get('gas_price', 0),
                    status='confirmed',
                    block_number=tx_result.get('block_number', 0),
                    timestamp=datetime.now()
                )
                
                self.db_manager.store_blockchain_transaction(user_id, asdict(blockchain_tx))
                
                return {
                    'success': True,
                    'reward_earned': float(reward.amount),
                    'tx_hash': tx_result['tx_hash'],
                    'status': 'confirmed',
                    'message': f'Earned {reward.amount} SETL tokens! Transaction confirmed.'
                }
            else:
                return {
                    'success': False,
                    'error': tx_result.get('error', 'Blockchain transaction failed'),
                    'reward_calculated': float(reward.amount)
                }
                
        except Exception as e:
            logger.error(f"Commerce transaction processing failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _calculate_commerce_reward(self, user_id: str, order_data: Dict[str, Any]) -> SETLReward:
        """Calculate SETL reward for commerce transaction"""
        service_type = order_data.get('service_type', 'food_order')
        order_amount = Decimal(str(order_data.get('amount', 0)))
        
        # Base reward: 1% of transaction value (minimum 5 SETL, maximum 100 SETL)
        base_reward = max(Decimal('5'), min(order_amount * Decimal('0.01'), Decimal('100')))
        
        # Apply service type multiplier
        multiplier = self.reward_multipliers.get(service_type, 1.0)
        
        # Apply trust level bonus
        user_trust_level = self.db_manager.get_user_trust_level(user_id)
        trust_multiplier = self.reward_multipliers['trust_level_bonus'].get(user_trust_level, 1.0)
        
        final_reward = base_reward * Decimal(str(multiplier * trust_multiplier))
        
        return SETLReward(
            user_id=user_id,
            transaction_type=service_type,
            amount=final_reward,
            multiplier=multiplier * trust_multiplier,
            base_amount=base_reward,
            reason=f"Commerce reward for {service_type.replace('_', ' ')}"
        )
    
    async def create_group_expense_on_chain(self, expense_id: str, expense_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create group expense settlement contract on blockchain"""
        try:
            creator_wallet = self.db_manager.get_user_wallet_address(expense_data['user_id'])
            if not creator_wallet:
                return {
                    'success': False,
                    'error': 'Creator wallet not connected'
                }
            
            # Get member wallet addresses
            member_wallets = []
            member_amounts = []
            
            for member in expense_data['members']:
                wallet = self.db_manager.get_user_wallet_address(member['user_id'])
                if wallet:
                    member_wallets.append(wallet)
                    member_amounts.append(int(member['amount'] * 10**18))  # Convert to wei
                else:
                    # Skip members without wallets for now
                    continue
            
            if len(member_wallets) < 2:
                return {
                    'success': False,
                    'error': 'At least 2 members need connected wallets'
                }
            
            # Create blockchain transaction
            tx_data = self.settlement_contract.functions.createGroupExpense(
                int(expense_id),
                member_wallets,
                member_amounts,
                expense_data['description']
            )
            
            tx_result = await self._execute_contract_transaction(
                tx_data,
                creator_wallet,
                self.db_manager.get_user_private_key(expense_data['user_id'])  # In production, use secure key management
            )
            
            if tx_result['success']:
                # Update expense with blockchain data
                self.db_manager.update_group_expense_blockchain_data(expense_id, {
                    'tx_hash': tx_result['tx_hash'],
                    'contract_address': self.group_settlement_address,
                    'status': 'on_chain'
                })
                
                # Reward creator for creating group expense
                creator_reward = SETLReward(
                    user_id=expense_data['user_id'],
                    transaction_type='group_expense_creation',
                    amount=Decimal('50'),  # Fixed 50 SETL for creating group expense
                    multiplier=self.reward_multipliers['group_expense_creation'],
                    base_amount=Decimal('25'),
                    reason="Created group expense settlement"
                )
                
                await self._mint_setl_tokens(creator_wallet, creator_reward.amount, creator_reward.reason)
                
                return {
                    'success': True,
                    'tx_hash': tx_result['tx_hash'],
                    'message': 'Group expense created on blockchain',
                    'reward_earned': 50
                }
            else:
                return tx_result
                
        except Exception as e:
            logger.error(f"Group expense blockchain creation failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def settle_group_expense_on_chain(self, expense_id: str, settler_user_id: str) -> Dict[str, Any]:
        """Settle group expense on blockchain and distribute rewards"""
        try:
            settler_wallet = self.db_manager.get_user_wallet_address(settler_user_id)
            if not settler_wallet:
                return {
                    'success': False,
                    'error': 'Settler wallet not connected'
                }
            
            # Execute settlement transaction
            tx_data = self.settlement_contract.functions.settleExpense(int(expense_id))
            
            tx_result = await self._execute_contract_transaction(
                tx_data,
                settler_wallet,
                self.db_manager.get_user_private_key(settler_user_id)
            )
            
            if tx_result['success']:
                # Get all members of the expense
                expense_data = self.db_manager.get_group_expense(expense_id)
                members = expense_data.get('members', [])
                
                # Reward all members for participating in settlement
                settlement_reward = Decimal('25')  # 25 SETL per member
                
                for member in members:
                    member_wallet = self.db_manager.get_user_wallet_address(member['user_id'])
                    if member_wallet:
                        await self._mint_setl_tokens(
                            member_wallet, 
                            settlement_reward, 
                            "Group expense settlement participation"
                        )
                        
                        self.db_manager.update_user_setl_balance(member['user_id'], float(settlement_reward))
                
                # Extra reward for the settler
                await self._mint_setl_tokens(
                    settler_wallet,
                    settlement_reward,
                    "Group expense settlement completion"
                )
                
                # Update expense status
                self.db_manager.update_group_expense_status(expense_id, 'settled_on_chain')
                
                return {
                    'success': True,
                    'tx_hash': tx_result['tx_hash'],
                    'message': 'Group expense settled on blockchain',
                    'rewards_distributed': len(members) * float(settlement_reward)
                }
            else:
                return tx_result
                
        except Exception as e:
            logger.error(f"Group expense settlement failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _mint_setl_tokens(self, to_address: str, amount: Decimal, reason: str) -> Dict[str, Any]:
        """Mint SETL tokens to user address"""
        try:
            if not self.treasury_private_key:
                # For development, simulate token minting
                return {
                    'success': True,
                    'tx_hash': f"0x{os.urandom(32).hex()}",
                    'simulated': True,
                    'amount': float(amount),
                    'to_address': to_address
                }
            
            # Convert amount to wei (18 decimals)
            amount_wei = int(amount * 10**18)
            
            # Prepare transaction
            transaction = self.setl_contract.functions.transfer(
                to_address,
                amount_wei
            ).buildTransaction({
                'chainId': self.chain_id,
                'gas': 100000,
                'gasPrice': self.w3.toWei('10', 'gwei'),
                'nonce': self.w3.eth.get_transaction_count(self.treasury_address),
            })
            
            # Sign and send transaction
            signed_txn = self.w3.eth.account.sign_transaction(transaction, self.treasury_private_key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_txn.rawTransaction)
            
            # Wait for confirmation
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
            
            return {
                'success': receipt.status == 1,
                'tx_hash': tx_hash.hex(),
                'gas_used': receipt.gasUsed,
                'block_number': receipt.blockNumber,
                'amount': float(amount)
            }
            
        except Exception as e:
            logger.error(f"Token minting failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _execute_contract_transaction(self, tx_data, from_address: str, private_key: str) -> Dict[str, Any]:
        """Execute a smart contract transaction"""
        try:
            # Build transaction
            transaction = tx_data.buildTransaction({
                'chainId': self.chain_id,
                'gas': 300000,
                'gasPrice': self.w3.toWei('10', 'gwei'),
                'nonce': self.w3.eth.get_transaction_count(from_address),
            })
            
            # Sign and send
            signed_txn = self.w3.eth.account.sign_transaction(transaction, private_key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_txn.rawTransaction)
            
            # Wait for confirmation
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
            
            return {
                'success': receipt.status == 1,
                'tx_hash': tx_hash.hex(),
                'gas_used': receipt.gasUsed,
                'block_number': receipt.blockNumber
            }
            
        except Exception as e:
            logger.error(f"Contract transaction failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_user_setl_balance(self, user_id: str) -> Dict[str, Any]:
        """Get user's SETL token balance from blockchain"""
        try:
            wallet_address = self.db_manager.get_user_wallet_address(user_id)
            if not wallet_address:
                return {
                    'success': False,
                    'error': 'Wallet not connected',
                    'balance': 0
                }
            
            # Get balance from blockchain
            balance_wei = self.setl_contract.functions.balanceOf(wallet_address).call()
            balance = Decimal(balance_wei) / Decimal(10**18)
            
            # Update database
            self.db_manager.update_user_setl_balance(user_id, float(balance))
            
            return {
                'success': True,
                'balance': float(balance),
                'balance_wei': balance_wei,
                'wallet_address': wallet_address
            }
            
        except Exception as e:
            logger.error(f"Balance fetch failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'balance': 0
            }
    
    def get_transaction_history(self, user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get user's SETL transaction history"""
        try:
            transactions = self.db_manager.get_user_blockchain_transactions(user_id, limit)
            
            # Enhance with current status from blockchain
            enhanced_transactions = []
            for tx in transactions:
                try:
                    receipt = self.w3.eth.get_transaction_receipt(tx['tx_hash'])
                    tx['current_status'] = 'confirmed' if receipt.status == 1 else 'failed'
                    tx['confirmations'] = self.w3.eth.block_number - receipt.blockNumber
                except:
                    tx['current_status'] = 'pending'
                    tx['confirmations'] = 0
                
                enhanced_transactions.append(tx)
            
            return enhanced_transactions
            
        except Exception as e:
            logger.error(f"Transaction history fetch failed: {e}")
            return []
    
    async def process_pending_rewards(self, user_id: str, wallet_address: str) -> Dict[str, Any]:
        """Process pending SETL rewards when user connects wallet"""
        try:
            pending_rewards = self.db_manager.get_pending_setl_rewards(user_id)
            
            if not pending_rewards:
                return {
                    'success': True,
                    'message': 'No pending rewards',
                    'rewards_processed': 0
                }
            
            total_rewards = Decimal('0')
            processed_count = 0
            
            for reward_data in pending_rewards:
                reward = SETLReward(**reward_data)
                
                # Mint tokens
                tx_result = await self._mint_setl_tokens(wallet_address, reward.amount, reward.reason)
                
                if tx_result['success']:
                    total_rewards += reward.amount
                    processed_count += 1
                    
                    # Mark as processed
                    self.db_manager.mark_setl_reward_processed(user_id, reward_data['id'], tx_result['tx_hash'])
            
            # Update user's total SETL balance
            if total_rewards > 0:
                self.db_manager.update_user_setl_balance(user_id, float(total_rewards))
            
            return {
                'success': True,
                'rewards_processed': processed_count,
                'total_amount': float(total_rewards),
                'message': f'Processed {processed_count} pending rewards totaling {total_rewards} SETL'
            }
            
        except Exception as e:
            logger.error(f"Pending rewards processing failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_trust_score_impact(self, user_id: str) -> Dict[str, Any]:
        """Calculate trust score impact on SETL rewards"""
        try:
            user_stats = self.db_manager.get_user_blockchain_stats(user_id)
            
            # Calculate trust factors
            transaction_count = user_stats.get('transaction_count', 0)
            group_settlements = user_stats.get('group_settlements', 0)
            successful_payments = user_stats.get('successful_payments', 0)
            
            # Trust score calculation (0-100)
            base_score = min(transaction_count * 2, 40)  # Max 40 from transactions
            settlement_score = min(group_settlements * 5, 30)  # Max 30 from settlements
            reliability_score = min(successful_payments * 1, 30)  # Max 30 from reliability
            
            total_score = base_score + settlement_score + reliability_score
            
            # Determine trust level
            if total_score >= 80:
                trust_level = 'Platinum'
            elif total_score >= 60:
                trust_level = 'Gold'
            elif total_score >= 30:
                trust_level = 'Silver'
            else:
                trust_level = 'Bronze'
            
            # Update user's trust level
            self.db_manager.update_user_trust_level(user_id, trust_level)
            
            multiplier = self.reward_multipliers['trust_level_bonus'][trust_level]
            
            return {
                'trust_score': total_score,
                'trust_level': trust_level,
                'reward_multiplier': multiplier,
                'breakdown': {
                    'transactions': base_score,
                    'settlements': settlement_score,
                    'reliability': reliability_score
                }
            }
            
        except Exception as e:
            logger.error(f"Trust score calculation failed: {e}")
            return {
                'trust_score': 0,
                'trust_level': 'Bronze',
                'reward_multiplier': 1.0
            }
    
    # ===============================
    # Proof of Settlement (PoS) Economics
    # ===============================
    
    async def process_proof_of_settlement(self, settlement_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process Proof of Settlement with advanced SettleCoin economics"""
        try:
            user_id = settlement_data['user_id']
            settlement_type = settlement_data['type']  # 'group_expense', 'individual_payment', 'commerce_order'
            amount = Decimal(str(settlement_data['amount']))
            participants = settlement_data.get('participants', [user_id])
            
            # Calculate PoS score based on settlement quality
            pos_score = await self._calculate_pos_score(user_id, settlement_data)
            
            # Determine SettleCoin reward based on PoS mechanics
            setl_reward = self._calculate_pos_reward(amount, pos_score, settlement_type, len(participants))
            
            # Apply network effects and user reputation
            final_reward = await self._apply_network_effects(user_id, setl_reward, participants)
            
            # Create settlement proof on blockchain
            proof_result = await self._create_settlement_proof(user_id, settlement_data, pos_score, final_reward)
            
            # Distribute rewards to participants
            distribution_result = await self._distribute_pos_rewards(participants, final_reward, settlement_data)
            
            # Update user's PoS reputation
            await self._update_pos_reputation(user_id, pos_score, final_reward)
            
            return {
                'success': True,
                'settlement_id': proof_result.get('settlement_id'),
                'pos_score': pos_score,
                'setl_earned': float(final_reward['total_reward']),
                'network_bonus': float(final_reward['network_bonus']),
                'reputation_bonus': float(final_reward['reputation_bonus']),
                'proof_hash': proof_result.get('proof_hash'),
                'participants_rewarded': len(participants),
                'settlement_quality': self._get_quality_rating(pos_score)
            }
            
        except Exception as e:
            logger.error(f"Proof of Settlement processing failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _calculate_pos_score(self, user_id: str, settlement_data: Dict[str, Any]) -> float:
        """Calculate Proof of Settlement score (0-100)"""
        try:
            score_components = {
                'speed': 0.0,      # How quickly settlement was completed
                'accuracy': 0.0,   # Accuracy of amount and details
                'trust': 0.0,      # User's trust score
                'network': 0.0,    # Network participation
                'complexity': 0.0  # Settlement complexity bonus
            }
            
            # Speed component (0-25 points)
            settlement_time = settlement_data.get('settlement_time_minutes', 60)
            if settlement_time <= 5:
                score_components['speed'] = 25.0
            elif settlement_time <= 15:
                score_components['speed'] = 20.0
            elif settlement_time <= 60:
                score_components['speed'] = 15.0
            else:
                score_components['speed'] = 10.0
            
            # Accuracy component (0-25 points)
            accuracy_flags = settlement_data.get('accuracy_flags', {})
            base_accuracy = 25.0
            if accuracy_flags.get('amount_disputed', False):
                base_accuracy -= 10.0
            if accuracy_flags.get('description_unclear', False):
                base_accuracy -= 5.0
            if accuracy_flags.get('participants_disputed', False):
                base_accuracy -= 5.0
            score_components['accuracy'] = max(0.0, base_accuracy)
            
            # Trust component (0-25 points) - based on user's trust level
            trust_data = self.get_trust_score_impact(user_id)
            trust_score = trust_data.get('trust_score', 0)
            score_components['trust'] = (trust_score / 100) * 25.0
            
            # Network component (0-15 points) - based on group activity
            group_activity = settlement_data.get('group_activity_score', 0)
            score_components['network'] = min(group_activity, 15.0)
            
            # Complexity component (0-10 points) - bonus for complex settlements
            participants_count = len(settlement_data.get('participants', []))
            if participants_count >= 10:
                score_components['complexity'] = 10.0
            elif participants_count >= 5:
                score_components['complexity'] = 7.0
            elif participants_count >= 3:
                score_components['complexity'] = 5.0
            else:
                score_components['complexity'] = 2.0
            
            total_score = sum(score_components.values())
            
            # Store PoS score breakdown for transparency
            await self._store_pos_score_breakdown(user_id, settlement_data.get('settlement_id'), 
                                                score_components, total_score)
            
            return min(100.0, total_score)
            
        except Exception as e:
            logger.error(f"PoS score calculation failed: {e}")
            return 50.0  # Default moderate score
    
    def _calculate_pos_reward(self, amount: Decimal, pos_score: float, settlement_type: str, 
                            participants_count: int) -> Dict[str, Decimal]:
        """Calculate SettleCoin reward based on Proof of Settlement mechanics"""
        try:
            # Base reward calculation
            base_multipliers = {
                'group_expense': Decimal('0.02'),      # 2% of amount
                'individual_payment': Decimal('0.01'), # 1% of amount  
                'commerce_order': Decimal('0.015')     # 1.5% of amount
            }
            
            base_multiplier = base_multipliers.get(settlement_type, Decimal('0.01'))
            base_reward = amount * base_multiplier
            
            # PoS score multiplier (0.5x to 2.0x based on score)
            pos_multiplier = Decimal(str(0.5 + (pos_score / 100.0) * 1.5))
            pos_reward = base_reward * pos_multiplier
            
            # Network effects bonus
            network_bonus = Decimal('0')
            if participants_count >= 10:
                network_bonus = pos_reward * Decimal('0.5')  # 50% bonus for large groups
            elif participants_count >= 5:
                network_bonus = pos_reward * Decimal('0.3')  # 30% bonus
            elif participants_count >= 3:
                network_bonus = pos_reward * Decimal('0.15') # 15% bonus
            
            # Reputation bonus (up to 25% additional)
            reputation_bonus = pos_reward * Decimal(str((pos_score - 50) / 200)) if pos_score > 50 else Decimal('0')
            reputation_bonus = max(Decimal('0'), reputation_bonus)
            
            total_reward = pos_reward + network_bonus + reputation_bonus
            
            return {
                'base_reward': base_reward,
                'pos_reward': pos_reward,
                'network_bonus': network_bonus,
                'reputation_bonus': reputation_bonus,
                'total_reward': total_reward
            }
            
        except Exception as e:
            logger.error(f"PoS reward calculation failed: {e}")
            return {
                'base_reward': Decimal('0'),
                'pos_reward': Decimal('0'),
                'network_bonus': Decimal('0'),
                'reputation_bonus': Decimal('0'),
                'total_reward': Decimal('0')
            }
    
    async def _apply_network_effects(self, user_id: str, reward_data: Dict[str, Decimal], 
                                   participants: List[str]) -> Dict[str, Decimal]:
        """Apply network effects to SettleCoin rewards"""
        try:
            # Network density bonus - reward users who settle with diverse network
            unique_connections = await self._count_unique_settlement_partners(user_id, participants)
            
            if unique_connections >= 20:
                network_density_bonus = reward_data['total_reward'] * Decimal('0.2')
            elif unique_connections >= 10:
                network_density_bonus = reward_data['total_reward'] * Decimal('0.1')
            else:
                network_density_bonus = Decimal('0')
            
            # Velocity bonus - reward frequent settlers
            settlement_velocity = await self._calculate_settlement_velocity(user_id)
            velocity_bonus = reward_data['total_reward'] * Decimal(str(min(settlement_velocity, 0.15)))
            
            # Apply network effects
            enhanced_reward = reward_data.copy()
            enhanced_reward['network_density_bonus'] = network_density_bonus
            enhanced_reward['velocity_bonus'] = velocity_bonus
            enhanced_reward['total_reward'] += network_density_bonus + velocity_bonus
            
            return enhanced_reward
            
        except Exception as e:
            logger.error(f"Network effects calculation failed: {e}")
            return reward_data
    
    async def _create_settlement_proof(self, user_id: str, settlement_data: Dict[str, Any], 
                                     pos_score: float, reward_data: Dict[str, Decimal]) -> Dict[str, Any]:
        """Create cryptographic proof of settlement on blockchain"""
        try:
            import hashlib
            
            # Create settlement proof data
            proof_data = {
                'user_id': user_id,
                'timestamp': datetime.now().isoformat(),
                'amount': str(settlement_data['amount']),
                'participants': settlement_data.get('participants', []),
                'type': settlement_data['type'],
                'pos_score': pos_score,
                'reward': str(reward_data['total_reward']),
                'network_hash': settlement_data.get('network_hash', '')
            }
            
            # Generate proof hash
            proof_string = json.dumps(proof_data, sort_keys=True)
            proof_hash = hashlib.sha256(proof_string.encode()).hexdigest()
            
            settlement_id = f"POS_{int(time.time())}_{user_id[:8]}"
            
            # Store proof in database
            proof_record = {
                'settlement_id': settlement_id,
                'user_id': user_id,
                'proof_hash': proof_hash,
                'proof_data': proof_data,
                'pos_score': pos_score,
                'setl_reward': float(reward_data['total_reward']),
                'created_at': datetime.now()
            }
            
            # Store in blockchain (simulated for development)
            blockchain_result = await self._store_proof_on_chain(proof_record)
            
            return {
                'settlement_id': settlement_id,
                'proof_hash': proof_hash,
                'blockchain_tx': blockchain_result.get('tx_hash'),
                'verified': blockchain_result.get('success', False)
            }
            
        except Exception as e:
            logger.error(f"Settlement proof creation failed: {e}")
            return {
                'settlement_id': f"ERROR_{int(time.time())}",
                'proof_hash': '',
                'verified': False
            }
    
    async def _distribute_pos_rewards(self, participants: List[str], reward_data: Dict[str, Decimal],
                                    settlement_data: Dict[str, Any]) -> Dict[str, Any]:
        """Distribute PoS rewards among settlement participants"""
        try:
            total_reward = reward_data['total_reward']
            primary_user = settlement_data['user_id']
            
            # Primary user gets 70% of rewards
            primary_reward = total_reward * Decimal('0.7')
            
            # Remaining 30% distributed among other participants
            if len(participants) > 1:
                other_participants = [p for p in participants if p != primary_user]
                if other_participants:
                    reward_per_participant = (total_reward * Decimal('0.3')) / len(other_participants)
                else:
                    reward_per_participant = Decimal('0')
                    primary_reward = total_reward  # Primary gets all if no other participants
            else:
                reward_per_participant = Decimal('0')
                primary_reward = total_reward
            
            # Distribute rewards
            distribution_results = []
            
            # Primary user reward
            primary_result = await self._mint_setl_tokens(
                self.db_manager.get_user_wallet_address(primary_user) or 'pending',
                primary_reward,
                f"PoS Primary Reward - {settlement_data.get('type', 'settlement')}"
            )
            distribution_results.append({
                'user_id': primary_user,
                'amount': float(primary_reward),
                'result': primary_result
            })
            
            # Other participants
            for participant_id in [p for p in participants if p != primary_user]:
                if reward_per_participant > 0:
                    participant_result = await self._mint_setl_tokens(
                        self.db_manager.get_user_wallet_address(participant_id) or 'pending',
                        reward_per_participant,
                        f"PoS Participant Reward - {settlement_data.get('type', 'settlement')}"
                    )
                    distribution_results.append({
                        'user_id': participant_id,
                        'amount': float(reward_per_participant),
                        'result': participant_result
                    })
            
            return {
                'success': True,
                'total_distributed': float(total_reward),
                'distributions': distribution_results
            }
            
        except Exception as e:
            logger.error(f"PoS reward distribution failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _update_pos_reputation(self, user_id: str, pos_score: float, reward_data: Dict[str, Decimal]):
        """Update user's Proof of Settlement reputation"""
        try:
            # Get current PoS reputation
            current_reputation = self.db_manager.get_user_pos_reputation(user_id)
            
            # Calculate new reputation using exponential moving average
            if current_reputation:
                alpha = 0.1  # Learning rate
                new_score = (1 - alpha) * current_reputation['average_score'] + alpha * pos_score
                settlement_count = current_reputation['settlement_count'] + 1
            else:
                new_score = pos_score
                settlement_count = 1
            
            # Determine PoS tier
            if new_score >= 90:
                pos_tier = 'Diamond'
                tier_multiplier = 2.5
            elif new_score >= 80:
                pos_tier = 'Platinum'
                tier_multiplier = 2.0
            elif new_score >= 70:
                pos_tier = 'Gold'
                tier_multiplier = 1.5
            elif new_score >= 60:
                pos_tier = 'Silver'
                tier_multiplier = 1.2
            else:
                pos_tier = 'Bronze'
                tier_multiplier = 1.0
            
            # Update reputation in database
            reputation_data = {
                'user_id': user_id,
                'average_score': new_score,
                'settlement_count': settlement_count,
                'pos_tier': pos_tier,
                'tier_multiplier': tier_multiplier,
                'total_setl_earned': float(reward_data['total_reward']),
                'last_updated': datetime.now()
            }
            
            self.db_manager.update_user_pos_reputation(user_id, reputation_data)
            
            return {
                'success': True,
                'new_tier': pos_tier,
                'average_score': new_score
            }
            
        except Exception as e:
            logger.error(f"PoS reputation update failed: {e}")
            return {'success': False}
    
    def _get_quality_rating(self, pos_score: float) -> str:
        """Get human-readable quality rating from PoS score"""
        if pos_score >= 90:
            return 'Exceptional'
        elif pos_score >= 80:
            return 'Excellent'
        elif pos_score >= 70:
            return 'Very Good'
        elif pos_score >= 60:
            return 'Good'
        elif pos_score >= 50:
            return 'Average'
        else:
            return 'Needs Improvement'
    
    async def _count_unique_settlement_partners(self, user_id: str, current_participants: List[str]) -> int:
        """Count unique partners user has settled with"""
        try:
            # This would query the database for historical settlement partners
            # For now, return a mock count based on current participants
            return len(set(current_participants)) + 5  # Mock additional historical partners
        except:
            return 1
    
    async def _calculate_settlement_velocity(self, user_id: str) -> float:
        """Calculate user's settlement velocity (settlements per day)"""
        try:
            # This would calculate from historical data
            # Mock calculation for now
            return 0.1  # Mock: 0.1 = 10% velocity bonus
        except:
            return 0.0
    
    async def _store_proof_on_chain(self, proof_record: Dict[str, Any]) -> Dict[str, Any]:
        """Store settlement proof on blockchain (simplified)"""
        try:
            # In production, this would create a transaction on Base chain
            # For development, simulate blockchain storage
            mock_tx_hash = f"0x{os.urandom(32).hex()}"
            
            # Store proof in database for now
            self.db_manager.store_settlement_proof(proof_record)
            
            return {
                'success': True,
                'tx_hash': mock_tx_hash,
                'simulated': True
            }
            
        except Exception as e:
            logger.error(f"Blockchain proof storage failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _store_pos_score_breakdown(self, user_id: str, settlement_id: str, 
                                       components: Dict[str, float], total_score: float):
        """Store PoS score breakdown for transparency"""
        try:
            breakdown_data = {
                'user_id': user_id,
                'settlement_id': settlement_id,
                'components': components,
                'total_score': total_score,
                'calculated_at': datetime.now()
            }
            
            self.db_manager.store_pos_score_breakdown(user_id, breakdown_data)
            
        except Exception as e:
            logger.error(f"Failed to store PoS score breakdown: {e}")
    
    async def get_pos_analytics(self, user_id: str) -> Dict[str, Any]:
        """Get comprehensive PoS analytics for user"""
        try:
            reputation = self.db_manager.get_user_pos_reputation(user_id)
            recent_scores = self.db_manager.get_recent_pos_scores(user_id, limit=10)
            
            if not reputation:
                return {
                    'success': False,
                    'message': 'No PoS data available'
                }
            
            # Calculate trends
            score_trend = 'stable'
            if len(recent_scores) >= 2:
                recent_avg = sum(recent_scores[:5]) / len(recent_scores[:5])
                older_avg = sum(recent_scores[5:]) / len(recent_scores[5:]) if len(recent_scores) > 5 else recent_avg
                
                if recent_avg > older_avg + 5:
                    score_trend = 'improving'
                elif recent_avg < older_avg - 5:
                    score_trend = 'declining'
            
            return {
                'success': True,
                'reputation': reputation,
                'current_tier': reputation['pos_tier'],
                'average_score': reputation['average_score'],
                'settlement_count': reputation['settlement_count'],
                'total_setl_earned': reputation['total_setl_earned'],
                'score_trend': score_trend,
                'recent_scores': recent_scores,
                'tier_benefits': {
                    'Diamond': ['2.5x reward multiplier', 'Priority support', 'Exclusive features'],
                    'Platinum': ['2.0x reward multiplier', 'Advanced analytics', 'Beta features'],
                    'Gold': ['1.5x reward multiplier', 'Enhanced support', 'Early access'],
                    'Silver': ['1.2x reward multiplier', 'Standard support'],
                    'Bronze': ['1.0x reward multiplier', 'Basic support']
                }[reputation['pos_tier']]
            }
            
        except Exception as e:
            logger.error(f"PoS analytics retrieval failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }

# Global service instance
setl_service: Optional[SETLBlockchainService] = None

def get_setl_service() -> SETLBlockchainService:
    """Get global SETL service instance"""
    global setl_service
    if setl_service is None:
        setl_service = SETLBlockchainService()
    return setl_service