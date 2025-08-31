// Airdrop Service for handling SETC token airdrops
import { walletService } from './walletService';
import type { AirdropResult } from '../types/airdrop';

// Re-export the type for convenience
export type { AirdropResult };

class AirdropService {
  private readonly API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:5000';
  
  // Request SETC airdrop for new users
  async requestAirdrop(walletAddress: string): Promise<AirdropResult> {
    try {
      const token = localStorage.getItem('access_token');
      if (!token) {
        console.warn('No auth token found, airdrop may fail');
      }

      const response = await fetch(`${this.API_BASE_URL}/api/setc/airdrop`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(token && { 'Authorization': `Bearer ${token}` })
        },
        body: JSON.stringify({ 
          wallet_address: walletAddress 
        })
      });
      
      const data = await response.json();
      
      if (!response.ok) {
        // Handle specific error cases
        if (data.error && data.error.includes('already received')) {
          return {
            success: false,
            message: 'Airdrop already received for this wallet',
          };
        }
        
        throw new Error(data.error || 'Airdrop request failed');
      }
      
      return {
        success: true,
        message: data.message || 'Airdrop successful',
        amount: data.amount,
        txHash: data.tx_hash
      };
    } catch (error) {
      console.error('Airdrop request failed:', error);
      return {
        success: false,
        message: error instanceof Error ? error.message : 'Airdrop request failed',
      };
    }
  }

  // Check if user is eligible for airdrop
  async checkAirdropEligibility(walletAddress: string): Promise<boolean> {
    try {
      const token = localStorage.getItem('access_token');
      if (!token) {
        return false;
      }

      const response = await fetch(`${this.API_BASE_URL}/api/setc/airdrop/check`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({ 
          wallet_address: walletAddress 
        })
      });
      
      const data = await response.json();
      return data.eligible || false;
    } catch (error) {
      console.error('Eligibility check failed:', error);
      return false;
    }
  }

  // Request airdrop with wallet connection check
  async requestAirdropWithWalletCheck(): Promise<AirdropResult> {
    if (!walletService.isConnected()) {
      return {
        success: false,
        message: 'Wallet not connected. Please connect your wallet first.'
      };
    }

    const walletAddress = walletService.getAddress();
    if (!walletAddress) {
      return {
        success: false,
        message: 'Unable to get wallet address.'
      };
    }

    return await this.requestAirdrop(walletAddress);
  }
}

// Export singleton instance
export const airdropService = new AirdropService();
export default airdropService;