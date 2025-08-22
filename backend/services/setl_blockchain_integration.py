"""
SETL Blockchain Integration Service (Phase 1 Stub)
Phase 2 will implement full blockchain functionality
"""

import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class SETLService:
    """Stub for SETL blockchain service - Phase 2 implementation"""
    
    def __init__(self):
        self.phase = "Phase 1 - Stub Implementation"
        logger.info("SETL Service initialized as Phase 1 stub")
    
    def get_user_balance(self, user_id: str) -> float:
        """Stub method - returns 0 for Phase 1"""
        return 0.0
    
    def get_user_reputation(self, user_id: str) -> Dict[str, Any]:
        """Stub method - returns basic reputation for Phase 1"""
        return {
            'score': 100,
            'tier': 'bronze',
            'total_settlements': 0,
            'successful_settlements': 0
        }
    
    def create_expense_stake(self, user_id: str, expense_id: str, amount: float) -> Dict[str, Any]:
        """Stub method - Phase 2 will implement actual staking"""
        return {
            'success': True,
            'stake_id': f"stub_stake_{expense_id}",
            'message': 'Staking disabled in Phase 1'
        }
    
    def settle_expense(self, expense_id: str, settler_id: str) -> Dict[str, Any]:
        """Stub method - Phase 2 will implement blockchain settlement"""
        return {
            'success': True,
            'settlement_id': f"stub_settlement_{expense_id}",
            'message': 'Blockchain settlement disabled in Phase 1'
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for SETL service"""
        return {
            'status': 'active',
            'phase': self.phase,
            'message': 'SETL service stub - full implementation in Phase 2'
        }


# Global instance
_setl_service = None

def get_setl_service() -> SETLService:
    """Get global SETL service instance"""
    global _setl_service
    if _setl_service is None:
        _setl_service = SETLService()
    return _setl_service