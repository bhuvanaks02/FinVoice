// Type definitions for airdrop functionality

export interface AirdropResult {
  success: boolean;
  message: string;
  amount?: number;
  txHash?: string;
}