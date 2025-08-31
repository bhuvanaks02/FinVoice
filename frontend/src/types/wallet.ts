// Type definitions for wallet functionality

export interface WalletConnection {
  address: string;
  chainId: number;
  isConnected: boolean;
  provider: any;
  signer?: any;
}

export interface SETCBalance {
  balance: number;
  formattedBalance: string;
}

export interface WalletError {
  code: string;
  message: string;
}