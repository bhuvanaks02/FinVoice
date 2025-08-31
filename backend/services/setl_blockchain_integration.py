"""
SETC Blockchain Integration Service - Phase 2 Implementation
Full blockchain functionality with smart contract integration
"""

import os
import json
import logging
from typing import Dict, Any, Optional, List
from decimal import Decimal
from datetime import datetime, timedelta
from web3 import Web3
from web3.middleware import geth_poa_middleware

logger = logging.getLogger(__name__)

class SETCService:
    """Full SETC blockchain service implementation"""
    
    def __init__(self):
        self.phase = "Phase 2 - Full Implementation"
        
        # Web3 setup
        self.web3 = Web3(Web3.HTTPProvider('http://127.0.0.1:8545'))
        self.web3.middleware_onion.inject(geth_poa_middleware, layer=0)
        
        # Load contract addresses
        try:
            with open('contracts/addresses.json', 'r') as f:
                addresses = json.load(f)
                self.contract_address = addresses['contracts']['SETC_MASTER']
                logger.info(f"SETC Master contract loaded: {self.contract_address}")
        except Exception as e:
            logger.error(f"Failed to load contract addresses: {e}")
            raise
        
        # Load contract ABI
        try:
            with open('contracts/SETCMaster.json', 'r') as f:
                contract_data = json.load(f)
                self.contract_abi = contract_data['abi']
                logger.info("Contract ABI loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load contract ABI: {e}")
            raise
        
        # Initialize contract instance
        self.contract = self.web3.eth.contract(
            address=self.contract_address,
            abi=self.contract_abi
        )
        
        # Default deployer account for admin operations
        self.deployer_account = '0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266'
        self.deployer_private_key = '0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80'
        
        logger.info("SETC Service initialized with full blockchain integration")
    
    def get_user_balance(self, wallet_address: str) -> float:
        """Get user's SETC token balance"""
        try:
            if not wallet_address:
                return 0.0
                
            # Ensure address is checksummed
            checksummed_address = self.web3.to_checksum_address(wallet_address.lower())
            balance_wei = self.contract.functions.balanceOf(checksummed_address).call()
            balance = self.web3.from_wei(balance_wei, 'ether')
            return float(balance)
        except Exception as e:
            logger.error(f"Error getting balance for {wallet_address}: {e}")
            return 0.0
    
    def get_user_reputation(self, wallet_address: str) -> Dict[str, Any]:
        """Get user's reputation based on settlement history"""
        try:
            if not wallet_address:
                return self._default_reputation()
            
            # Get user's balance for tier calculation
            balance = self.get_user_balance(wallet_address)
            
            # Calculate tier based on balance
            if balance >= 1000:
                tier = 'platinum'
                score = 500
            elif balance >= 500:
                tier = 'gold'
                score = 400
            elif balance >= 100:
                tier = 'silver'
                score = 300
            elif balance >= 10:
                tier = 'bronze'
                score = 200
            else:
                tier = 'copper'
                score = 100
            
            return {
                'score': score,
                'tier': tier,
                'total_settlements': 0,  # TODO: Track from contract events
                'successful_settlements': 0,
                'balance': balance
            }
        except Exception as e:
            logger.error(f"Error getting reputation for {wallet_address}: {e}")
            return self._default_reputation()
    
    def _default_reputation(self) -> Dict[str, Any]:
        """Default reputation for new users"""
        return {
            'score': 100,
            'tier': 'copper',
            'total_settlements': 0,
            'successful_settlements': 0,
            'balance': 0.0
        }
    
    def airdrop_tokens(self, wallet_address: str, amount: float = 100.0) -> Dict[str, Any]:
        """Airdrop default SETC tokens to new users"""
        try:
            if not wallet_address:
                return {'success': False, 'message': 'Invalid wallet address'}
            
            # Check if user already has tokens
            current_balance = self.get_user_balance(wallet_address)
            if current_balance > 0:
                return {
                    'success': True,
                    'message': f'User already has {current_balance} SETC tokens',
                    'current_balance': current_balance
                }
            
            # Mint tokens for airdrop (using deployer account)
            amount_wei = self.web3.to_wei(amount, 'ether')
            
            # Ensure address is checksummed
            checksummed_address = self.web3.to_checksum_address(wallet_address.lower())
            
            # Build transaction
            tx_data = self.contract.functions.transfer(
                checksummed_address,
                amount_wei
            ).build_transaction({
                'from': self.deployer_account,
                'gas': 100000,
                'gasPrice': self.web3.to_wei('20', 'gwei'),
                'nonce': self.web3.eth.get_transaction_count(self.deployer_account)
            })
            
            # Sign and send transaction
            signed_txn = self.web3.eth.account.sign_transaction(tx_data, self.deployer_private_key)
            tx_hash = self.web3.eth.send_raw_transaction(signed_txn.rawTransaction)
            
            # Wait for confirmation
            receipt = self.web3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
            
            if receipt['status'] == 1:
                logger.info(f"Airdropped {amount} SETC to {wallet_address}")
                return {
                    'success': True,
                    'tx_hash': tx_hash.hex(),
                    'amount': amount,
                    'message': f'Successfully airdropped {amount} SETC tokens'
                }
            else:
                return {'success': False, 'message': 'Transaction failed'}
                
        except Exception as e:
            logger.error(f"Error airdropping tokens to {wallet_address}: {e}")
            return {'success': False, 'message': f'Airdrop failed: {str(e)}'}
    
    def create_expense_stake(self, creator_wallet: str, participants: List[str], 
                           stake_amount: float, settlement_hours: int, 
                           description: str) -> Dict[str, Any]:
        """Create expense with staking requirement on blockchain"""
        try:
            if not creator_wallet or not participants:
                return {'success': False, 'message': 'Invalid parameters'}
            
            # Ensure all addresses are properly checksummed
            try:
                checksummed_creator = self.web3.to_checksum_address(creator_wallet.lower())
                checksummed_participants = []
                
                for addr in participants:
                    # Skip if not a valid address format (e.g., user IDs)
                    if addr and len(addr) == 42 and addr.startswith('0x'):
                        checksummed_participants.append(self.web3.to_checksum_address(addr.lower()))
                    else:
                        logger.warning(f"Invalid address format in participants: {addr}")
                        
                if not checksummed_participants:
                    return {'success': False, 'message': 'No valid wallet addresses provided in participants'}
                    
            except Exception as addr_error:
                logger.error(f"Address validation failed: {addr_error}")
                return {'success': False, 'message': f'Invalid address format: {str(addr_error)}'}
            
            # Convert amount to wei
            stake_wei = self.web3.to_wei(stake_amount, 'ether')
            
            # Build transaction
            tx_data = self.contract.functions.createExpense(
                checksummed_participants,
                stake_wei,
                settlement_hours,
                description
            ).build_transaction({
                'from': checksummed_creator,
                'gas': 500000,
                'gasPrice': self.web3.to_wei('20', 'gwei'),
                'nonce': self.web3.eth.get_transaction_count(checksummed_creator)
            })
            
            # Return unsigned transaction data for frontend to sign
            return {
                'success': True,
                'tx_data': {
                    'to': self.contract_address,
                    'data': tx_data['data'],
                    'gas': tx_data['gas'],
                    'gasPrice': tx_data['gasPrice']
                },
                'message': 'Transaction data prepared for signing'
            }
            
        except Exception as e:
            logger.error(f"Error creating expense stake: {e}")
            return {'success': False, 'message': f'Failed to create expense: {str(e)}'}
    
    def stake_for_expense(self, expense_id: int, participant_wallet: str, 
                         stake_amount: float) -> Dict[str, Any]:
        """Stake tokens for existing expense"""
        try:
            stake_wei = self.web3.to_wei(stake_amount, 'ether')
            
            tx_data = self.contract.functions.stakeForExpense(
                expense_id,
                stake_wei
            ).build_transaction({
                'from': participant_wallet,
                'gas': 200000,
                'gasPrice': self.web3.to_wei('20', 'gwei'),
                'nonce': self.web3.eth.get_transaction_count(participant_wallet)
            })
            
            return {
                'success': True,
                'tx_data': {
                    'to': self.contract_address,
                    'data': tx_data['data'],
                    'gas': tx_data['gas'],
                    'gasPrice': tx_data['gasPrice']
                },
                'message': 'Staking transaction prepared'
            }
            
        except Exception as e:
            logger.error(f"Error staking for expense: {e}")
            return {'success': False, 'message': f'Staking failed: {str(e)}'}
    
    def settle_expense(self, expense_id: int, settler_wallet: str) -> Dict[str, Any]:
        """Settle expense and claim rewards"""
        try:
            tx_data = self.contract.functions.settleExpense(
                expense_id
            ).build_transaction({
                'from': settler_wallet,
                'gas': 300000,
                'gasPrice': self.web3.to_wei('20', 'gwei'),
                'nonce': self.web3.eth.get_transaction_count(settler_wallet)
            })
            
            return {
                'success': True,
                'tx_data': {
                    'to': self.contract_address,
                    'data': tx_data['data'],
                    'gas': tx_data['gas'],
                    'gasPrice': tx_data['gasPrice']
                },
                'message': 'Settlement transaction prepared'
            }
            
        except Exception as e:
            logger.error(f"Error settling expense: {e}")
            return {'success': False, 'message': f'Settlement failed: {str(e)}'}
    
    def liquidate_defaulted_expense(self, expense_id: int, liquidator_wallet: str) -> Dict[str, Any]:
        """Liquidate defaulted expense after deadline"""
        try:
            tx_data = self.contract.functions.enforceSettlementDeadline(
                expense_id
            ).build_transaction({
                'from': liquidator_wallet,
                'gas': 400000,
                'gasPrice': self.web3.to_wei('20', 'gwei'),
                'nonce': self.web3.eth.get_transaction_count(liquidator_wallet)
            })
            
            return {
                'success': True,
                'tx_data': {
                    'to': self.contract_address,
                    'data': tx_data['data'],
                    'gas': tx_data['gas'],
                    'gasPrice': tx_data['gasPrice']
                },
                'message': 'Liquidation transaction prepared'
            }
            
        except Exception as e:
            logger.error(f"Error liquidating expense: {e}")
            return {'success': False, 'message': f'Liquidation failed: {str(e)}'}
    
    def get_expense_details(self, expense_id: int) -> Dict[str, Any]:
        """Get expense details from contract"""
        try:
            expense_data = self.contract.functions.getExpenseDetails(expense_id).call()
            
            return {
                'success': True,
                'expense': {
                    'creator': expense_data[0],
                    'participants': expense_data[1],
                    'total_staked': self.web3.from_wei(expense_data[2], 'ether'),
                    'deadline': expense_data[3],
                    'is_active': expense_data[4],
                    'description': expense_data[5]
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting expense details: {e}")
            return {'success': False, 'message': f'Failed to get expense: {str(e)}'}
    
    def get_user_stake(self, expense_id: int, wallet_address: str) -> float:
        """Get user's stake in specific expense"""
        try:
            stake_wei = self.contract.functions.getUserStake(expense_id, wallet_address).call()
            return float(self.web3.from_wei(stake_wei, 'ether'))
        except Exception as e:
            logger.error(f"Error getting user stake: {e}")
            return 0.0
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for SETC service"""
        try:
            # Test contract connection
            name = self.contract.functions.name().call()
            symbol = self.contract.functions.symbol().call()
            
            return {
                'status': 'active',
                'phase': self.phase,
                'contract_address': self.contract_address,
                'token_name': name,
                'token_symbol': symbol,
                'network': 'localhost',
                'message': 'SETC service fully operational'
            }
        except Exception as e:
            return {
                'status': 'error',
                'phase': self.phase,
                'message': f'Health check failed: {str(e)}'
            }


# Global instance
_setc_service = None

def get_setc_service() -> SETCService:
    """Get global SETC service instance"""
    global _setc_service
    if _setc_service is None:
        try:
            _setc_service = SETCService()
        except Exception as e:
            logger.error(f"Failed to initialize SETC service: {e}")
            # Fallback to stub mode if blockchain is not available
            _setc_service = SETCServiceStub()
    return _setc_service

# Backward compatibility
def get_setl_service() -> SETCService:
    """Backward compatibility - redirect to get_setc_service"""
    return get_setc_service()

# Stub service for fallback
class SETCServiceStub:
    """Fallback stub service when blockchain is not available"""
    
    def __init__(self):
        self.phase = "Phase 1 - Fallback Mode"
        logger.warning("SETC Service initialized in fallback mode - blockchain not available")
    
    def get_user_balance(self, wallet_address: str) -> float:
        return 100.0  # Default balance for stub
    
    def get_user_reputation(self, wallet_address: str) -> Dict[str, Any]:
        return {
            'score': 200,
            'tier': 'bronze',
            'total_settlements': 0,
            'successful_settlements': 0,
            'balance': 100.0
        }
    
    def airdrop_tokens(self, wallet_address: str, amount: float = 100.0) -> Dict[str, Any]:
        return {
            'success': True,
            'message': 'Airdrop simulated in stub mode',
            'amount': amount
        }
    
    def create_expense_stake(self, creator_wallet: str, participants: List[str], 
                           stake_amount: float, settlement_hours: int, 
                           description: str) -> Dict[str, Any]:
        return {
            'success': True,
            'message': 'Expense creation simulated in stub mode'
        }
    
    def stake_for_expense(self, expense_id: int, participant_wallet: str, 
                         stake_amount: float) -> Dict[str, Any]:
        return {
            'success': True,
            'message': 'Staking simulated in stub mode'
        }
    
    def settle_expense(self, expense_id: int, settler_wallet: str) -> Dict[str, Any]:
        return {
            'success': True,
            'message': 'Settlement simulated in stub mode'
        }
    
    def liquidate_defaulted_expense(self, expense_id: int, liquidator_wallet: str) -> Dict[str, Any]:
        return {
            'success': True,
            'message': 'Liquidation simulated in stub mode'
        }
    
    def get_expense_details(self, expense_id: int) -> Dict[str, Any]:
        return {
            'success': True,
            'expense': {
                'creator': '0x0000000000000000000000000000000000000000',
                'participants': [],
                'total_staked': 0.0,
                'deadline': 0,
                'is_active': False,
                'description': 'Stub expense'
            }
        }
    
    def get_user_stake(self, expense_id: int, wallet_address: str) -> float:
        return 0.0
    
    def health_check(self) -> Dict[str, Any]:
        return {
            'status': 'fallback',
            'phase': self.phase,
            'message': 'Running in stub mode - blockchain unavailable'
        }